# 水泵代码 (pump_driver.py)
import json
import math
import os
from collections import deque

import rclpy
from rclpy.node import Node
from std_msgs.msg import Bool, String
import RPi.GPIO as GPIO

# --- 硬件默认值；实际极性必须通过参数明确确认 ---
DEFAULT_PUMP_PIN = 23
DEFAULT_PWM_FREQ = 100
# 同一台泵两种用途：滴定需要慢速滴加，正转送液（维护）需要快速泵送，
# 占空比按协调器状态分开配置。滴定占空比直接决定滴定流量，须实测标定；
# 两种速度网页“维护”页均可在线修改并持久化（配置文件优先于默认值）。
# PUMP_TITRATE_TEST（滴定流量出水）刻意不在维护速度列表里：它就是用来
# 以滴定占空比出水做称重标定的，必须与真实滴定同速。
DEFAULT_TITRATION_DUTY = 24.0
DEFAULT_MAINTENANCE_DUTY = 100.0
MAINTENANCE_PUMP_STATES = ('PUMP_FORWARD',)
FLOW_MEASUREMENT_MAX_S = 600.0


class PumpDriver(Node):
    def __init__(self):
        super().__init__('pump_driver')
        self.declare_parameter('pump_pin', DEFAULT_PUMP_PIN)
        self.declare_parameter('pwm_frequency_hz', DEFAULT_PWM_FREQ)
        self.declare_parameter('titration_duty_percent', DEFAULT_TITRATION_DUTY)
        self.declare_parameter('maintenance_duty_percent', DEFAULT_MAINTENANCE_DUTY)
        self.declare_parameter('pump_duty_config_path', '')
        self.declare_parameter('active_high', True)
        self.declare_parameter('polarity_verified', False)
        self.declare_parameter('hold_inactive_on_exit', True)
        self.declare_parameter('hardware_bias_verified', False)
        self.pump_pin = int(self.get_parameter('pump_pin').value)
        self.pwm_frequency_hz = int(self.get_parameter('pwm_frequency_hz').value)
        self.titration_duty_percent = self._clamp_duty(self.get_parameter('titration_duty_percent').value)
        self.maintenance_duty_percent = self._clamp_duty(self.get_parameter('maintenance_duty_percent').value)
        config_path = str(self.get_parameter('pump_duty_config_path').value).strip()
        if not config_path:
            config_path = os.path.expanduser('~/.config/ivts/pump_titration.json')
        self.pump_duty_config_path = os.path.abspath(os.path.expanduser(config_path))
        # 网页在线修改的滴定/维护占空比持久化于此；重启后优先于 launch 默认值。
        self._load_pump_duty_config()
        self.active_high = bool(self.get_parameter('active_high').value)
        self.polarity_verified = bool(self.get_parameter('polarity_verified').value)
        self.hold_inactive_on_exit = bool(self.get_parameter('hold_inactive_on_exit').value)
        self.hardware_bias_verified = bool(self.get_parameter('hardware_bias_verified').value)
        self.active_level = GPIO.HIGH if self.active_high else GPIO.LOW
        self.inactive_level = GPIO.LOW if self.active_high else GPIO.HIGH
        self.inactive_duty_percent = 0.0 if self.active_high else 100.0
        # 最近一次开泵实际使用的占空比；运行中周期状态发布沿用该值。
        self.applied_duty_percent = self.titration_duty_percent
        self.subscription = self.create_subscription(Bool, '/pump_cmd', self.listener_callback, 10)
        self.switch_sub = self.create_subscription(Bool, '/system/switch', self.switch_callback, 10)
        self.coordinator_state_sub = self.create_subscription(String, '/coordinator/state', self.coordinator_state_callback, 10)
        # 配置命令与开泵命令分离：仅接受协调器转发的滴定占空比设置，不涉及执行器动作。
        self.config_sub = self.create_subscription(String, '/pump/config_cmd', self.config_cmd_cb, 10)
        self.measurement_sub = self.create_subscription(
            String, '/pump/measurement_cmd', self.measurement_cmd_cb, 10)
        self.state_pub = self.create_publisher(Bool, '/pump/state', 10)
        self.status_pub = self.create_publisher(String, '/pump/status', 10)
        self.system_active = False
        self.coordinator_state = 'IDLE'
        self.pump_on = False
        self._destroying = False
        self._gpio_ready = False
        self.last_true_cmd_time = None
        self.pump_start_time = None
        self.COMMAND_WATCHDOG_S = 3.0
        self.MAX_CONTINUOUS_RUN_S = 180.0
        self._flow_run = None
        self._closed_flow_sessions = deque(maxlen=64)
        self._run_timeout_latched = False
        self._last_stop_ns = None
        self.state_timer = self.create_timer(0.5, self.watchdog_callback)

        self.pwm = None
        self._gpio_error = None
        self._fault_code = ''
        self._status_state = 'INITIALIZING'
        self._status_detail = 'initializing'
        if not self.polarity_verified:
            self._gpio_error = 'pump polarity is not verified'
            self.get_logger().error(
                '水泵已安全禁用：尚未确认驱动板有效电平。请断开泵电源，测定active_high后再设置polarity_verified=true。'
            )
            self._publish_state(False)
            self._publish_status('FAULT polarity_not_verified')
            return
        if not self.hardware_bias_verified:
            self._gpio_error = 'pump input hardware bias is not verified'
            self.get_logger().error(
                '水泵已安全禁用：必须先在驱动输入端安装并验证失控时保持关闭的硬件偏置。'
                '有效高输入使用下拉，有效低输入使用上拉；还应增加独立失电安全继电器或硬件看门狗。'
            )
            self._publish_state(False)
            self._publish_status('FAULT hardware_bias_not_verified')
            return
        if not self.active_high:
            self._gpio_error = 'active-low software PWM shutdown is not fail-inactive'
            self.get_logger().error(
                '水泵已安全禁用：当前RPi.GPIO软件PWM退出时可能短暂拉低，不能安全驱动有效低输入。'
                '请使用有效高驱动接口或增加独立硬件使能/反相与失电安全回路。'
            )
            self._publish_state(False)
            self._publish_status('FAULT active_low_not_supported_safely')
            return
        try:
            GPIO.setwarnings(False)
            GPIO.setmode(GPIO.BCM)
            GPIO.setup(self.pump_pin, GPIO.OUT, initial=self.inactive_level)
            pwm = GPIO.PWM(self.pump_pin, self.pwm_frequency_hz)
            pwm.start(self.inactive_duty_percent)
            self.pwm = pwm
            self._gpio_ready = True
        except Exception as exc:
            self._gpio_ready = False
            self._gpio_error = f'{type(exc).__name__}: {exc}'
            if self.pwm is not None:
                try:
                    self.pwm.stop()
                except Exception:
                    pass
                self.pwm = None
            self.get_logger().error(
                f'水泵GPIO初始化失败: BCM{self.pump_pin} {self._gpio_error}。'
                '该引脚可能被另一个pump_driver、GPIO脚本或系统服务占用；不会强制抢占引脚。'
            )
            self._publish_state(False)
            self._publish_status(f'FAULT gpio_init_failed pin={self.pump_pin} error={self._gpio_error}')
            return
        self._publish_state(False)
        bias = 'verified' if self.hardware_bias_verified else 'UNVERIFIED'
        self._publish_status(
            f'READY_BEST_EFFORT pin={self.pump_pin} pwm_hz={self.pwm_frequency_hz} '
            f'active_high={self.active_high} hardware_bias={bias} '
            f'titration_duty={self.titration_duty_percent} '
            f'maintenance_duty={self.maintenance_duty_percent}'
        )
        if not self.hardware_bias_verified:
            self.get_logger().warn(
                '水泵驱动输入硬件偏置未确认：软件退出只能尽力保持关闭。'
                '有效高输入需经电气验证后加下拉，有效低输入需加上拉；'
                '还需独立的失电安全继电器/看门狗，软件不能保证崩溃、断电或引脚故障时停泵。'
            )
        self.get_logger().info(
            f'水泵驱动就绪: BCM{self.pump_pin}, active_high={self.active_high}, '
            f'滴定占空比={self.titration_duty_percent}%, '
            f'正转占空比={self.maintenance_duty_percent}%'
        )

    @staticmethod
    def _clamp_duty(value):
        return min(100.0, max(0.0, float(value)))

    def _duty_for_state(self, state):
        if state in MAINTENANCE_PUMP_STATES:
            return self.maintenance_duty_percent
        return self.titration_duty_percent

    def _output_duty(self, duty):
        # 有效低驱动时输出需取反；当前仅允许有效高，此处保持通用换算。
        return duty if self.active_high else 100.0 - duty

    def _load_pump_duty_config(self):
        try:
            with open(self.pump_duty_config_path, 'r', encoding='utf-8') as handle:
                payload = json.load(handle)
        except (OSError, ValueError, json.JSONDecodeError):
            return
        if not isinstance(payload, dict):
            return
        for attr in ('titration_duty_percent', 'maintenance_duty_percent'):
            try:
                duty = float(payload.get(attr))
            except (TypeError, ValueError):
                continue
            if math.isfinite(duty) and 1.0 <= duty <= 100.0:
                setattr(self, attr, float(round(duty)))

    def _save_pump_duty_config(self):
        try:
            directory = os.path.dirname(self.pump_duty_config_path)
            if directory:
                os.makedirs(directory, exist_ok=True)
            temp_path = self.pump_duty_config_path + '.tmp'
            with open(temp_path, 'w', encoding='utf-8') as handle:
                json.dump({
                    'schema': 1,
                    'titration_duty_percent': self.titration_duty_percent,
                    'maintenance_duty_percent': self.maintenance_duty_percent,
                }, handle)
            os.replace(temp_path, self.pump_duty_config_path)
            return True
        except OSError as exc:
            self.get_logger().error(f'保存泵占空比配置失败: {exc}')
            return False

    def config_cmd_cb(self, msg):
        try:
            data = json.loads(str(msg.data))
        except (TypeError, ValueError):
            return
        if not isinstance(data, dict) or data.get('schema') != 1:
            return
        action = str(data.get('action', '')).upper()
        target = {
            'SET_TITRATION_DUTY': ('titration_duty_percent', '滴定占空比'),
            'SET_MAINTENANCE_DUTY': ('maintenance_duty_percent', '正转占空比'),
        }.get(action)
        if target is None:
            return
        attr, label = target
        try:
            duty = float(data.get(attr))
        except (TypeError, ValueError):
            duty = float('nan')
        if not math.isfinite(duty) or not (1.0 <= duty <= 100.0):
            self.get_logger().error(f'拒绝设置{label}: 数值无效 {data.get(attr)!r}')
            return
        setattr(self, attr, float(round(duty)))
        persisted = self._save_pump_duty_config()
        self.get_logger().info(
            f'{label}已更新为 {getattr(self, attr):.0f}%'
            f'（{"已持久化" if persisted else "持久化失败，仅本次运行生效"}），下次开泵生效'
        )
        # 立即重发状态，让网页拿到新占空比回显。
        self._publish_status()

    def _publish_state(self, on):
        self.pump_on = bool(on)
        if self._destroying or not rclpy.ok():
            return
        msg = Bool()
        msg.data = self.pump_on
        try:
            self.state_pub.publish(msg)
        except Exception:
            pass

    def _publish_status(self, text=None, *, state=None, fault_code=None, detail=None):
        if state is not None:
            self._status_state = str(state)
        if fault_code is not None:
            self._fault_code = str(fault_code)
        if detail is not None:
            self._status_detail = str(detail)
        elif text is not None:
            raw = str(text)
            self._status_detail = raw
            first = raw.split()[0] if raw else 'UNKNOWN'
            if first == 'FAULT':
                self._status_state = 'FAULT'
                if len(raw.split()) > 1:
                    self._fault_code = raw.split()[1]
            elif first == 'RUNNING':
                self._status_state = 'RUNNING'
                self._fault_code = ''
            elif first in ('READY', 'READY_BEST_EFFORT', 'STOPPED'):
                self._status_state = 'READY'
                self._fault_code = ''
        if self._destroying or not rclpy.ok():
            return
        ready = bool(self._gpio_ready and self._gpio_error is None and not self._fault_code)
        payload = {
            'schema': 1,
            'state': 'RUNNING' if self.pump_on and ready else self._status_state,
            'ready': ready,
            'running': bool(self.pump_on),
            'system_active': self.system_active,
            'fault_code': self._fault_code or None,
            'detail': self._status_detail,
            'pin': self.pump_pin,
            'active_high': self.active_high,
            'titration_duty_percent': self.titration_duty_percent,
            'maintenance_duty_percent': self.maintenance_duty_percent,
            'polarity_verified': self.polarity_verified,
            'hardware_bias_verified': self.hardware_bias_verified,
            'gpio_ready': self._gpio_ready,
            'flow_measurement': {
                'schema': 1, 'max_duration_s': FLOW_MEASUREMENT_MAX_S,
                'active_session_id': (getattr(self, '_flow_run', None) or {}).get('session_id'),
                'active_duration_s': (getattr(self, '_flow_run', None) or {}).get('duration_s'),
            },
        }
        msg = String()
        msg.data = json.dumps(payload, ensure_ascii=False, separators=(',', ':'))
        try:
            self.status_pub.publish(msg)
        except Exception:
            pass

    def _stop_pump(self, reason, publish=True, *, latch=False):
        self._last_stop_ns = getattr(self.get_clock().now(), 'nanoseconds', None)
        run = getattr(self, '_flow_run', None)
        if run:
            self._closed_flow_sessions.append(run['session_id'])
        self._flow_run = None
        if latch:
            self._run_timeout_latched = True
        errors = []
        if self._gpio_ready:
            if self.pwm is not None:
                try:
                    self.pwm.ChangeDutyCycle(self.inactive_duty_percent)
                except Exception as exc:
                    errors.append(f'pump_stop={type(exc).__name__}:{exc}')
            try:
                GPIO.output(self.pump_pin, self.inactive_level)
            except Exception as exc:
                errors.append(f'gpio_inactive={type(exc).__name__}:{exc}')
        elif self.pwm is not None:
            try:
                self.pwm.ChangeDutyCycle(self.inactive_duty_percent)
            except Exception as exc:
                errors.append(f'pwm_stop={type(exc).__name__}:{exc}')
        self.last_true_cmd_time = None
        self.pump_start_time = None
        if publish:
            if errors:
                self.pump_on = False
                self._gpio_ready = False
                self._gpio_error = ';'.join(errors)
                self._fault_code = 'stop_output_failed'
                self._publish_state(False)
                self._publish_status(
                    state='FAULT', fault_code=self._fault_code,
                    detail=f'reason={reason} errors={self._gpio_error}',
                )
            elif self._gpio_error is not None:
                self._publish_state(False)
                self._publish_status(state='FAULT', fault_code=self._fault_code or 'gpio_unavailable',
                                     detail=f'reason={reason} error={self._gpio_error}')
            else:
                self._publish_state(False)
                self._publish_status(state='READY', fault_code='', detail=f'STOPPED reason={reason}')
        else:
            self.pump_on = False
        if errors:
            self.get_logger().error(f'水泵停止存在GPIO错误: {"; ".join(errors)}')
        else:
            self.get_logger().info(f'水泵停止: {reason}')

    def switch_callback(self, msg):
        self.system_active = bool(msg.data)
        if not self.system_active:
            self._run_timeout_latched = False
            self._stop_pump('系统关闭 -> 强制锁定')
        else:
            self.get_logger().info('系统启动 -> 恢复响应')

    def coordinator_state_callback(self, msg):
        self.coordinator_state = str(msg.data).strip()

    def watchdog_callback(self):
        self._publish_state(self.pump_on)
        if self._gpio_error is not None:
            if not self.polarity_verified:
                self._publish_status(
                    state='FAULT', fault_code='polarity_not_verified',
                    detail='pump polarity is not verified',
                )
            elif not self.hardware_bias_verified:
                self._publish_status(
                    state='FAULT', fault_code='hardware_bias_not_verified',
                    detail='pump input hardware bias is not verified',
                )
            elif not self.active_high:
                self._publish_status(
                    state='FAULT', fault_code='active_low_not_supported_safely',
                    detail=self._gpio_error,
                )
            else:
                self._publish_status(
                    state='FAULT', fault_code=self._fault_code or 'gpio_init_failed',
                    detail=f'pin={self.pump_pin} error={self._gpio_error}',
                )
            return
        if not self.pump_on:
            self._publish_status(state='READY', fault_code='', detail='stopped and ready')
            return
        if self.coordinator_state not in (
            'TITRATING', 'MANUAL_TITRATING', 'PUMP_FORWARD', 'PUMP_TITRATE_TEST'
        ):
            self._stop_pump(f'协调器状态不再授权泵送: {self.coordinator_state}', latch=True)
            return
        now = self.get_clock().now()
        if self.last_true_cmd_time is not None:
            elapsed_cmd = (now - self.last_true_cmd_time).nanoseconds / 1e9
            if elapsed_cmd < 0 or elapsed_cmd > self.COMMAND_WATCHDOG_S:
                self._stop_pump(f'命令心跳超时 {elapsed_cmd:.1f}s', latch=True)
                return
        run = getattr(self, '_flow_run', None)
        if run and (self.coordinator_state != 'PUMP_TITRATE_TEST'
                    or self.titration_duty_percent != run['expected_duty_percent']):
            self._stop_pump('连续测量模式或滴定速度改变', latch=True)
            return
        if self.pump_start_time is not None:
            elapsed_run = (now - self.pump_start_time).nanoseconds / 1e9
            limit = run['duration_s'] if run else self.MAX_CONTINUOUS_RUN_S
            if elapsed_run < 0 or elapsed_run >= limit:
                self._stop_pump(f'连续运行达到 {limit:.0f}s', latch=True)
                return
        # 运行中也必须按周期发布 /pump/status：协调器在滴定中的状态监督要求
        # 2 秒内必有新状态，只在开泵瞬间发布一次会在运行约 2 秒后触发
        # “水泵状态监督失效”误停机。
        self._publish_status(
            f'RUNNING duty={self.applied_duty_percent} state={self.coordinator_state}'
        )

    def _run_command_allowed(self):
        if not self._gpio_ready or self.pwm is None:
            self._publish_state(False)
            self._publish_status(f'FAULT pump_unavailable pin={self.pump_pin} error={self._gpio_error or "not_initialized"}')
            self.get_logger().error('拒绝水泵命令: GPIO驱动未就绪')
            return False
        if not self.system_active:
            self._stop_pump('忽略开泵: 系统已关闭')
            return False
        return True

    def measurement_cmd_cb(self, msg):
        """A numbered, immutable bounded run; repeated messages only refresh its lease."""
        try:
            data = json.loads(str(msg.data))
        except (TypeError, ValueError):
            return
        if not isinstance(data, dict) or data.get('schema') != 1:
            return
        sid, duration, duty = (data.get(k) for k in
                               ('session_id', 'duration_s', 'expected_duty_percent'))
        valid_sid = isinstance(sid, str) and bool(sid.strip()) and len(sid) <= 128
        if data.get('action') == 'STOP_FLOW_MEASUREMENT' and valid_sid:
            self._closed_flow_sessions.append(sid)
            run = getattr(self, '_flow_run', None)
            if (run and run['session_id'] == sid) or not self.pump_on:
                self._stop_pump('连续测量停止指令')
            return
        issued = data.get('issued_at_ns')
        now_ns = self.get_clock().now().nanoseconds
        valid = (data.get('action') == 'RUN_FLOW_MEASUREMENT'
                 and valid_sid
                 and isinstance(issued, int) and not isinstance(issued, bool)
                 and 0 <= now_ns - issued <= 3_000_000_000
                 and not isinstance(duration, bool) and isinstance(duration, (int, float))
                 and math.isfinite(duration) and 0 < duration <= FLOW_MEASUREMENT_MAX_S
                 and not isinstance(duty, bool) and isinstance(duty, (int, float))
                 and math.isfinite(duty) and 1 <= duty <= 100
                 and duty == self.titration_duty_percent)
        if not valid:
            if getattr(self, '_flow_run', None):
                self._stop_pump('连续测量命令参数无效', latch=True)
            return
        if sid in self._closed_flow_sessions or self._run_timeout_latched:
            return
        if (getattr(self, '_last_stop_ns', None) is not None
                and issued < self._last_stop_ns):
            return
        if not self._run_command_allowed() or self.coordinator_state != 'PUMP_TITRATE_TEST':
            return
        run = {'session_id': sid, 'duration_s': float(duration),
               'expected_duty_percent': float(duty)}
        if self.pump_on and self._flow_run != run:
            self._closed_flow_sessions.append(sid)
            self._stop_pump('拒绝运行中更换连续测量编号或时限', latch=True)
            return
        self._flow_run = run
        self._apply_on_command()

    def listener_callback(self, msg):
        if not msg.data:
            self._run_timeout_latched = False
            self._stop_pump('收到指令: 停止')
            return
        if not self._run_command_allowed():
            return
        if msg.data:
            if getattr(self, '_run_timeout_latched', False):
                return
            if getattr(self, '_flow_run', None):
                self._stop_pump('普通泵命令与连续测量冲突', latch=True)
                return
            if self.coordinator_state not in (
                'TITRATING', 'MANUAL_TITRATING', 'PUMP_FORWARD', 'PUMP_TITRATE_TEST'
            ):
                self._stop_pump(f'拒绝开泵: coordinator_state={self.coordinator_state}')
                return
            self._apply_on_command()

    def _apply_on_command(self):
        now = self.get_clock().now()
        self.last_true_cmd_time = now
        if not self.pump_on:
            self.pump_start_time = now
            duty = self._duty_for_state(self.coordinator_state)
            self.applied_duty_percent = duty
            try:
                self.pwm.ChangeDutyCycle(self._output_duty(duty))
            except Exception as exc:
                self._stop_pump('start_output_failed', latch=True)
                self._gpio_ready = False
                self._gpio_error = f'{type(exc).__name__}: {exc}'
                self._publish_status(state='FAULT', fault_code='start_output_failed',
                                     detail=self._gpio_error)
                return
            self._publish_state(True)
            self._publish_status(f'RUNNING duty={duty} state={self.coordinator_state}')
            self.get_logger().info(
                f'收到指令: 开启 (占空比 {duty}% · {self.coordinator_state})')

    def destroy_node(self):
        self._destroying = True
        self._stop_pump('节点退出', publish=False)
        if self.pwm is not None:
            try:
                self.pwm.ChangeDutyCycle(self.inactive_duty_percent)
                self.pwm.stop()
            except Exception:
                pass
            self.pwm = None
        if self._gpio_ready:
            try:
                # Keep the powered driver input actively biased OFF after PWM stops.
                # Do not GPIO.cleanup(pin): cleanup releases it to a floating input.
                GPIO.setup(self.pump_pin, GPIO.OUT, initial=self.inactive_level)
                GPIO.output(self.pump_pin, self.inactive_level)
            except Exception as exc:
                self.get_logger().error(f'退出时无法保持水泵关闭电平: {exc}')
            if not self.hold_inactive_on_exit:
                try:
                    GPIO.cleanup(self.pump_pin)
                except Exception:
                    pass
            self._gpio_ready = False
        super().destroy_node()

    def __del__(self):
        try:
            if getattr(self, 'pwm', None) is not None:
                self.pwm.ChangeDutyCycle(self.inactive_duty_percent)
                self.pwm.stop()
            if getattr(self, '_gpio_ready', False):
                GPIO.output(self.pump_pin, self.inactive_level)
        except Exception:
            pass


def main(args=None):
    rclpy.init(args=args)
    node = PumpDriver()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
