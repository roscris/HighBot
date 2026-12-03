# 直线样品滑台驱动：28BYJ-48 + ULN2003
# 滑台坐标以左侧光轴支撑/挡块共同接触面为X=0；物理范围0..240mm，自动范围24..216mm。
# CAD 02号v9齿条两端各延长14mm只恢复挡块位置啮合，不改变本驱动的0/240零点与行程。
# 换向空行程: 28BYJ减速箱+打印齿隙。反向时先走 stage_reverse_backlash_mm(默认2mm)
# 且不计入坐标；到位/点动后保持通电 stage_jog_hold_s(默认8s)，避免每次断电再吃间隙。
import json
import math
import os
import threading
import time

import rclpy
from rclpy.node import Node
from std_msgs.msg import Bool, Int8, Float32, String

try:
    from .stage_config import DEFAULT_REVERSE_BACKLASH_MM, StageGeometry, reverse_backlash_steps, OPERATOR_COORDINATE_FRAME, TEACH_SPEED_MIN_MM_S, TEACH_SPEED_MAX_MM_S, TEACH_MAX_OFFSET_MM
except ImportError:
    from stage_config import DEFAULT_REVERSE_BACKLASH_MM, StageGeometry, reverse_backlash_steps, OPERATOR_COORDINATE_FRAME, TEACH_SPEED_MIN_MM_S, TEACH_SPEED_MAX_MM_S, TEACH_MAX_OFFSET_MM


CONV_IDLE = 'IDLE'
CONV_MOVING = 'MOVING'
CONV_DONE = 'DONE'
CONV_ABORTED = 'ABORTED'
CONV_STOPPED = 'STOPPED'
CONV_LOCKED = 'LOCKED'
CONV_UNLOCKED = 'UNLOCKED'
CONV_BUSY = 'BUSY'
CONV_IGNORED_LOCKED = 'IGNORED_LOCKED'
CONV_IGNORED_INACTIVE = 'IGNORED_INACTIVE'

HALFSTEP_SEQ = [0b0001, 0b0011, 0b0010, 0b0110, 0b0100, 0b1100, 0b1000, 0b1001]
FULLSTEP_SEQ = [0b0011, 0b0110, 0b1100, 0b1001]


class MockStageBackend:
    def __init__(self, pins):
        self.pins = list(pins)
        self.last_phase = 0

    def setup(self):
        return

    def write_phase(self, phase):
        self.last_phase = int(phase)

    def coils_off(self):
        self.last_phase = 0

    def cleanup(self):
        self.last_phase = 0


class RpiGpioStageBackend:
    def __init__(self, pins):
        try:
            import RPi.GPIO as gpio
        except ImportError as exc:
            raise RuntimeError('真实滑台模式需要安装RPi.GPIO') from exc
        self.GPIO = gpio
        self.pins = list(pins)

    def setup(self):
        self.GPIO.setwarnings(False)
        self.GPIO.setmode(self.GPIO.BCM)
        for pin in self.pins:
            self.GPIO.setup(pin, self.GPIO.OUT, initial=self.GPIO.LOW)

    def write_phase(self, phase):
        for idx, pin in enumerate(self.pins):
            self.GPIO.output(pin, self.GPIO.HIGH if (phase >> idx) & 1 else self.GPIO.LOW)

    def coils_off(self):
        self.write_phase(0)

    def cleanup(self):
        self.GPIO.cleanup(self.pins)


class ConveyorDriver(Node):
    def __init__(self):
        super().__init__('conveyor_driver')
        self._declare_parameters()
        self.geometry = StageGeometry(
            slot_count=int(self.get_parameter('stage_slot_count').value),
            slot_pitch_mm=float(self.get_parameter('stage_slot_pitch_mm').value),
            left_work_x0_mm=float(self.get_parameter('stage_left_work_x0_mm').value),
            right_work_x0_mm=float(self.get_parameter('stage_right_work_x0_mm').value),
            soft_min_x0_mm=float(self.get_parameter('stage_soft_min_x0_mm').value),
            soft_max_x0_mm=float(self.get_parameter('stage_soft_max_x0_mm').value),
            mechanical_min_x0_mm=float(self.get_parameter('stage_mechanical_min_x0_mm').value),
            mechanical_max_x0_mm=float(self.get_parameter('stage_mechanical_max_x0_mm').value),
            endpoint_tolerance_mm=float(self.get_parameter('stage_endpoint_tolerance_mm').value),
        )
        self.geometry.validate()

        self.mock_stage = bool(self.get_parameter('mock_stage').value)
        self.direction_calibrated = bool(self.get_parameter('stage_direction_calibrated').value)
        self.direction_sign = int(self.get_parameter('stage_direction_sign').value)
        if self.direction_sign not in (-1, 0, 1):
            raise ValueError('stage_direction_sign must be -1, 0 or 1')
        if self.direction_calibrated and self.direction_sign not in (-1, 1):
            raise ValueError('calibrated stage direction requires sign -1 or +1')
        if self.mock_stage and not self.direction_calibrated:
            self.direction_calibrated = True
            self.direction_sign = 1

        self.step_mode = str(self.get_parameter('stage_step_mode').value).lower()
        if self.step_mode not in ('half', 'full'):
            raise ValueError('stage_step_mode must be half or full')
        self.step_seq = HALFSTEP_SEQ if self.step_mode == 'half' else FULLSTEP_SEQ
        self.steps_per_rev = int(self.get_parameter('stage_steps_per_rev').value)
        self.mm_per_rev = float(self.get_parameter('stage_mm_per_rev').value)
        self.step_delay_s = float(self.get_parameter('stage_step_delay_s').value)
        self.align_step_delay_s = max(
            self.step_delay_s, float(self.get_parameter('align_step_delay_s').value)
        )
        self.align_max_jog_mm = float(self.get_parameter('align_max_jog_mm').value)
        # 示教余量：MOVE_ABS/JOG_REL 允许超出自动软范围的距离（端部孔按示教
        # 包络向外修正后的定位）。夹紧后保证目标离物理端至少 1mm。
        margin_cap = min(
            self.geometry.soft_min_x0_mm - self.geometry.mechanical_min_x0_mm,
            self.geometry.mechanical_max_x0_mm - self.geometry.soft_max_x0_mm,
        ) - 1.0
        self.teach_margin_mm = max(
            0.0, min(float(self.get_parameter('stage_teach_margin_mm').value), margin_cap)
        )
        self.reverse_backlash_mm = max(0.0, float(self.get_parameter('stage_reverse_backlash_mm').value))
        self.jog_hold_s = max(0.0, float(self.get_parameter('stage_jog_hold_s').value))
        if self.steps_per_rev <= 0 or self.mm_per_rev <= 0 or self.step_delay_s <= 0:
            raise ValueError('invalid stage step parameters')
        self.steps_per_mm = self.steps_per_rev / self.mm_per_rev

        pins = [int(v) for v in self.get_parameter('stage_gpio_pins').value]
        if len(pins) != 4 or len(set(pins)) != 4:
            raise ValueError('stage_gpio_pins must contain four unique BCM pins')
        self.backend = MockStageBackend(pins) if self.mock_stage else RpiGpioStageBackend(pins)
        self.backend.setup()
        self.backend.coils_off()

        self.system_active = False
        self.locked = False
        self.busy = False
        self.reference_valid = False
        self.reference_side = None
        self.reference_epoch = 0
        self.estimated_x0_mm = None
        self.last_reason = 'startup_reference_required'
        self.allow_unreferenced_calibration_jog = bool(self.get_parameter('allow_unreferenced_calibration_jog').value)
        self.manual_speed_min_mm_s = float(self.get_parameter('manual_speed_min_mm_s').value)
        self.manual_speed_max_mm_s = float(self.get_parameter('manual_speed_max_mm_s').value)
        self.manual_speed_step_mm_s = float(self.get_parameter('manual_speed_step_mm_s').value)
        self.manual_command_timeout_s = float(self.get_parameter('manual_command_timeout_s').value)
        if not (0 < self.manual_speed_min_mm_s <= self.manual_speed_max_mm_s):
            raise ValueError('invalid manual speed range')
        if self.manual_speed_step_mm_s <= 0:
            raise ValueError('manual_speed_step_mm_s must be positive')
        if self.manual_command_timeout_s <= 0:
            raise ValueError('manual_command_timeout_s must be positive')
        config_path = str(self.get_parameter('manual_speed_config_path').value).strip()
        if not config_path:
            config_path = os.path.expanduser('~/.config/ivts/manual_stage.json')
        self.manual_speed_config_path = os.path.abspath(os.path.expanduser(config_path))
        default_speed = float(self.get_parameter('manual_speed_default_mm_s').value)
        self.manual_speed_mm_s = self._load_manual_speed(default_speed)
        self.manual_running = False
        self.manual_direction = 0
        self.manual_actual_speed_mm_s = 0.0
        self._manual_stop = threading.Event()
        self._manual_thread = None
        self._manual_lease_deadline = 0.0
        self._lock = threading.RLock()
        self._abort = threading.Event()
        self._abort_reason = None
        # 协作式原位软停（SOFT_STOP）：与 _abort 不同，软停在整步边界停止、
        # 按已执行步数结算位置并保留参考；_abort（锁定/断电/急停类）仍撤销参考。
        self._soft_stop = threading.Event()
        self._active_identity = None
        self._active_mode = None
        self._motion_thread = None
        self._completed_keys = set()
        self._completed_order = []
        self._run_high_water = {}
        self._step_idx = 0
        self._last_logical_direction = None
        self._backlash_remaining_steps = 0
        self._backlash_pending_direction = None
        self._hold_release_timer = None
        self._shutdown = threading.Event()

        self.create_subscription(String, '/conveyor/motion_cmd', self.motion_cmd_cb, 10)
        self.create_subscription(String, '/conveyor/reference_cmd', self.reference_cmd_cb, 10)
        self.create_subscription(Int8, '/conveyor/cmd', self.legacy_cmd_cb, 10)
        self.create_subscription(Float32, '/conveyor/move_mm', self.legacy_move_cb, 10)
        self.create_subscription(String, '/conveyor/align_jog', self.legacy_align_cb, 10)
        self.create_subscription(String, '/conveyor/manual_cmd', self.manual_cmd_cb, 10)
        self.create_subscription(Bool, '/conveyor/lock', self.lock_cb, 10)
        self.create_subscription(Bool, '/system/switch', self.sys_cb, 10)
        self.state_pub = self.create_publisher(String, '/conveyor/state', 10)
        self.status_pub = self.create_publisher(String, '/conveyor/status', 10)
        self.motion_result_pub = self.create_publisher(String, '/conveyor/motion_result', 10)
        self.reference_result_pub = self.create_publisher(String, '/conveyor/reference_result', 10)
        self.status_timer = self.create_timer(0.5, self._publish_status)
        self._publish_state(CONV_IDLE, '驱动就绪，等待人工确认物理端面')
        self._publish_status()

    def _declare_parameters(self):
        defaults = {
            'mock_stage': True,
            'stage_direction_calibrated': False,
            'stage_direction_sign': 0,
            'stage_slot_count': 4,
            'stage_slot_pitch_mm': 64.0,
            'stage_left_work_x0_mm': 24.0,
            'stage_right_work_x0_mm': 216.0,
            'stage_soft_min_x0_mm': 24.0,
            'stage_soft_max_x0_mm': 216.0,
            'stage_mechanical_min_x0_mm': 0.0,
            'stage_mechanical_max_x0_mm': 240.0,
            'stage_endpoint_tolerance_mm': 0.5,
            'stage_steps_per_rev': 2048,
            'stage_mm_per_rev': 80.0,
            'stage_step_mode': 'full',
            'stage_step_delay_s': 0.0035,
            'align_step_delay_s': 0.008,
            'align_max_jog_mm': 4.0,
            # 与 coordinator 的 needle_teach_max_offset_mm 保持一致：端部孔示教
            # 坐标可越过软范围至多该余量，MOVE_ABS/JOG_REL 需放行。
            'stage_teach_margin_mm': TEACH_MAX_OFFSET_MM,
            'stage_reverse_backlash_mm': DEFAULT_REVERSE_BACKLASH_MM,
            'stage_jog_hold_s': 8.0,
            'stage_gpio_pins': [17, 27, 22, 10],
            'allow_unreferenced_calibration_jog': False,
            'manual_speed_default_mm_s': 5.0,
            'manual_speed_min_mm_s': 0.5,
            'manual_speed_max_mm_s': 12.0,
            'manual_speed_step_mm_s': 0.5,
            'manual_command_timeout_s': 1.0,
            'manual_speed_config_path': '',
        }
        for name, default in defaults.items():
            self.declare_parameter(name, default)

    def _load_manual_speed(self, fallback):
        speed = float(fallback)
        try:
            with open(self.manual_speed_config_path, 'r', encoding='utf-8') as handle:
                payload = json.load(handle)
            speed = float(payload.get('speed_mm_s', speed))
        except (OSError, TypeError, ValueError, json.JSONDecodeError):
            pass
        return max(self.manual_speed_min_mm_s, min(self.manual_speed_max_mm_s, speed))

    def _save_manual_speed(self):
        try:
            directory = os.path.dirname(self.manual_speed_config_path)
            if directory:
                os.makedirs(directory, exist_ok=True)
            temp_path = self.manual_speed_config_path + '.tmp'
            with open(temp_path, 'w', encoding='utf-8') as handle:
                json.dump({'schema': 1, 'speed_mm_s': self.manual_speed_mm_s}, handle)
            os.replace(temp_path, self.manual_speed_config_path)
            return True
        except OSError as exc:
            self.get_logger().error(f'保存手动滑台速度失败: {exc}')
            self.last_reason = 'manual_speed_save_failed'
            return False

    def _parse_json(self, text):
        try:
            value = json.loads(str(text))
        except (TypeError, ValueError):
            return None
        return value if isinstance(value, dict) else None

    def _remember_key(self, key):
        self._completed_keys.add(key)
        self._completed_order.append(key)
        if len(self._completed_order) > 256:
            self._completed_keys.discard(self._completed_order.pop(0))

    def _snapshot(self):
        with self._lock:
            return {
                'schema': 1,
                'state': CONV_MOVING if (self.busy or self.manual_running) else (CONV_LOCKED if self.locked else CONV_IDLE),
                'system_active': self.system_active,
                'locked': self.locked,
                'busy': self.busy or self.manual_running,
                'mock': self.mock_stage,
                'direction_calibrated': self.direction_calibrated,
                'direction_sign': self.direction_sign,
                'coordinate_frame': OPERATOR_COORDINATE_FRAME,
                'reference_valid': self.reference_valid,
                'reference_side': self.reference_side,
                'reference_epoch': self.reference_epoch,
                'estimated_x0_mm': self.estimated_x0_mm,
                'soft_min_x0_mm': self.geometry.soft_min_x0_mm,
                'soft_max_x0_mm': self.geometry.soft_max_x0_mm,
                'left_work_x0_mm': self.geometry.left_work_x0_mm,
                'right_work_x0_mm': self.geometry.right_work_x0_mm,
                'active_run_id': self._active_identity[0] if self._active_identity else None,
                'active_command_id': self._active_identity[1] if self._active_identity else None,
                'manual_running': self.manual_running,
                'manual_direction': self.manual_direction,
                'manual_speed_mm_s': self.manual_speed_mm_s,
                'manual_actual_speed_mm_s': self.manual_actual_speed_mm_s,
                'reverse_backlash_mm': self.reverse_backlash_mm,
                'manual_speed_min_mm_s': self.manual_speed_min_mm_s,
                'manual_speed_max_mm_s': self.manual_speed_max_mm_s,
                'manual_speed_step_mm_s': self.manual_speed_step_mm_s,
                'manual_command_timeout_s': self.manual_command_timeout_s,
                'last_reason': self.last_reason,
            }

    def _publish_status(self):
        if not rclpy.ok():
            return
        msg = String()
        msg.data = json.dumps(self._snapshot(), ensure_ascii=False, separators=(',', ':'))
        self.status_pub.publish(msg)

    def _publish_state(self, state, detail=''):
        msg = String(); msg.data = state
        self.state_pub.publish(msg)
        if detail:
            self.get_logger().info(f'[直线滑台] {state} - {detail}')

    def _invalidate_reference(self, reason):
        self.reference_valid = False
        self.reference_side = None
        self.estimated_x0_mm = None
        self._last_logical_direction = None
        self._backlash_remaining_steps = 0
        self._backlash_pending_direction = None
        self.last_reason = str(reason)

    def _remaining_backlash_steps(self, logical_direction):
        """Keep the motor's position within the slack across a cooperative stop."""
        pending = self._backlash_pending_direction
        if pending in (-1, 1):
            if logical_direction == pending:
                return self._backlash_remaining_steps
            total = reverse_backlash_steps(-1, 1, self.reverse_backlash_mm, self.steps_per_mm)
            return max(0, total - self._backlash_remaining_steps)
        return reverse_backlash_steps(
            self._last_logical_direction, logical_direction,
            self.reverse_backlash_mm, self.steps_per_mm,
        )

    def _cancel_hold_release(self):
        timer = self._hold_release_timer
        self._hold_release_timer = None
        if timer is not None:
            timer.cancel()

    def _release_hold(self):
        with self._lock:
            if self.busy or self.manual_running or self._shutdown.is_set():
                return
            try:
                self.backend.coils_off()
            except Exception:
                pass

    def _schedule_hold_release(self):
        self._cancel_hold_release()
        if self.jog_hold_s <= 0 or self.mock_stage:
            try:
                self.backend.coils_off()
            except Exception:
                pass
            return
        timer = threading.Timer(self.jog_hold_s, self._release_hold)
        timer.daemon = True
        self._hold_release_timer = timer
        timer.start()

    def sys_cb(self, msg):
        stop_manual = False
        with self._lock:
            self.system_active = bool(msg.data)
            if not self.system_active:
                stop_manual = self.manual_running
                if self.busy:
                    self._abort_reason = 'system_disabled'
                    self._abort.set()
                elif not stop_manual:
                    self.backend.coils_off()
                self._invalidate_reference('system_disabled')
        if stop_manual:
            self._stop_manual_motion('system_disabled')
        self._publish_status()

    def lock_cb(self, msg):
        stop_manual = False
        with self._lock:
            self.locked = bool(msg.data)
            if self.locked and self.busy:
                self._abort_reason = 'lock_asserted'
                self._abort.set()
                self._invalidate_reference('lock_asserted')
            if self.locked and self.manual_running:
                stop_manual = True
        if stop_manual:
            self._stop_manual_motion('lock_asserted')
        self._publish_state(CONV_LOCKED if self.locked else CONV_UNLOCKED)
        self._publish_status()

    def legacy_cmd_cb(self, msg):
        if int(msg.data) == 0:
            self._request_stop('legacy_stop')
        else:
            self.get_logger().warn('已禁用非零/conveyor/cmd，请使用关联式JOG_REL')

    def legacy_move_cb(self, msg):
        if abs(float(msg.data)) > 1e-9:
            self.get_logger().warn('已禁用/conveyor/move_mm，请使用关联式MOVE_ABS/JOG_REL')

    def legacy_align_cb(self, _msg):
        self.get_logger().warn('已禁用/conveyor/align_jog，请使用/conveyor/motion_cmd JOG_REL')

    def _request_stop(self, reason):
        stop_manual = False
        with self._lock:
            self._invalidate_reference(reason)
            if self.manual_running:
                stop_manual = True
            elif self.busy:
                self._abort_reason = str(reason)
                self._abort.set()
            else:
                self.backend.coils_off()
                self.last_reason = str(reason)
        if stop_manual:
            self._stop_manual_motion(reason)
        self._publish_status()

    def manual_cmd_cb(self, msg):
        data = self._parse_json(msg.data)
        if not data or data.get('schema') != 1:
            return
        action = str(data.get('action', '')).upper()
        if action == 'KEEPALIVE':
            with self._lock:
                if self.manual_running:
                    self._manual_lease_deadline = time.monotonic() + self.manual_command_timeout_s
            return
        if action == 'STOP':
            self._stop_manual_motion('manual_stop')
            return
        if action == 'SET_SPEED':
            try:
                requested = float(data.get('speed_mm_s'))
            except (TypeError, ValueError):
                requested = float('nan')
            if not math.isfinite(requested):
                with self._lock:
                    self.last_reason = 'invalid_manual_speed'
                self._publish_status()
                return
            with self._lock:
                self.manual_speed_mm_s = max(
                    self.manual_speed_min_mm_s,
                    min(self.manual_speed_max_mm_s, requested),
                )
                self.last_reason = 'manual_speed_updated'
                self._save_manual_speed()
            self._publish_status()
            return
        if action == 'ADJUST_SPEED':
            try:
                delta = float(data.get('delta_mm_s'))
            except (TypeError, ValueError):
                delta = float('nan')
            if not math.isfinite(delta):
                return
            with self._lock:
                self.manual_speed_mm_s = max(
                    self.manual_speed_min_mm_s,
                    min(self.manual_speed_max_mm_s, self.manual_speed_mm_s + delta),
                )
                self.last_reason = 'manual_speed_updated'
                self._save_manual_speed()
            self._publish_status()
            return
        if action != 'START':
            return
        try:
            direction = int(data.get('direction', 0))
        except (TypeError, ValueError, OverflowError):
            direction = 0
        if direction not in (-1, 1):
            return
        self._start_manual_motion(direction)

    def _start_manual_motion(self, direction):
        with self._lock:
            reason = None
            if self._shutdown.is_set(): reason = 'shutdown'
            elif not self.system_active: reason = 'inactive'
            elif not self.direction_calibrated: reason = 'direction_not_calibrated'
            elif self.locked: reason = 'locked'
            elif self.reference_valid: reason = 'reference_already_valid'
            elif self.busy or self.manual_running: reason = 'busy'
            if reason:
                self.last_reason = f'manual_rejected:{reason}'
                self._publish_status()
                return
            self._invalidate_reference('manual_continuous_motion')
            self._cancel_hold_release()
            self.manual_running = True
            self.manual_direction = int(direction)
            self.manual_actual_speed_mm_s = self.manual_speed_mm_s * self.manual_direction
            self._manual_lease_deadline = time.monotonic() + self.manual_command_timeout_s
            self._manual_stop.clear()
            worker = threading.Thread(target=self._run_manual_motion, daemon=True)
            self._manual_thread = worker
            self.last_reason = 'manual_running'
            self._publish_state(CONV_MOVING, f'MANUAL direction={direction:+d} speed={self.manual_speed_mm_s:.2f}mm/s')
        self._publish_status()
        worker.start()

    def _stop_manual_motion(self, reason):
        with self._lock:
            worker = self._manual_thread
            if self.manual_running:
                self._manual_stop.set()
            else:
                try:
                    self.backend.coils_off()
                except Exception:
                    pass
                self.last_reason = str(reason)
                self.manual_actual_speed_mm_s = 0.0
                self._publish_status()
                return
        if worker and worker is not threading.current_thread() and worker.is_alive():
            worker.join(timeout=2.0)

    def _run_manual_motion(self):
        error = None
        try:
            while not self._manual_stop.is_set() and not self._shutdown.is_set():
                with self._lock:
                    if time.monotonic() > self._manual_lease_deadline:
                        self.last_reason = 'manual_command_timeout'
                        break
                    motor_direction = self.manual_direction * self.direction_sign
                    speed = max(self.manual_speed_min_mm_s, min(self.manual_speed_max_mm_s, self.manual_speed_mm_s))
                    self.manual_actual_speed_mm_s = speed * self.manual_direction
                    delay = 1.0 / (speed * self.steps_per_mm)
                    self._step_idx = (self._step_idx + motor_direction) % len(self.step_seq)
                    self.backend.write_phase(self.step_seq[self._step_idx])
                if not self.mock_stage:
                    time.sleep(delay)
                else:
                    time.sleep(min(delay, 0.001))
        except Exception as exc:
            error = 'manual_driver_error'
            self.get_logger().error(f'手动连续运动异常: {exc}')
        with self._lock:
            try:
                self.backend.coils_off()
            except Exception:
                error = error or 'manual_driver_error'
            self.manual_running = False
            self.manual_direction = 0
            self.manual_actual_speed_mm_s = 0.0
            self._manual_thread = None
            self._manual_stop.clear()
            self._invalidate_reference(error or 'manual_motion_stopped')
            self._publish_state(CONV_ABORTED if error else CONV_STOPPED, error or 'manual_stop')
        self._publish_status()

    def reference_cmd_cb(self, msg):
        data = self._parse_json(msg.data)
        request_id = str(data.get('request_id', '')) if data else ''
        side = str(data.get('side', '')).upper() if data else ''
        status = 'REJECTED'; reason = 'invalid_command'; x0 = None
        with self._lock:
            if data and data.get('schema') == 1 and request_id and side in ('LEFT', 'RIGHT'):
                if not self.system_active:
                    reason = 'inactive'
                elif self.locked:
                    reason = 'locked'
                elif self.busy or self.manual_running:
                    reason = 'busy'
                elif self.reference_valid:
                    reason = 'reference_already_valid'
                elif not self.direction_calibrated:
                    reason = 'direction_not_calibrated'
                else:
                    x0 = self.geometry.mechanical_endpoint_x0(side)
                    self.backend.coils_off()
                    self.reference_epoch += 1
                    self.reference_valid = True
                    self.reference_side = side
                    self.estimated_x0_mm = x0
                    self._last_logical_direction = None
                    self._backlash_remaining_steps = 0
                    self._backlash_pending_direction = None
                    self.last_reason = 'reference_confirmed'
                    status = 'DONE'; reason = 'none'
        result = {
            'schema': 1, 'request_id': request_id, 'status': status, 'reason': reason,
            'side': side or None, 'estimated_x0_mm': x0,
            'reference_epoch': self.reference_epoch, 'reference_valid': self.reference_valid,
        }
        out = String(); out.data = json.dumps(result, ensure_ascii=False, separators=(',', ':'))
        self.reference_result_pub.publish(out)
        self._publish_status()

    def _reject_motion(self, run_id, command_id, mode, reason, target=None, delta=None):
        result = {
            'schema': 2, 'run_id': run_id, 'command_id': command_id, 'mode': mode,
            'status': 'REJECTED', 'reason': reason, 'start_x0_mm': self.estimated_x0_mm,
            'target_x0_mm': target, 'delta_mm': delta, 'estimated_x0_mm': self.estimated_x0_mm,
            'requested_steps': 0, 'completed_steps': 0,
            'reference_valid': self.reference_valid, 'reference_epoch': self.reference_epoch,
        }
        msg = String(); msg.data = json.dumps(result, ensure_ascii=False, separators=(',', ':'))
        self.motion_result_pub.publish(msg)
        self._remember_key((run_id, command_id))

    def motion_cmd_cb(self, msg):
        data = self._parse_json(msg.data)
        if not data:
            return
        run_id = str(data.get('run_id', ''))
        mode = str(data.get('mode', ''))
        try:
            command_id = int(data.get('command_id', -1))
        except (TypeError, ValueError, OverflowError):
            return
        if data.get('schema') == 2 and mode == 'SOFT_STOP':
            # 原位软停：只作用于完全匹配的在途关联运动；不发布独立结果——
            # 被软停的运动会以 ABORTED/soft_pause 终态回报（参考保持有效）。
            # 若运动已经结束，此命令自然失效（其终态已经/即将发布）。
            with self._lock:
                if (run_id, command_id) == self._active_identity and self._active_mode in ('MOVE_ABS', 'REFERENCE_EXIT', 'JOG_REL'):
                    self._soft_stop.set()
            return
        if data.get('schema') != 2 or not run_id or command_id < 0 or mode not in ('MOVE_ABS', 'JOG_REL', 'CALIBRATE_JOG', 'REFERENCE_EXIT'):
            if run_id and command_id >= 0:
                self._reject_motion(run_id, command_id, mode, 'invalid_command')
            return
        key = (run_id, command_id)
        with self._lock:
            if key == self._active_identity or key in self._completed_keys:
                return
            high_water = self._run_high_water.get(run_id, -1)
            if command_id <= high_water:
                self._reject_motion(run_id, command_id, mode, 'duplicate_id')
                return
            self._run_high_water[run_id] = command_id
            calibration_jog = mode == 'CALIBRATE_JOG'
            reference_exit = mode == 'REFERENCE_EXIT'
            try:
                if mode in ('MOVE_ABS', 'REFERENCE_EXIT'):
                    target = float(data.get('target_x0_mm'))
                    delta = None if self.estimated_x0_mm is None else target - self.estimated_x0_mm
                elif calibration_jog:
                    delta = float(data.get('delta_mm'))
                    target = None
                else:
                    delta = float(data.get('delta_mm'))
                    target = None if self.estimated_x0_mm is None else self.estimated_x0_mm + delta
            except (TypeError, ValueError):
                self._reject_motion(run_id, command_id, mode, 'invalid_mm')
                return
            if not math.isfinite(delta if calibration_jog else (target if target is not None else float('nan'))):
                self._reject_motion(run_id, command_id, mode, 'invalid_mm')
                return
            speed = None
            low = self.geometry.soft_min_x0_mm - self.teach_margin_mm
            high = self.geometry.soft_max_x0_mm + self.teach_margin_mm
            if mode == 'JOG_REL' and 'speed_mm_s' in data:
                try:
                    speed = float(data['speed_mm_s'])
                    low = float(data['min_x0_mm'])
                    high = float(data['max_x0_mm'])
                    if (not all(math.isfinite(v) for v in (speed, low, high))
                            or not TEACH_SPEED_MIN_MM_S <= speed <= TEACH_SPEED_MAX_MM_S
                            or low > high
                            or low < self.geometry.soft_min_x0_mm - self.teach_margin_mm
                            or high > self.geometry.soft_max_x0_mm + self.teach_margin_mm
                            or self.estimated_x0_mm is None
                            or not low - 1e-6 <= self.estimated_x0_mm <= high + 1e-6
                            or not low - 1e-6 <= target <= high + 1e-6):
                        raise ValueError('invalid teach speed or envelope')
                except (KeyError, TypeError, ValueError, OverflowError):
                    self._reject_motion(run_id, command_id, mode, 'invalid_teach_envelope', target, delta)
                    return
            reason = None
            if self._shutdown.is_set(): reason = 'shutdown'
            elif not self.system_active: reason = 'inactive'
            elif calibration_jog and not self.allow_unreferenced_calibration_jog: reason = 'calibration_jog_disabled'
            elif not calibration_jog and not self.direction_calibrated: reason = 'direction_not_calibrated'
            elif not calibration_jog and (not self.reference_valid or self.estimated_x0_mm is None): reason = 'reference_required'
            elif self.locked: reason = 'locked'
            elif self.busy or self.manual_running: reason = 'busy'
            elif mode in ('JOG_REL', 'CALIBRATE_JOG') and abs(delta) > min(1.0 if calibration_jog else self.align_max_jog_mm, self.align_max_jog_mm): reason = 'distance_limit'
            elif reference_exit and not (
                (self.reference_side == 'LEFT'
                 and abs(self.estimated_x0_mm - self.geometry.mechanical_min_x0_mm) <= self.geometry.endpoint_tolerance_mm
                 and abs(target - self.geometry.left_work_x0_mm) <= self.geometry.endpoint_tolerance_mm
                 and delta > 0)
                or
                (self.reference_side == 'RIGHT'
                 and abs(self.estimated_x0_mm - self.geometry.mechanical_max_x0_mm) <= self.geometry.endpoint_tolerance_mm
                 and abs(target - self.geometry.right_work_x0_mm) <= self.geometry.endpoint_tolerance_mm
                 and delta < 0)
            ): reason = 'invalid_reference_exit'
            elif not calibration_jog and not reference_exit and not self.geometry.inside_soft_limits(target, tolerance=self.teach_margin_mm): reason = 'soft_limit'
            if reason:
                self._reject_motion(run_id, command_id, mode, reason, target, delta)
                return
            ideal_steps = abs(delta) * self.steps_per_mm
            # An absolute target can already be the closest reachable position.
            # Forcing one step here oscillates around it and needlessly reverses.
            minimum_steps = 0 if mode in ('MOVE_ABS', 'REFERENCE_EXIT') or delta == 0 else 1
            candidates = sorted({max(minimum_steps, int(math.floor(ideal_steps))),
                                 max(minimum_steps, int(math.ceil(ideal_steps)))})
            logical_direction = 1 if delta > 0 else -1
            valid_candidates = []
            for candidate_steps in candidates:
                projected = None if self.estimated_x0_mm is None else (
                    self.estimated_x0_mm + logical_direction * candidate_steps / self.steps_per_mm
                )
                if speed is not None and not low - 1e-6 <= projected <= high + 1e-6:
                    continue
                if calibration_jog or projected is None or self.geometry.inside_soft_limits(projected, tolerance=self.teach_margin_mm) or reference_exit:
                    if not reference_exit or (
                        self.geometry.soft_min_x0_mm <= projected <= self.geometry.soft_max_x0_mm
                    ):
                        valid_candidates.append((abs(candidate_steps - ideal_steps), candidate_steps))
            if not valid_candidates:
                self._reject_motion(run_id, command_id, mode, 'quantized_soft_limit', target, delta)
                return
            steps = min(valid_candidates)[1]
            logical_direction = 1 if delta > 0 else -1
            motor_direction = logical_direction if calibration_jog else logical_direction * self.direction_sign
            backlash_steps = self._remaining_backlash_steps(logical_direction) if steps else 0
            self._cancel_hold_release()
            self.busy = True
            self._active_identity = key
            self._active_mode = mode
            self._abort.clear(); self._abort_reason = None
            self._soft_stop.clear()
            start_x0 = self.estimated_x0_mm
            epoch = self.reference_epoch
            worker = threading.Thread(
                target=self._run_motion,
                args=(run_id, command_id, mode, start_x0, target, delta, steps, backlash_steps, motor_direction, logical_direction, epoch, speed),
                daemon=True,
            )
            self._motion_thread = worker
            self._publish_state(CONV_MOVING, f'{mode} -> ' + (f'x0={target:.3f}' if target is not None else f'delta={delta:+.3f}'))
        self._publish_status()
        worker.start()

    def _run_motion(self, run_id, command_id, mode, start_x0, target, requested_delta, steps, backlash_steps, motor_direction, logical_direction, epoch, speed_mm_s=None):
        completed = 0; backlash_done = 0; error = None; soft = False
        delay = (1.0 / (speed_mm_s * self.steps_per_mm) if speed_mm_s is not None
                 else self.align_step_delay_s if mode == 'JOG_REL' else self.step_delay_s)
        total = int(backlash_steps) + int(steps)
        try:
            # Re-energize the last phase before stepping so reverse does not
            # spend the first commanded step just recapturing an unpowered rotor.
            if total:
                with self._lock:
                    self.backend.write_phase(self.step_seq[self._step_idx])
            if total and not self.mock_stage:
                time.sleep(delay)
            for idx in range(total):
                with self._lock:
                    if self._abort.is_set():
                        break
                    if self._soft_stop.is_set():
                        soft = True
                        break
                    self._step_idx = (self._step_idx + motor_direction) % len(self.step_seq)
                    self.backend.write_phase(self.step_seq[self._step_idx])
                time.sleep(0 if self.mock_stage else delay)
                if idx < int(backlash_steps):
                    backlash_done += 1
                else:
                    completed += 1
        except Exception as exc:
            error = 'driver_error'
            self.get_logger().error(f'滑台步进异常: {exc}')
        with self._lock:
            soft_ok = soft and error is None and self._abort_reason is None
            reason = error or self._abort_reason or ('soft_pause' if soft_ok else None)
            executed_delta = (1 if requested_delta > 0 else -1) * completed / self.steps_per_mm
            finished = completed == steps and backlash_done == int(backlash_steps) and reason is None
            hold_coils = (
                (finished or soft_ok) and total > 0 and mode in ('JOG_REL', 'MOVE_ABS', 'REFERENCE_EXIT')
                and self.jog_hold_s > 0 and not self.mock_stage
            )
            try:
                if not hold_coils:
                    self.backend.coils_off()
            except Exception:
                finished = False; soft_ok = False; reason = 'driver_error'; hold_coils = False
            if finished and mode == 'CALIBRATE_JOG':
                self._invalidate_reference('calibration_jog_completed')
            elif finished:
                self.estimated_x0_mm = float(start_x0) + executed_delta
                if total:
                    self._last_logical_direction = int(logical_direction)
                    self._backlash_remaining_steps = 0
                    self._backlash_pending_direction = None
                self.last_reason = 'none'
            elif soft_ok:
                # 协作软停：整步边界停止，位置按已计入行程的步数结算，参考保留。
                self.estimated_x0_mm = float(start_x0) + executed_delta
                if backlash_done < int(backlash_steps):
                    self._backlash_pending_direction = int(logical_direction)
                    self._backlash_remaining_steps = int(backlash_steps) - backlash_done
                elif backlash_done or completed:
                    self._last_logical_direction = int(logical_direction)
                    self._backlash_remaining_steps = 0
                    self._backlash_pending_direction = None
                self.last_reason = 'soft_pause'
            else:
                self._invalidate_reference(reason or 'incomplete_motion')
            if hold_coils:
                self._schedule_hold_release()
            status = 'DONE' if finished else 'ABORTED'
            result = {
                'schema': 2, 'run_id': run_id, 'command_id': command_id, 'mode': mode,
                'status': status, 'reason': reason or 'none', 'start_x0_mm': start_x0,
                'target_x0_mm': target, 'delta_mm': requested_delta,
                'executed_mm': executed_delta, 'estimated_x0_mm': self.estimated_x0_mm,
                'signed_requested_steps': (1 if requested_delta > 0 else -1) * steps,
                'signed_completed_steps': (1 if requested_delta > 0 else -1) * completed,
                'requested_steps': steps, 'completed_steps': completed,
                'backlash_steps': int(backlash_steps), 'backlash_completed_steps': backlash_done,
                'reference_valid': self.reference_valid, 'reference_epoch': epoch,
            }
            out = String(); out.data = json.dumps(result, ensure_ascii=False, separators=(',', ':'))
            self.motion_result_pub.publish(out)
            self._remember_key((run_id, command_id))
            self.busy = False; self._active_identity = None; self._active_mode = None
            self._motion_thread = None; self._abort.clear(); self._abort_reason = None
            self._soft_stop.clear()
            self._publish_state(CONV_DONE if finished else (CONV_STOPPED if soft_ok else CONV_ABORTED))
        self._publish_status()

    def destroy_node(self):
        self._shutdown.set()
        self._cancel_hold_release()
        self._stop_manual_motion('shutdown')
        self._request_stop('shutdown')
        with self._lock:
            worker = self._motion_thread
        if worker and worker is not threading.current_thread() and worker.is_alive():
            worker.join(timeout=2.0)
        try:
            self.backend.cleanup()
        except Exception:
            pass
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = ConveyorDriver()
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
