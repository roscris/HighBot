# 协调器 (coordinator.py)
# 负责把 [人工装卸 / 直线样品滑台 / 滴定泵 / 视觉] 整合成一个有限状态机, 防止冲突.
#
# 左右以用户面对设备的正面照片为准；瓶号从照片左到右1、2、3、4。
# 2026-10-16起使用operator_front_v1，旧左右方向与旧标定记录不得沿用。
# 瓶号定义(按托盘物理左到右): 1号瓶@216mm, 2号瓶@152mm, 3号瓶@88mm, 4号瓶@24mm。
# 内部 slot 索引沿用几何定义 slot_target_x0(idx)=216-64*idx, 即
#   slot3=4号(24), slot2=3号(88), slot1=2号(152), slot0=1号(216)。
# 装卸区: 托盘在左工作端(24mm)时, 左端装卸区可交接 2号/1号瓶(slot1/0);
#         托盘在右工作端(216mm)时, 右端装卸区可交接 4号/3号瓶(slot3/2)。
#
# 4孔滑台连续流程(装入一对后向对侧扫描滴定这一对):
#   1) 操作者选择启动端并确认滑台已在该物理端(0/240mm)。确认只锁定坐标, 不再
#      向内离端 24mm；开始标定或滴定后直接在当前物理端装瓶, 随后按示教/名义
#      孔位绝对定位。CAD 02号v9齿条两端各+14mm只保证挡块位置啮合, 0/240基准不变。
#   2) 标定完成后四瓶都在托盘上: 首轮从起始端一路扫到对侧, 按顺序滴定全部四瓶
#      (左端起 4→3→2→1号, 右端起 1→2→3→4号), 无需先装瓶。
#   3) 到达对侧端后交接: 卸下位于该端装卸区、已反应的一对, 装上两只新瓶并确认,
#      然后向另一端扫描滴定刚装入的这一对(左端装2/1号→滴2号(152)→1号(216);
#      右端装4/3号→滴3号(88)→4号(24))。
#   4) 每次扫描结束正好落在另一工作端, 继续交接该端的已反应一对, 如此往复循环,
#      直到操作者点击“暂停本次流程”(参考保持有效, 可继续)或软件全停(参考失效)。
#   5) 每个瓶到针下后先由视觉判断是否已呈终点(碘液颜色), 已完成则跳过。
#      滴定停泵后静置（默认 120 秒，网页可改）再复检：颜色回褪则补滴，持续淡黄则进入下一瓶。
#      装/卸瓶状态等待网页人工确认按钮。
#
# 视觉职责(瓶子为全透明后): 视觉不再寻找/跟踪瓶子, 只在固定针下观察区做
# 碘液终点颜色检测(预检基线 + 滴定终点)。孔位对准完全依赖滑台绝对定位 +
# 四孔示教标定。
#
# 四孔示教标定(与运行扫描同轨迹, 两端各装一次瓶):
#   左端起: 确认最左端 → 装2/1号瓶并确认 → 移到152mm示教2号 → 216mm示教1号
#           → 到最右端装4/3号瓶并确认 → 88mm示教3号 → 24mm示教4号 → 回最左端完成。
#   右端起为镜像。完成即保存并启用记录; 四只瓶保留在托盘上, 可直接开始完整流程。
import rclpy
from rclpy.node import Node
from std_msgs.msg import Bool, String, Empty, Int8, Float32
import math
import os
import uuid
import json
from datetime import datetime, timezone

try:
    from .calibration_store import atomic_write_json, load_record
except ImportError:
    from calibration_store import atomic_write_json, load_record

try:
    from .stage_config import StageGeometry, OPERATOR_COORDINATE_FRAME, TEACH_SPEED_MIN_MM_S, TEACH_SPEED_MAX_MM_S, TEACH_MAX_OFFSET_MM
except ImportError:
    from stage_config import StageGeometry, OPERATOR_COORDINATE_FRAME, TEACH_SPEED_MIN_MM_S, TEACH_SPEED_MAX_MM_S, TEACH_MAX_OFFSET_MM

# ─────────── 直线样品滑台 / 滴定位 ───────────
POST_TITRATE_S     = 120.0    # 默认静置秒数；运行时以网页设置为准
POST_TITRATE_S_MIN = 10.0
POST_TITRATE_S_MAX = 600.0
SAFE_MAX_TITRATE_S = 180.0    # 滴定超时保护 (3 分钟没出终点就强停)

STAGE_SLOT_COUNT = 4
STAGE_SLOT_PITCH_MM = 64.0
STAGE_LEFT_WORK_X0_MM = 24.0
STAGE_RIGHT_WORK_X0_MM = 216.0
STAGE_SOFT_MIN_X0_MM = 24.0
STAGE_SOFT_MAX_X0_MM = 216.0
STAGE_ENDPOINT_TOLERANCE_MM = 0.5
STAGE_MOVE_TIMEOUT_S = 45.0
STAGE_STOP_DRAIN_TIMEOUT_S = 5.0
STAGE_STATUS_STALE_TIMEOUT_S = 2.0
PUMP_STOP_FEEDBACK_TIMEOUT_S = 2.0
PUMP_FLOW_MEASUREMENT_MAX_S = 600.0  # 专用连续出液测量上限；普通维护时长保持不变
STAGE_VISUAL_REARM_S = 1.2          # 进入样品预检后的视觉稳定期: 等待滑台振动/曝光/去抖稳定
INSPECT_FALSE_CONFIRM_MSGS = 3  # 新瓶到针下后, 至少收到多帧“未达终点”观测才允许开泵
BOTTLE_VERIFY_TIMEOUT_S = 8.0

# 扫描滴定顺序：在该端装瓶确认后，向对侧扫描滴定“刚装入的这一对”。
SWEEP_PAIR_SLOTS = {
    'LEFT':  [1, 0],  # 左端装2/1号后向右扫描：2号瓶(slot1, 152mm) -> 1号瓶(slot0, 216mm)
    'RIGHT': [2, 3],  # 右端装4/3号后向左扫描：3号瓶(slot2, 88mm) -> 4号瓶(slot3, 24mm)
}
# 标定完成后四瓶都在托盘上时的首轮全瓶顺序（从起始端一路扫描到对侧）。
FIRST_PASS_SLOTS = {
    'LEFT':  [3, 2, 1, 0],  # 4号(24) -> 3号(88) -> 2号(152) -> 1号(216)
    'RIGHT': [0, 1, 2, 3],  # 1号(216) -> 2号(152) -> 3号(88) -> 4号(24)
}

# 端部交接(装卸)孔位：托盘停在该工作端时，物理上位于该端装卸区的两个孔。
ENDPOINT_TRANSFER_SLOTS = {
    'RIGHT': [2, 3],  # 右端交接：4号瓶、3号瓶(slot3/2)
    'LEFT': [0, 1],   # 左端交接：2号瓶、1号瓶(slot1/0)
}
# 绝对定位"已到位"判定阈值：一整步约0.039mm，量化误差最大约0.024mm。
# 工作端(24/216)恰在软限位边界上，小于一步的残差无法再驱动，视为已到位。
STAGE_POSITION_EPSILON_MM = 0.05


def _sample_stage_x(slot_idx):
    """返回指定孔位对准X=226时，以左侧共同端面为零点的滑台坐标。"""
    return STAGE_RIGHT_WORK_X0_MM - float(slot_idx) * STAGE_SLOT_PITCH_MM


def _valid_stage_feedback(data):
    """Reject malformed telemetry before it can renew freshness or settle motion."""
    if not isinstance(data, dict):
        return False
    for key in ('busy', 'manual_running', 'system_active', 'locked', 'reference_valid'):
        if key in data and not isinstance(data[key], bool):
            return False
    for key in ('reference_epoch', 'estimated_x0_mm'):
        value = data.get(key)
        if value is None:
            if key == 'reference_epoch' and key in data:
                return False
            continue
        try:
            numeric = float(value)
        except (TypeError, ValueError, OverflowError):
            return False
        if isinstance(value, bool) or not math.isfinite(numeric):
            return False
        if key == 'reference_epoch' and (not isinstance(value, int) or numeric < 0):
            return False
    return True


class Coordinator(Node):
    def __init__(self):
        super().__init__('coordinator')

        # ────── 订阅 ──────
        self.create_subscription(Empty,  '/cycle/start',     self.cycle_start_cb,  10)
        self.create_subscription(Empty,  '/cycle/abort',     self.cycle_abort_cb,  10)
        self.create_subscription(String, '/cycle/start_side', self.start_side_cb,   10)
        self.create_subscription(String, '/cycle/manual_ack', self.manual_ack_cb,   10)
        self.create_subscription(String, '/cycle/reference_confirm', self.reference_confirm_cb, 10)
        self.create_subscription(String, '/web/system_request', self.web_system_request_cb, 10)
        self.create_subscription(String, '/web/command', self.web_command_cb, 10)
        self.create_subscription(String, '/conveyor/state',  self.stage_state_cb,  10)
        self.create_subscription(Bool,   '/titration/done',  self.titrate_done_cb, 10)
        self.create_subscription(String, '/titration/vision_error', self.vision_error_cb, 10)
        self.create_subscription(Bool,   '/manual/pump_cmd', self.manual_pump_cmd_cb, 10)
        self.create_subscription(Bool,   '/pump/state',      self.pump_state_cb,    10)
        self.create_subscription(String, '/pump/status',     self.pump_status_cb,   10)
        self.create_subscription(String, '/vision/heartbeat', self.vision_heartbeat_cb, 10)
        self.create_subscription(String, '/vision/observation', self.vision_observation_cb, 10)
        self.create_subscription(String, '/web/control_heartbeat', self.web_control_heartbeat_cb, 10)
        self.create_subscription(String, '/cycle/manual_stage_cmd', self.stage_manual_cmd_cb, 10)
        self.create_subscription(String, '/conveyor/status', self.stage_status_cb, 10)
        self.create_subscription(String, '/conveyor/reference_result', self.stage_reference_result_cb, 10)
        self.create_subscription(String, '/conveyor/motion_result', self.stage_motion_result_cb, 10)
        self.create_subscription(String, '/camera/status', self.camera_status_cb, 10)
        self.create_subscription(String, '/camera/heartbeat', self.camera_heartbeat_cb, 10)
        # /pump_cmd is the actuator command topic. We still listen for unexpected
        # external stops, but manual starts must use /manual/pump_cmd.
        self.create_subscription(Bool,   '/pump_cmd',        self.pump_cmd_cb,     10)

        # ────── 发布 ──────
        # 兼容旧网页/驱动: 直线滑台 topic 暂时继续叫 /conveyor/*。
        self.stage_lock_pub = self.create_publisher(Bool,    '/conveyor/lock',     10)
        self.stage_cmd_pub  = self.create_publisher(Int8,    '/conveyor/cmd',      10)
        self.stage_move_pub = self.create_publisher(Float32, '/conveyor/move_mm',  10)
        self.stage_motion_pub = self.create_publisher(String, '/conveyor/motion_cmd', 10)
        self.stage_manual_pub = self.create_publisher(String, '/conveyor/manual_cmd', 10)
        self.stage_reference_pub = self.create_publisher(String, '/conveyor/reference_cmd', 10)
        self.coordinator_status_pub = self.create_publisher(String, '/coordinator/status', 10)
        self.system_switch_pub = self.create_publisher(Bool, '/system/switch', 10)
        self.pump_pub       = self.create_publisher(Bool,    '/pump_cmd',          10)
        self.pump_config_pub = self.create_publisher(String, '/pump/config_cmd',   10)
        self.pump_measurement_pub = self.create_publisher(String, '/pump/measurement_cmd', 10)
        self.state_pub      = self.create_publisher(String,  '/coordinator/state', 10)
        self.prompt_pub     = self.create_publisher(String,  '/coordinator/prompt', 10)
        self.calibration_status_pub = self.create_publisher(String, '/calibration/status', 10)

        # ────── 状态 ──────
        self.state = 'IDLE'
        self.system_active = False
        self.start_side = 'RIGHT'          # 默认从操作者正面右端启动；网页可另选
        self._cycle_paused = False         # 暂停后参考仍有效, 可从当前端继续
        self._paused_resume = None
        self.stage_pos_mm = None
        self.target_stage_pos_mm = None
        self.current_side = None
        self.current_pair_slots = []
        self.current_pair_index = 0
        self.loaded_slots = [False] * STAGE_SLOT_COUNT
        # 已反应(已滴定或预检判定已达终点)但尚未卸下的孔位；卸瓶确认后清除。
        self.reacted_slots = [False] * STAGE_SLOT_COUNT
        self.bottle_in_roi = False
        self.bottle_complete = False
        self._inspect_complete_seen = False
        self._inspect_false_count = 0
        self._pending_manual_ack = None
        self._next_side_after_move = None
        self._titration_done_seen = False
        self._last_error_reason = ''
        self._last_pump_command = None
        self._pump_command_seq = 0
        self.pump_state = False
        self._pump_status = None
        self._pump_status_t = None
        self.PUMP_STATUS_STALE_TIMEOUT_S = 2.0
        self._pump_expect_running = False
        self._pump_start_feedback_grace_t = None
        self._pump_stop_sent_t = None
        self.PUMP_STOP_FEEDBACK_GRACE_S = 2.0
        self._stop_titration_requested = False
        self._reset_move_side = None
        self._pump_heartbeat_timer = None
        self._pump_maintenance_timer = None
        self._pump_maintenance_stop_timer = None
        self._pump_maintenance = None
        self.declare_parameter('allow_pump_maintenance', True)
        self.declare_parameter('pump_forward_max_s', 30.0)
        self.declare_parameter('pump_titrate_test_max_s', 30.0)
        self.declare_parameter('pump_maintenance_lease_timeout_s', 1.0)
        self.ALLOW_PUMP_MAINTENANCE = bool(self.get_parameter('allow_pump_maintenance').value)
        self.PUMP_FORWARD_MAX_S = min(60.0, max(1.0, float(self.get_parameter('pump_forward_max_s').value)))
        # 滴定流量出水：与预充/冲洗同一套按住维护会话，但泵驱动按滴定占空比
        # 运行，用于称重法标定/校验滴定流量。
        self.PUMP_TITRATE_TEST_MAX_S = min(60.0, max(1.0, float(self.get_parameter('pump_titrate_test_max_s').value)))
        self.PUMP_MAINTENANCE_LEASE_TIMEOUT_S = min(1.5, max(0.3, float(self.get_parameter('pump_maintenance_lease_timeout_s').value)))
        self._disconnect_ack = None
        self._disconnect_request = None
        self._last_admission_signature = None
        self._delayed_pump_timer = None
        self._vision_watchdog_timer = None
        self._last_vision_heartbeat_t = None
        self._last_web_control_heartbeat_t = None
        self._web_control_session = None
        self._web_control_authorized = False
        self.declare_parameter('web_control_timeout_s', 3.0)
        self.WEB_CONTROL_TIMEOUT_S = float(self.get_parameter('web_control_timeout_s').value)
        if self.WEB_CONTROL_TIMEOUT_S <= 0.0:
            raise ValueError('web_control_timeout_s must be positive')
        self._last_vision_frame = -1
        self._inspect_enter_frame = -1
        self._inspect_enter_t = None
        self._inspect_last_observation_frame = -1
        self._inspect_baseline_ready = False
        self._last_camera_status = {}
        self._last_camera_heartbeat_t = None
        self.CAMERA_PIPELINE_ID = 'uvc-mjpg-720p30-analysis-720p-v2'
        self.CAMERA_MIN_FPS = 20.0
        self.VISION_STALE_TIMEOUT_S = 2.5
        self._post_wait_timer = None
        self._titrate_start_t = None
        self._titration_done_seen = False
        self._titration_round = 0
        self._post_recheck = False
        self._safety_timer = None
        self._stage_timer = None
        self._stage_stop_timer = None
        self._run_id = None
        self._motion_command_seq = 0
        self._pending_stage_motion = None
        self._pending_manual_stage_start = None
        self._manual_stage_session = None
        self._deferred_stage_message = None
        self._completed_stage_motion_keys = set()
        self._completed_stage_motion_order = []
        self._stage_position_known = False
        self._stage_status = None
        self._stage_status_t = None
        self._stage_reference_epoch = 0
        self._pending_reference_request = None
        self._reference_exit_intent = None
        self._stop_drain_reason = None
        self._manual_visual = {
            'active': False, 'phase': 'IDLE', 'blocking_reason': None,
            'sample_confirmed': False,
            'endpoint_absent_confirmed': False, 'baseline_ready': False,
            'retryable': True, 'last_outcome': None,
        }
        self._manual_visual_mode = False
        self._manual_complete_count = 0
        self.declare_parameter('needle_teach_max_offset_mm', TEACH_MAX_OFFSET_MM)
        self.ALIGNMENT_RECORD_ID = ''
        self.declare_parameter('alignment_calibration_config_path', '~/.config/ivts/slot_teach_calibration_v7.json')
        self.ALIGNMENT_CALIBRATION_CONFIG_PATH = str(self.get_parameter('alignment_calibration_config_path').value)
        self.declare_parameter('post_titrate_s', POST_TITRATE_S)
        self.declare_parameter('post_titrate_config_path', '~/.config/ivts/post_titrate_s.json')
        self.POST_TITRATE_CONFIG_PATH = str(self.get_parameter('post_titrate_config_path').value)
        self._post_titrate_s = self._load_post_titrate_s()
        self._post_wait_start_t = None
        self._post_wait_total_s = 0.0
        self._post_wait_tick_timer = None
        self._active_alignment_record = None
        self._alignment_load_error = ''
        self._slot_taught_x0_mm = {}
        try:
            self._active_alignment_record = load_record(self.ALIGNMENT_CALIBRATION_CONFIG_PATH)
        except Exception as exc:
            self._alignment_load_error = str(exc)
        if self._active_alignment_record:
            self.get_logger().info(
                '已加载既有四孔示教标定记录: '
                f'record_id={str(self._active_alignment_record.get("record_id", ""))[:8]} '
                f'created_at={self._active_alignment_record.get("created_at_utc", "unknown")}。'
                '操作者可沿用该记录直接运行，或于标定工作区重新执行四孔示教。'
            )
        self._cal_session = None
        self._cal_load_ack = None
        self._cal_motion_purpose = None
        self._cal_exit_requested = False
        self._cal_exit_reason = None
        self._cal_candidate_record = None
        self._cal_teach_pending_id = None
        self._cal_teach_stop_requested = False
        self._cal_teach_hold = None
        self._cal_teach_speed_mm_s = TEACH_SPEED_MIN_MM_S
        self._cal_teach_limit_event = None
        self._last_calibration_outcome = None
        self.NEEDLE_TEACH_MAX_OFFSET_MM = float(self.get_parameter('needle_teach_max_offset_mm').value)
        self._bottle_verify_timer = None
        self._startup_time = self.get_clock().now()
        self._STARTUP_GRACE_S = 10.0
        self._destroying = False

        for name, default in {
            'stage_slot_count': STAGE_SLOT_COUNT,
            'stage_slot_pitch_mm': STAGE_SLOT_PITCH_MM,
            'stage_left_work_x0_mm': STAGE_LEFT_WORK_X0_MM,
            'stage_right_work_x0_mm': STAGE_RIGHT_WORK_X0_MM,
            'stage_soft_min_x0_mm': STAGE_SOFT_MIN_X0_MM,
            'stage_soft_max_x0_mm': STAGE_SOFT_MAX_X0_MM,
            'stage_mechanical_min_x0_mm': 0.0,
            'stage_mechanical_max_x0_mm': 240.0,
            'stage_endpoint_tolerance_mm': STAGE_ENDPOINT_TOLERANCE_MM,
        }.items():
            self.declare_parameter(name, default)
        self.stage_geometry = StageGeometry(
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
        self.stage_geometry.validate()

        self._publish_stage_lock(True)
        self._publish_system_switch(False)
        self._vision_watchdog_timer = self.create_timer(0.5, self._vision_watchdog_cb)
        self._admission_status_timer = self.create_timer(0.5, self._admission_status_tick)
        self._teach_hold_timer = self.create_timer(0.05, self._calibration_teach_hold_tick)
        self._set_state('REFERENCE_REQUIRED')
        self.get_logger().info('Coordinator ready; stage physical-end reference is required')
        self._publish_prompt('请将托盘接触左端 X=0 或右端 X=240 后确认物理端，以锁定坐标基准。')

    # ════════════════════════════════
    #  通用工具
    # ════════════════════════════════
    def _safe_publish(self, publisher, msg):
        if self._destroying or not rclpy.ok():
            return False
        try:
            publisher.publish(msg)
            return True
        except Exception:
            return False

    def _publish_stage_lock(self, locked):
        sm = Bool(); sm.data = bool(locked)
        self._safe_publish(self.stage_lock_pub, sm)

    def _publish_system_switch(self, active):
        m = Bool(); m.data = bool(active)
        self._safe_publish(self.system_switch_pub, m)

    def _publish_state(self):
        m = String(); m.data = self.state
        self._safe_publish(self.state_pub, m)
        self.get_logger().info(f'[协调器] state = {self.state}')
        self._publish_structured_status()

    def _age_s(self, stamp):
        if stamp is None:
            return None
        return max(0.0, (self.get_clock().now() - stamp).nanoseconds / 1e9)

    def _camera_pipeline_blockers(self):
        status = self._last_camera_status or {}
        age = self._age_s(self._last_camera_heartbeat_t)
        if age is None:
            return [{'code': 'CAMERA_HEARTBEAT_MISSING', 'message': '尚未收到摄像头心跳'}]
        if age > 3.0:
            return [{
                'code': 'CAMERA_HEARTBEAT_STALE',
                'message': f'摄像头心跳超时 {age:.1f}s',
                'actual': round(age, 2), 'required': 3.0,
            }]
        blockers = []
        if not status.get('ready'):
            blockers.append({
                'code': 'CAMERA_NOT_READY',
                'message': f'摄像头未就绪：{status.get("state", "UNKNOWN")} {status.get("last_error", "")}'.strip(),
            })
        if status.get('pipeline_id') != self.CAMERA_PIPELINE_ID:
            blockers.append({'code': 'CAMERA_PIPELINE_MISMATCH', 'message': '摄像头图像管线版本不匹配'})
        if str(status.get('actual_fourcc', '')).upper() not in ('MJPG', 'MJPEG'):
            blockers.append({'code': 'CAMERA_FORMAT_INVALID', 'message': '摄像头没有使用 MJPEG 格式'})
        try:
            capture_size = (int(status.get('actual_width', 0)), int(status.get('actual_height', 0)))
        except (TypeError, ValueError):
            capture_size = (0, 0)
        if capture_size != (1280, 720):
            blockers.append({
                'code': 'CAMERA_CAPTURE_SIZE_INVALID',
                'message': f'摄像头实际分辨率为 {capture_size[0]}×{capture_size[1]}，要求 1280×720',
            })
        try:
            analysis_size = (int(status.get('analysis_width', 0)), int(status.get('analysis_height', 0)))
        except (TypeError, ValueError):
            analysis_size = (0, 0)
        if analysis_size != (1280, 720):
            blockers.append({
                'code': 'CAMERA_ANALYSIS_SIZE_INVALID',
                'message': f'视觉分析分辨率为 {analysis_size[0]}×{analysis_size[1]}，要求 1280×720',
            })
        window_ready = bool(status.get('fps_window_ready', not status.get('warming_up', False)))
        measured_fps = float(status.get('measured_fps', 0.0) or 0.0)
        if not window_ready:
            blockers.append({'code': 'CAMERA_FPS_WARMING_UP', 'message': '摄像头正在建立帧率测量窗口，请稍候'})
        elif measured_fps < self.CAMERA_MIN_FPS:
            blockers.append({
                'code': 'CAMERA_FPS_LOW',
                'message': f'摄像头捕获/解码实测 {measured_fps:.1f} FPS，视觉操作要求至少 {self.CAMERA_MIN_FPS:.0f} FPS',
                'actual': round(measured_fps, 2), 'required': self.CAMERA_MIN_FPS,
            })
        return blockers

    def _camera_pipeline_issue(self):
        blockers = self._camera_pipeline_blockers()
        return blockers[0]['message'] if blockers else ''

    def _alignment_calibration_issue(self):
        """校验四孔示教标定记录；返回阻塞原因（空串表示可用）。

        没有记录时不阻塞：滴定定位退回固定孔距名义坐标。
        存在记录时必须四孔齐全、在软范围内且偏移不超过示教上限。
        """
        if self._alignment_load_error:
            self._slot_taught_x0_mm = {}
            return f'标定文件读取失败：{self._alignment_load_error}'
        record = self._active_alignment_record
        if not record:
            self._slot_taught_x0_mm = {}
            self.ALIGNMENT_RECORD_ID = 'NOMINAL_FIXED_PITCH'
            return ''
        if record.get('coordinate_frame') != OPERATOR_COORDINATE_FRAME:
            self._slot_taught_x0_mm = {}
            return '左右与瓶号已统一为面向设备视角，请重新执行四孔示教标定'
        try:
            taught = {
                int(key): float(value)
                for key, value in dict(record['slot_taught_x0_mm']).items()
            }
        except (KeyError, TypeError, ValueError):
            self._slot_taught_x0_mm = {}
            return '标定记录孔位数据无效，请重新执行四孔示教标定'
        expected_slots = list(range(self.stage_geometry.slot_count))
        if sorted(taught) != expected_slots:
            self._slot_taught_x0_mm = {}
            return '标定记录未覆盖全部四个孔位，请重新执行四孔示教标定'
        for slot_idx in expected_slots:
            value = taught[slot_idx]
            nominal = self.stage_geometry.slot_target_x0(slot_idx)
            # 端部孔(24/216mm)贴在自动软范围边界上，允许按示教包络向外修正，
            # 但不得进入物理端保护区。
            if not math.isfinite(value) or not self.stage_geometry.inside_teach_envelope(
                value, nominal, self.NEEDLE_TEACH_MAX_OFFSET_MM
            ):
                self._slot_taught_x0_mm = {}
                return f'标定记录{self._slot_label(slot_idx)}坐标超出名义孔位±{self.NEEDLE_TEACH_MAX_OFFSET_MM:.0f}mm示教范围'
        self._slot_taught_x0_mm = taught
        self.ALIGNMENT_RECORD_ID = str(record.get('record_id', ''))
        return ''

    def _slot_titration_x0(self, slot_idx):
        """返回滴定定位目标：优先使用四孔示教坐标，否则退回固定孔距名义坐标。"""
        taught = self._slot_taught_x0_mm or {}
        try:
            return float(taught[int(slot_idx)])
        except (KeyError, TypeError, ValueError):
            return float(self.stage_geometry.slot_target_x0(int(slot_idx)))

    def _calibration_status_payload(self):
        session = self._cal_session or {}
        sequence = list(session.get('slot_sequence') or [])
        taught = dict(session.get('taught_x0_mm') or {})
        cursor = int(session.get('slot_cursor', 0) or 0)
        phase = session.get('phase')
        load_side = session.get('pending_load_side')
        return {
            'active': self._calibration_is_live(),
            'session_id': session.get('session_id'),
            'state': self.state if self.state.startswith('CAL_') else 'IDLE',
            'side': session.get('side'),
            'phase': phase,
            'slot_idx': session.get('slot_idx'),
            'slot_sequence': sequence,
            'slot_cursor': cursor,
            'slots_total': len(sequence) or None,
            'slots_done': len(taught),
            'taught_x0_mm': {str(key): float(value) for key, value in taught.items()},
            'target_x0_mm': session.get('nominal_x'),
            'origin_x0_mm': session.get('origin_x0_mm'),
            'return_target_x0_mm': session.get('origin_x0_mm'),
            'net_executed_steps': session.get('net_executed_steps', 0),
            'net_executed_mm': (
                float(self.stage_pos_mm) - float(session['origin_x0_mm'])
                if self.stage_pos_mm is not None and session.get('origin_x0_mm') is not None else None
            ),
            'reference_side': session.get('side'),
            'load_side': load_side,
            'load_slots': (
                list(self._transfer_slots_for_side(load_side)) if load_side in ('LEFT', 'RIGHT') else []
            ),
            'load_ack': self._cal_load_ack,
            'loads_done': list(session.get('loads_done') or []),
            'exit_pending': self._cal_exit_requested,
            'exit_reason': self._cal_exit_reason,
            'candidate_ready': self._cal_candidate_record is not None,
            'teach_stage_x0_mm': session.get('teach_x'),
            'teach_offset_mm': (
                float(session['teach_x']) - float(session['nominal_x'])
                if session.get('teach_x') is not None and session.get('nominal_x') is not None else None
            ),
            'teach_moving': self.state == 'CAL_NEEDLE_TEACH_MOVING',
            'coordinate_frame': OPERATOR_COORDINATE_FRAME,
            'teach_speed_mm_s': getattr(self, '_cal_teach_speed_mm_s', TEACH_SPEED_MIN_MM_S),
            'teach_speed_min_mm_s': TEACH_SPEED_MIN_MM_S,
            'teach_speed_max_mm_s': TEACH_SPEED_MAX_MM_S,
            'teach_hold_id': (getattr(self, '_cal_teach_hold', None) or {}).get('hold_id'),
            'teach_limit_event': getattr(self, '_cal_teach_limit_event', None),
            'last_outcome': self._last_calibration_outcome,
        }

    def _publish_calibration_status(self):
        message = String()
        message.data = json.dumps({'schema': 1, **self._calibration_status_payload()}, ensure_ascii=False, separators=(',', ':'))
        self._safe_publish(self.calibration_status_pub, message)

    def _pump_readiness_issue(self):
        if self._pump_status is None or self._pump_status_t is None:
            return '水泵驱动状态尚未建立'
        age = (self.get_clock().now() - self._pump_status_t).nanoseconds / 1e9
        if age > self.PUMP_STATUS_STALE_TIMEOUT_S:
            return f'水泵驱动状态已超时 {age:.1f}s'
        if not bool(self._pump_status.get('ready', False)):
            detail = self._pump_status.get('detail') or self._pump_status.get('fault_code') or '驱动不可用'
            return f'水泵驱动未就绪: {detail}'
        return ''

    def _cycle_start_blockers(self, *, require_teach_record=True):
        blockers = []
        stage = self._stage_status or {}
        if not self.system_active:
            blockers.append({'code': 'SYSTEM_OFF', 'message': '执行器尚未启用'})
        if not self._web_control_recent():
            blockers.append({'code': 'WEB_LEASE_STALE', 'message': '网页控制心跳未建立或已超时'})
        if self.state != 'IDLE':
            blockers.append({'code': 'STATE_NOT_READY', 'message': f'协调器状态 {self.state} 不允许启动'})
        alignment_issue = self._alignment_calibration_issue()
        camera_issue = self._camera_pipeline_issue()
        vision_issue = '' if self._vision_recent() else '视觉处理节点心跳未建立或已超时'
        if camera_issue:
            blockers.append({'code': 'CAMERA_PIPELINE_INVALID', 'message': camera_issue})
        if vision_issue:
            blockers.append({'code': 'VISION_PROCESSOR_STALE', 'message': vision_issue})
        if alignment_issue:
            blockers.append({'code': 'ALIGNMENT_INVALID', 'message': alignment_issue})
        elif require_teach_record and not self._slot_taught_x0_mm:
            blockers.append({
                'code': 'ALIGNMENT_INVALID',
                'message': '必须先完成四孔示教标定',
            })
        if self.state == 'IDLE':
            if not self._stage_position_known or not stage.get('reference_valid'):
                blockers.append({'code': 'REFERENCE_INVALID', 'message': '滑台物理端参考无效或软件位置未知'})
            if int(stage.get('reference_epoch', 0) or 0) != int(self._stage_reference_epoch):
                blockers.append({'code': 'REFERENCE_EPOCH', 'message': '滑台参考代次与协调器不一致'})
            if not stage.get('direction_calibrated'):
                blockers.append({'code': 'DIRECTION_UNCALIBRATED', 'message': '滑台电机方向尚未标定'})
            if stage.get('busy'):
                blockers.append({'code': 'STAGE_BUSY', 'message': '滑台仍在运动'})
            confirmed_side = stage.get('reference_side')
            if confirmed_side in ('LEFT', 'RIGHT') and confirmed_side != self.start_side:
                blockers.append({
                    'code': 'REFERENCE_SIDE_MISMATCH',
                    'message': f'已确认{confirmed_side}端，但当前选择{self.start_side}端',
                })
        if self._cal_session:
            blockers.append({'code': 'CALIBRATION_ACTIVE', 'message': '示教标定进行中，禁止启动完整流程'})
        pump_issue = self._pump_readiness_issue()
        if pump_issue:
            blockers.append({'code': 'PUMP_UNAVAILABLE', 'message': pump_issue})
        if self.pump_state and not getattr(self, '_cycle_paused', False):
            blockers.append({'code': 'PUMP_RUNNING', 'message': '水泵反馈仍为运行'})
        if getattr(self, '_cycle_paused', False):
            blockers = [b for b in blockers if b.get('code') != 'REFERENCE_SIDE_MISMATCH']
        return blockers

    def _stage_status_blockers(self, *, require_reference=True):
        stage = self._stage_status or {}
        age = self._age_s(self._stage_status_t)
        if age is None:
            return [{'code': 'STAGE_STATUS_UNAVAILABLE', 'message': '尚未收到滑台状态'}]
        if age > STAGE_STATUS_STALE_TIMEOUT_S:
            return [{
                'code': 'STAGE_STATUS_STALE',
                'message': f'滑台状态已超时 {age:.1f}s',
                'actual': round(age, 2), 'required': STAGE_STATUS_STALE_TIMEOUT_S,
            }]
        blockers = []
        if require_reference:
            if not self._stage_position_known or not stage.get('reference_valid'):
                blockers.append({'code': 'REFERENCE_INVALID', 'message': '请先确认左端或右端物理参考'})
            side = str(stage.get('reference_side') or '').upper()
            if side not in ('LEFT', 'RIGHT'):
                blockers.append({'code': 'REFERENCE_SIDE_INVALID', 'message': '滑台参考侧无效，必须明确为 LEFT 或 RIGHT'})
            if int(stage.get('reference_epoch', 0) or 0) != int(self._stage_reference_epoch):
                blockers.append({'code': 'REFERENCE_EPOCH', 'message': '滑台参考代次与协调器不一致'})
            try:
                driver_x = float(stage.get('estimated_x0_mm'))
            except (TypeError, ValueError):
                driver_x = float('nan')
            try:
                coordinator_x = float(self.stage_pos_mm)
            except (TypeError, ValueError):
                coordinator_x = float('nan')
            if not math.isfinite(driver_x) or not math.isfinite(coordinator_x):
                blockers.append({'code': 'STAGE_POSITION_MISSING', 'message': '滑台起始坐标不可用'})
            elif abs(driver_x - coordinator_x) > 0.05:
                blockers.append({
                    'code': 'STAGE_POSITION_DIVERGED',
                    'message': f'协调器坐标 {coordinator_x:.2f}mm 与滑台坐标 {driver_x:.2f}mm 不一致',
                })
            elif side in ('LEFT', 'RIGHT'):
                mechanical_x = self.stage_geometry.mechanical_endpoint_x0(side)
                at_endpoint = abs(driver_x - mechanical_x) <= self.stage_geometry.endpoint_tolerance_mm
                # 示教坐标可越过软范围至多一个示教偏移量（端部孔向外修正），
                # 停在这类坐标上不构成越界。
                if not at_endpoint and not self.stage_geometry.inside_soft_limits(
                    driver_x, tolerance=self.NEEDLE_TEACH_MAX_OFFSET_MM
                ):
                    blockers.append({
                        'code': 'STAGE_OUTSIDE_SAFE_ENVELOPE',
                        'message': '当前坐标既不是已确认物理端，也不在 24..216 mm 自动安全范围',
                    })
        if not stage.get('direction_calibrated'):
            blockers.append({'code': 'DIRECTION_UNCALIBRATED', 'message': '滑台电机方向尚未标定'})
        if stage.get('busy'):
            blockers.append({'code': 'STAGE_BUSY', 'message': '滑台仍在运动'})
        return blockers

    def _alignment_calibration_start_blockers(self):
        blockers = []
        if not self.system_active:
            blockers.append({'code': 'SYSTEM_OFF', 'message': '执行器尚未启用'})
        if not self._web_control_recent():
            blockers.append({'code': 'WEB_LEASE_STALE', 'message': '网页控制心跳未建立或已超时'})
        if self.state != 'IDLE':
            blockers.append({'code': 'STATE_NOT_READY', 'message': f'协调器状态 {self.state} 不允许开始标定'})
        blockers.extend(self._stage_status_blockers(require_reference=True))
        if self._pending_stage_motion is not None or self._deferred_stage_message is not None:
            blockers.append({'code': 'STAGE_COMMAND_PENDING', 'message': '滑台仍有待完成或待发布的自动动作'})
        if self.pump_state:
            blockers.append({'code': 'PUMP_RUNNING', 'message': '水泵仍在运行，标定前必须停止'})
        if self._calibration_is_live():
            blockers.append({'code': 'CALIBRATION_ACTIVE', 'message': '示教标定会话已经在进行'})
        return blockers

    def _pump_maintenance_blockers(self, mode):
        blockers = []
        mode = str(mode).upper()
        if not self.ALLOW_PUMP_MAINTENANCE:
            blockers.append({'code': 'PUMP_MAINTENANCE_DISABLED', 'message': '当前装机未启用管路维护泵送'})
        if mode not in ('FORWARD', 'TITRATE_TEST'):
            blockers.append({'code': 'PUMP_MAINTENANCE_MODE_INVALID', 'message': '管路维护模式无效'})
        if not self.system_active:
            blockers.append({'code': 'SYSTEM_OFF', 'message': '执行器尚未启用'})
        if not self._web_control_recent():
            blockers.append({'code': 'WEB_LEASE_STALE', 'message': '网页控制心跳未建立或已超时'})
        # 维护泵送与滑台参考无关：未确认左右端(REFERENCE_REQUIRED)或全停锁定
        # (STOPPED_LOCKED)时同样允许，结束后回到进入前的状态。
        if self.state not in ('IDLE', 'REFERENCE_REQUIRED', 'STOPPED_LOCKED'):
            blockers.append({'code': 'STATE_NOT_READY', 'message': f'协调器状态 {self.state} 不允许管路维护'})
        pump_issue = self._pump_readiness_issue()
        if pump_issue:
            blockers.append({'code': 'PUMP_UNAVAILABLE', 'message': pump_issue})
        if self.pump_state:
            blockers.append({'code': 'PUMP_RUNNING', 'message': '水泵反馈仍为运行'})
        if self._cal_session:
            blockers.append({'code': 'CALIBRATION_CONFLICT', 'message': '示教标定会话尚未结束'})
        stage_blockers = self._stage_status_blockers(require_reference=False)
        blockers.extend(stage_blockers)
        stage = self._stage_status or {}
        if stage and not stage.get('locked', True):
            blockers.append({'code': 'STAGE_NOT_LOCKED', 'message': '滑台尚未锁定'})
        if self._pending_stage_motion is not None or self._pending_manual_stage_start is not None:
            blockers.append({'code': 'STAGE_COMMAND_PENDING', 'message': '滑台仍有待完成动作'})
        if self._pump_maintenance:
            blockers.append({'code': 'PUMP_MAINTENANCE_ACTIVE', 'message': '已有管路维护泵送会话'})
        return blockers

    def _pump_flow_measurement_blockers(self):
        blockers = self._pump_maintenance_blockers('TITRATE_TEST')
        capability = (self._pump_status or {}).get('flow_measurement', {})
        if (capability.get('schema') != 1
                or capability.get('max_duration_s') != PUMP_FLOW_MEASUREMENT_MAX_S):
            blockers.append({'code': 'PUMP_MEASUREMENT_UNSUPPORTED',
                             'message': '泵驱动尚不支持独立的600秒连续测量时限'})
        if self.state not in ('IDLE', 'REFERENCE_REQUIRED'):
            blockers.append({'code': 'MEASUREMENT_STATE_NOT_READY',
                             'message': '连续测量不得从全停锁定或运行状态启动'})
        if getattr(self, '_cycle_paused', False):
            blockers.append({'code': 'CYCLE_PAUSED', 'message': '存在尚未结束的暂停流程'})
        return blockers

    def _start_pump_maintenance(self, mode, data, *, measurement=False):
        mode = str(mode).upper()
        blockers = (self._pump_flow_measurement_blockers() if measurement
                    else self._pump_maintenance_blockers(mode))
        if blockers:
            self._publish_prompt(f'拒绝管路维护: {blockers[0]["message"]}')
            self._send_pump(False)
            return
        confirmation_id = str(data.get('confirmation_id', '')).strip()
        if not confirmation_id:
            self._publish_prompt('拒绝管路维护: 缺少本次安全确认标识')
            return
        duration = {
            'FORWARD': self.PUMP_FORWARD_MAX_S,
            'TITRATE_TEST': self.PUMP_TITRATE_TEST_MAX_S,
        }[mode]
        expected_duty = None
        if measurement:
            duration = data.get('duration_s')
            expected_duty = data.get('expected_duty_percent')
            if (mode != 'TITRATE_TEST' or isinstance(duration, bool)
                    or not isinstance(duration, (int, float))
                    or not math.isfinite(duration)
                    or not 0 < duration <= PUMP_FLOW_MEASUREMENT_MAX_S):
                self._publish_prompt('拒绝连续出液测量: 时长须大于0且不超过600秒')
                return
            if (isinstance(expected_duty, bool)
                    or not isinstance(expected_duty, (int, float))
                    or not math.isfinite(expected_duty) or not 1 <= expected_duty <= 100
                    or (self._pump_status or {}).get('titration_duty_percent') != expected_duty):
                self._publish_prompt('拒绝连续出液测量: 当前滴定速度与指定值不一致')
                return
        now = self.get_clock().now()
        self._pump_maintenance = {
            'session_id': uuid.uuid4().hex,
            'web_session': self._web_control_session,
            'confirmation_id': confirmation_id,
            'mode': mode,
            'started_t': now,
            'last_keepalive_t': now,
            'max_s': duration,
            'purpose': 'FLOW_MEASUREMENT' if measurement else 'MAINTENANCE',
            'expected_duty_percent': expected_duty,
            # 维护可从 IDLE/REFERENCE_REQUIRED/STOPPED_LOCKED 进入；
            # 结束后必须回到进入前的状态，不得凭空“升级”为 IDLE。
            'return_state': self.state,
        }
        self._set_state(f'PUMP_{mode}')
        self._publish_stage_lock(True)
        self._start_pump_heartbeat()
        self._cancel_timer('_pump_maintenance_timer')
        self._pump_maintenance_timer = self.create_timer(0.2, self._pump_maintenance_watchdog_cb)
        self._send_pump(True)
        if measurement:
            self._publish_prompt(f'连续出液测量运行中；最长 {duration:.0f} 秒，可随时停止。')
        elif mode == 'TITRATE_TEST':
            self._publish_prompt(f'滴定流量出水运行中；松开即停，最长 {duration:.0f} 秒。')
        else:
            self._publish_prompt(f'泵正转送液运行中；松开即停，最长 {duration:.0f} 秒。')

    def _pump_maintenance_keepalive(self, data):
        session = self._pump_maintenance
        if not session or self.state not in ('PUMP_FORWARD', 'PUMP_TITRATE_TEST'):
            return
        if (
            str(data.get('maintenance_session_id', '')) != session['session_id']
            or str(data.get('confirmation_id', '')) != session['confirmation_id']
            or str(data.get('session', '')) != session['web_session']
            or not self._current_web_session(data)
        ):
            return
        session['last_keepalive_t'] = self.get_clock().now()

    def _pump_maintenance_watchdog_cb(self):
        session = self._pump_maintenance
        if not session or self.state not in ('PUMP_FORWARD', 'PUMP_TITRATE_TEST'):
            self._cancel_timer('_pump_maintenance_timer')
            return
        now = self.get_clock().now()
        lease_age = (now - session['last_keepalive_t']).nanoseconds / 1e9
        run_age = (now - session['started_t']).nanoseconds / 1e9
        pump_issue = self._pump_readiness_issue()
        if not self._web_control_recent():
            self._stop_pump_maintenance('网页控制租约失效')
        elif lease_age > self.PUMP_MAINTENANCE_LEASE_TIMEOUT_S:
            self._stop_pump_maintenance(f'维护按住续租超时 {lease_age:.1f}s')
        elif run_age >= session['max_s']:
            self._stop_pump_maintenance(f'达到维护最长运行时间 {session["max_s"]:.0f}s')
        elif pump_issue:
            self._stop_pump_maintenance(f'水泵状态异常: {pump_issue}')
        elif session.get('purpose') == 'FLOW_MEASUREMENT':
            stage = self._stage_status or {}
            if (self._stage_status_blockers(require_reference=False)
                    or stage.get('locked') is not True or stage.get('manual_running', False)):
                self._stop_pump_maintenance('连续测量的滑台静止互锁失效')
            elif (self._pump_status or {}).get('titration_duty_percent') != session['expected_duty_percent']:
                self._stop_pump_maintenance('连续测量期间滴定速度发生变化')

    def _stop_pump_maintenance(self, reason):
        if self.state not in ('PUMP_FORWARD', 'PUMP_TITRATE_TEST', 'PUMP_MAINTENANCE_STOPPING') and not self._pump_maintenance:
            self._send_pump(False)
            return
        self._cancel_timer('_pump_maintenance_timer')
        self._stop_pump_heartbeat()
        self._send_pump(False)
        self._set_state('PUMP_MAINTENANCE_STOPPING')
        self._publish_stage_lock(True)
        self._publish_prompt(f'正在停止管路维护泵送：{reason}')
        self._cancel_timer('_pump_maintenance_stop_timer')
        if not self.pump_state:
            self._finish_pump_maintenance_stop()
            return
        self._pump_maintenance_stop_timer = self.create_timer(
            PUMP_STOP_FEEDBACK_TIMEOUT_S, self._pump_maintenance_stop_timeout
        )

    def _finish_pump_maintenance_stop(self):
        self._cancel_timer('_pump_maintenance_stop_timer')
        session = self._pump_maintenance or {}
        return_state = str(session.get('return_state') or 'IDLE')
        if return_state not in ('IDLE', 'REFERENCE_REQUIRED', 'STOPPED_LOCKED'):
            return_state = 'IDLE'
        self._pump_maintenance = None
        self._set_state(return_state)
        self._publish_stage_lock(True)
        self._publish_prompt('管路维护泵送已停止，水泵软件反馈为关闭。')

    def _pump_maintenance_stop_timeout(self):
        self._cancel_timer('_pump_maintenance_stop_timer')
        if self.state != 'PUMP_MAINTENANCE_STOPPING':
            return
        self._pump_maintenance = None
        self._enter_ERROR('已发送停泵命令，但未在限定时间内收到水泵关闭反馈')

    def _set_titration_duty(self, data):
        """网页在线设置滴定占空比：校验后转发给泵驱动持久化，下次开泵生效。

        这是配置变更而非执行器动作：不开泵、不改变当前运行占空比，
        协调器仍是唯一开泵权限源。"""
        try:
            duty = float(data.get('duty_percent'))
        except (TypeError, ValueError):
            duty = float('nan')
        if not math.isfinite(duty) or not (1.0 <= duty <= 100.0):
            self._publish_prompt('拒绝设置滴定流量速度: 占空比必须在 1% 到 100% 之间')
            return
        duty = float(round(duty))
        payload = {
            'schema': 1, 'action': 'SET_TITRATION_DUTY',
            'titration_duty_percent': duty, 'request_id': uuid.uuid4().hex,
        }
        msg = String()
        msg.data = json.dumps(payload, ensure_ascii=False, separators=(',', ':'))
        self._safe_publish(self.pump_config_pub, msg)
        self._publish_prompt(f'滴定流量速度已设为占空比 {duty:.0f}%，泵驱动将持久化保存；下次开泵生效。')

    def _set_maintenance_duty(self, data):
        """网页在线设置正转（维护）占空比：校验后转发泵驱动持久化。"""
        try:
            duty = float(data.get('duty_percent'))
        except (TypeError, ValueError):
            duty = float('nan')
        if not math.isfinite(duty) or not (1.0 <= duty <= 100.0):
            self._publish_prompt('拒绝设置正转速度: 占空比必须在 1% 到 100% 之间')
            return
        duty = float(round(duty))
        payload = {
            'schema': 1, 'action': 'SET_MAINTENANCE_DUTY',
            'maintenance_duty_percent': duty, 'request_id': uuid.uuid4().hex,
        }
        msg = String()
        msg.data = json.dumps(payload, ensure_ascii=False, separators=(',', ':'))
        self._safe_publish(self.pump_config_pub, msg)
        self._publish_prompt(f'正转速度已设为占空比 {duty:.0f}%，泵驱动将持久化保存；下次开泵生效。')

    def _clamp_post_titrate_s(self, value):
        try:
            seconds = float(value)
        except (TypeError, ValueError):
            seconds = float('nan')
        if not math.isfinite(seconds):
            return None
        return float(min(POST_TITRATE_S_MAX, max(POST_TITRATE_S_MIN, round(seconds))))

    def _post_titrate_config_path(self):
        raw = str(getattr(self, 'POST_TITRATE_CONFIG_PATH', '') or '').strip()
        if raw:
            return os.path.expanduser(raw)
        align = os.path.expanduser(str(getattr(self, 'ALIGNMENT_CALIBRATION_CONFIG_PATH', '') or ''))
        if align:
            return os.path.join(os.path.dirname(align), 'post_titrate_s.json')
        return os.path.expanduser('~/.config/ivts/post_titrate_s.json')

    def _load_post_titrate_s(self):
        path = self._post_titrate_config_path()
        try:
            with open(path, encoding='utf-8') as handle:
                data = json.load(handle)
            if isinstance(data, dict):
                loaded = self._clamp_post_titrate_s(data.get('post_titrate_s'))
                if loaded is not None:
                    return loaded
        except (OSError, ValueError, TypeError):
            pass
        try:
            param = self.get_parameter('post_titrate_s').value
        except Exception:
            param = POST_TITRATE_S
        return self._clamp_post_titrate_s(param) or POST_TITRATE_S

    def _save_post_titrate_s(self):
        path = self._post_titrate_config_path()
        try:
            parent = os.path.dirname(path)
            if parent:
                os.makedirs(parent, exist_ok=True)
            tmp = path + '.tmp'
            payload = {'schema': 1, 'post_titrate_s': float(self._post_titrate_s)}
            with open(tmp, 'w', encoding='utf-8') as handle:
                json.dump(payload, handle, ensure_ascii=False, indent=2)
                handle.write('\n')
            os.replace(tmp, path)
        except OSError as exc:
            self.get_logger().warn(f'静置时间未能保存: {exc}')

    def _post_titrate_seconds(self):
        return float(getattr(self, '_post_titrate_s', POST_TITRATE_S) or POST_TITRATE_S)

    def _post_wait_remaining_s(self):
        if self.state not in ('POST_WAIT', 'MANUAL_POST_WAIT'):
            return None
        start = getattr(self, '_post_wait_start_t', None)
        total = float(getattr(self, '_post_wait_total_s', 0.0) or 0.0)
        if start is None or total <= 0.0:
            return None
        elapsed = (self.get_clock().now() - start).nanoseconds / 1e9
        return max(0.0, total - elapsed)

    def _post_wait_status(self):
        remaining = self._post_wait_remaining_s()
        return {
            'total_s': self._post_titrate_seconds(),
            'remaining_s': remaining,
            'active': remaining is not None,
        }

    def _arm_post_wait_timer(self, remaining_s=None):
        duration = self._post_titrate_seconds()
        if remaining_s is None:
            self._post_wait_start_t = self.get_clock().now()
            self._post_wait_total_s = duration
            remaining_s = duration
        self._cancel_timer('_post_wait_timer')
        self._cancel_timer('_post_wait_tick_timer')
        done = self._post_wait_done if self.state == 'POST_WAIT' else self._manual_post_wait_done
        if remaining_s <= 0.05:
            done()
            return
        self._post_wait_timer = self.create_timer(remaining_s, done)
        self._post_wait_tick_timer = self.create_timer(0.5, self._post_wait_tick)

    def _post_wait_tick(self):
        if self.state not in ('POST_WAIT', 'MANUAL_POST_WAIT'):
            self._cancel_timer('_post_wait_tick_timer')
            return
        self._publish_structured_status()

    def _clear_post_wait(self):
        self._cancel_timer('_post_wait_timer')
        self._cancel_timer('_post_wait_tick_timer')
        self._post_wait_start_t = None
        self._post_wait_total_s = 0.0

    def _set_post_titrate_s(self, data):
        seconds = self._clamp_post_titrate_s((data or {}).get('seconds'))
        if seconds is None:
            self._publish_prompt(
                f'拒绝设置静置时间: 须在 {POST_TITRATE_S_MIN:.0f} 到 {POST_TITRATE_S_MAX:.0f} 秒之间'
            )
            return
        self._post_titrate_s = seconds
        self._save_post_titrate_s()
        if self.state in ('POST_WAIT', 'MANUAL_POST_WAIT') and self._post_wait_start_t is not None:
            elapsed = (self.get_clock().now() - self._post_wait_start_t).nanoseconds / 1e9
            self._post_wait_total_s = seconds
            self._arm_post_wait_timer(remaining_s=max(0.0, seconds - elapsed))
        self._publish_prompt(f'静置时间已设为 {seconds:.0f} 秒。')
        self._publish_structured_status()

    def _manual_visual_start_blockers(self):
        # 单瓶手动滴定由操作者亲手摆放瓶位，不要求已有四孔示教记录。
        blockers = self._cycle_start_blockers(require_teach_record=False)
        if self.state != 'IDLE':
            blockers = [b for b in blockers if b['code'] != 'STATE_NOT_READY']
            blockers.append({
                'code': 'STATE_NOT_READY',
                'message': f'协调器状态 {self.state} 不允许开始单瓶视觉滴定',
            })
        if self.state == 'IDLE':
            blockers.extend(
                blocker for blocker in self._stage_status_blockers(require_reference=True)
                if blocker['code'] not in {item['code'] for item in blockers}
            )
        return blockers

    def _delivery_position_blockers(self):
        """Admission for one recorded water-delivery positioning, without titration."""
        blockers = self._cycle_start_blockers()
        blockers.extend(self._stage_status_blockers(require_reference=True))
        stage = self._stage_status or {}
        if (stage.get('locked') is not True or stage.get('manual_running', False)
                or self._pending_stage_motion is not None
                or self._deferred_stage_message is not None
                or getattr(self, '_pending_manual_stage_start', None) is not None):
            blockers.append({'code': 'STAGE_NOT_SETTLED', 'message': '滑台须停止锁定且无待执行命令'})
        if (getattr(self, '_cycle_paused', False)
                or getattr(self, '_pump_maintenance', None)
                or (self._pump_status or {}).get('running') is not False):
            blockers.append({'code': 'OTHER_OPERATION', 'message': '须先结束原流程并确认泵停止'})
        return blockers

    def _position_delivery_check(self, data):
        """Move to a saved taught bottle, then lock; never start vision or pump."""
        blockers = self._delivery_position_blockers()
        if blockers:
            self._publish_prompt(f'拒绝接液定位: {blockers[0]["message"]}')
            return
        bottle = data.get('bottle_number')
        request_id = data.get('request_id')
        record_id = (self._active_alignment_record or {}).get('record_id')
        if (type(bottle) is not int or not 1 <= bottle <= self.stage_geometry.slot_count
                or not isinstance(request_id, str) or not 8 <= len(request_id) <= 80
                or data.get('calibration_record_id') != record_id
                or data.get('water_setup_confirmed') is not True):
            self._publish_prompt('拒绝接液定位: 瓶号、当前示教记录、请求编号或清水准备确认不匹配')
            return
        previous = getattr(self, '_delivery_position', None) or {}
        if previous.get('request_id') == request_id:
            self._publish_prompt('接液定位请求已处理，不重复移动。')
            return
        slot = bottle - 1
        target = self._slot_taught_x0_mm.get(slot)
        if target is None or not self.stage_geometry.inside_teach_envelope(
                target, self.stage_geometry.slot_target_x0(slot), self.NEEDLE_TEACH_MAX_OFFSET_MM):
            self._publish_prompt('拒绝接液定位: 当前瓶位不在已核验示教范围内')
            return
        if abs(float(self.stage_pos_mm) - target) <= STAGE_POSITION_EPSILON_MM:
            self._publish_prompt('目标瓶已在针下；重复接液检查须先离开再返回，未生成新定位记录。')
            return
        self._delivery_position = {
            'request_id': request_id, 'bottle_number': bottle,
            'calibration_record_id': record_id, 'target_x0_mm': target,
            'start_x0_mm': float(self.stage_pos_mm), 'result': 'MOVING',
            'reference_epoch': self._stage_reference_epoch,
        }
        self.target_stage_pos_mm = target
        self._set_state('DELIVERY_POSITION')
        self._publish_prompt(f'清水接液检查：定位到{self._slot_label(slot)}，到位后保持停泵。')
        self._start_stage_timeout()
        self._send_stage_move(target, 'MOVE_ABS')

    def _admission_signature(self):
        actions = (
            'START_CYCLE', 'START_MANUAL_VISUAL_TITRATION',
            'START_ALIGNMENT_CALIBRATION', 'START_PUMP_FORWARD',
            'START_PUMP_TITRATE_TEST',
            'START_PUMP_FLOW_MEASUREMENT',
        )
        blocker_codes = []
        for action in actions:
            if action == 'START_CYCLE':
                blockers = self._cycle_start_blockers()
            elif action == 'START_MANUAL_VISUAL_TITRATION':
                blockers = self._manual_visual_start_blockers()
            elif action == 'START_ALIGNMENT_CALIBRATION':
                blockers = self._alignment_calibration_start_blockers()
            elif action == 'START_PUMP_FLOW_MEASUREMENT':
                blockers = self._pump_flow_measurement_blockers()
            else:
                blockers = self._pump_maintenance_blockers({
                    'START_PUMP_FORWARD': 'FORWARD',
                    'START_PUMP_TITRATE_TEST': 'TITRATE_TEST',
                }[action])
            blocker_codes.append((action, tuple(item['code'] for item in blockers)))
        return (
            self.state, self.system_active, self._web_control_recent(),
            self._vision_recent(), bool(self.pump_state), tuple(blocker_codes),
            self._is_cycle_running(), bool(getattr(self, '_cycle_paused', False)),
        )

    def _admission_status_tick(self):
        if self._destroying:
            return
        signature = self._admission_signature()
        if signature != self._last_admission_signature:
            self._last_admission_signature = signature
            self._publish_structured_status()

    def _publish_structured_status(self):
        stage = self._stage_status or {}
        alignment_issue = self._alignment_calibration_issue()
        start_blockers = self._cycle_start_blockers()
        manual_start_blockers = self._manual_visual_start_blockers()
        calibration_start_blockers = self._alignment_calibration_start_blockers()
        forward_blockers = self._pump_maintenance_blockers('FORWARD')
        titrate_test_blockers = self._pump_maintenance_blockers('TITRATE_TEST')
        flow_measurement_blockers = self._pump_flow_measurement_blockers()
        camera_blockers = self._camera_pipeline_blockers()
        camera_issue = camera_blockers[0]['message'] if camera_blockers else ''
        allowed = []
        if self.system_active and self.state in ('REFERENCE_REQUIRED', 'STOPPED_LOCKED', 'ERROR'):
            allowed.extend(['CONFIRM_LEFT_REFERENCE', 'CONFIRM_RIGHT_REFERENCE'])
        if not calibration_start_blockers:
            allowed.append('START_ALIGNMENT_CALIBRATION')
        if self.system_active and self._cal_session:
            allowed.append('EXIT_ALIGNMENT_CALIBRATION')
        if self.system_active and self.state == 'CAL_NEEDLE_TEACH' and self._web_control_recent():
            allowed.extend([
                'CALIBRATION_TEACH_JOG',
                'CALIBRATION_TEACH_START',
                'CALIBRATION_TEACH_KEEPALIVE',
                'CALIBRATION_TEACH_STOP',
                'CALIBRATION_TEACH_CONFIRM',
            ])
        elif self.system_active and self.state == 'CAL_NEEDLE_TEACH_MOVING':
            allowed.extend(['CALIBRATION_TEACH_STOP', 'CALIBRATION_TEACH_KEEPALIVE'])
        if not start_blockers and self.state == 'IDLE':
            allowed.append('START_CYCLE')
        if not self._delivery_position_blockers():
            allowed.append('POSITION_DELIVERY_CHECK')
        if self._is_cycle_running() and self.state != 'PAUSING':
            allowed.append('PAUSE_CYCLE')
        if not manual_start_blockers and self.state == 'IDLE':
            allowed.append('START_MANUAL_VISUAL_TITRATION')
        if not forward_blockers:
            allowed.append('START_PUMP_FORWARD')
        if not titrate_test_blockers:
            allowed.append('START_PUMP_TITRATE_TEST')
        if not flow_measurement_blockers:
            allowed.append('START_PUMP_FLOW_MEASUREMENT')
        if self.state in ('PUMP_FORWARD', 'PUMP_TITRATE_TEST', 'PUMP_MAINTENANCE_STOPPING'):
            allowed.append('STOP_PUMP_MAINTENANCE')
        if (
            self._is_cycle_running()
            or (getattr(self, '_cycle_paused', False) and self.state == 'IDLE')
            or self.state in ('PUMP_FORWARD', 'PUMP_TITRATE_TEST')
        ):
            allowed.append('STOP_TITRATION')
        if (
            self.system_active and self.state == 'IDLE'
            and not getattr(self, '_cycle_paused', False) and not self._cal_session
            and self._stage_position_known and stage.get('reference_valid')
            and not stage.get('busy') and self._pending_stage_motion is None
            and not self.pump_state
        ):
            allowed.append('RESET_STAGE')
        allowed.append('ABORT')
        payload = {
            'schema': 1, 'state': self.state, 'system_active': self.system_active,
            'bottle_numbering': {'scheme': 'physical_left_to_right_1_to_4',
                                 'coordinate_frame': OPERATOR_COORDINATE_FRAME,
                                 'slot_to_number': [1, 2, 3, 4]},
            'web_control_authorized': self._web_control_authorized,
            'reference_exit_purpose': (
                self._reference_exit_intent.get('purpose')
                if isinstance(self._reference_exit_intent, dict) else None
            ),
            'selected_start_side': self.start_side, 'current_side': self.current_side,
            'cycle_running': self._is_cycle_running(),
            'cycle_paused': bool(getattr(self, '_cycle_paused', False)),
            'active_slot': self._active_slot() if self.current_side and self.current_pair_slots else None,
            'pair_slots': list(self.current_pair_slots),
            'pair_index': self.current_pair_index,
            'titration_round': int(getattr(self, '_titration_round', 0) or 0),
            'post_recheck': bool(getattr(self, '_post_recheck', False)),
            'post_wait': self._post_wait_status(),
            'loaded_slots': list(self.loaded_slots),
            'reacted_slots': list(self.reacted_slots),
            'pending_manual_ack': self._pending_manual_ack,
            'pump_feedback': self.pump_state,
            'pump': {
                **(self._pump_status or {}),
                'feedback_running': self.pump_state,
                'blocking_reason': self._pump_readiness_issue() or None,
            },
            'camera': {
                **(self._last_camera_status or {}),
                'heartbeat_age_s': self._age_s(self._last_camera_heartbeat_t),
                'admission_ready': not bool(camera_blockers),
                'blockers': camera_blockers,
                'blocking_reason': camera_issue or None,
            },
            'web_lease': {
                'active': self._web_control_recent(),
                'age_s': self._age_s(self._last_web_control_heartbeat_t),
                'timeout_s': self.WEB_CONTROL_TIMEOUT_S,
            },
            'pump_maintenance': {
                'active': bool(self._pump_maintenance),
                'mode': (self._pump_maintenance or {}).get('mode'),
                'session_id': (self._pump_maintenance or {}).get('session_id'),
                'max_s': (self._pump_maintenance or {}).get('max_s'),
                'purpose': (self._pump_maintenance or {}).get('purpose'),
                'measurement_request_id': ((self._pump_maintenance or {}).get('confirmation_id')
                                           if (self._pump_maintenance or {}).get('purpose') == 'FLOW_MEASUREMENT'
                                           else None),
                'state': self.state if self.state.startswith('PUMP_') else 'IDLE',
            },
            'flow_measurement': {'schema': 1, 'max_duration_s': PUMP_FLOW_MEASUREMENT_MAX_S},
            'delivery_check': {
                'schema': 1, 'active': self.state == 'DELIVERY_POSITION',
                'last_position': getattr(self, '_delivery_position', None),
            },
            'disconnect_ack': self._disconnect_ack,
            'allowed_actions': allowed,
            'action_blockers': {
                'START_CYCLE': start_blockers,
                'START_MANUAL_VISUAL_TITRATION': manual_start_blockers,
                'START_ALIGNMENT_CALIBRATION': calibration_start_blockers,
                'START_PUMP_FORWARD': forward_blockers,
                'START_PUMP_TITRATE_TEST': titrate_test_blockers,
                'START_PUMP_FLOW_MEASUREMENT': flow_measurement_blockers,
            },
            'last_error': self._last_error_reason,
            'alignment': {
                'calibrated': not bool(alignment_issue),
                'blocking_reason': alignment_issue,
                'source': 'file' if self._active_alignment_record else 'nominal_pitch',
                'record_id': self.ALIGNMENT_RECORD_ID or None,
                'schema': self._active_alignment_record.get('schema') if self._active_alignment_record else None,
                'created_at_utc': self._active_alignment_record.get('created_at_utc') if self._active_alignment_record else None,
                'slot_taught_x0_mm': {
                    str(key): float(value)
                    for key, value in (self._slot_taught_x0_mm or {}).items()
                },
                'teach_max_offset_mm': self.NEEDLE_TEACH_MAX_OFFSET_MM,
            },
            'calibration': self._calibration_status_payload(),
            'manual_visual': {
                **self._manual_visual,
                'active': self.state.startswith('MANUAL_'),
                'sample_confirmed': bool(self.bottle_in_roi),
                'endpoint_absent_confirmed': bool(self._inspect_complete_seen and not self.bottle_complete),
                'baseline_ready': bool(self._inspect_baseline_ready),
            },
            'stage': {
                'online': self._stage_status is not None,
                'status_age_s': self._age_s(self._stage_status_t),
                'position_known': self._stage_position_known,
                'coordinator_x0_mm': self.stage_pos_mm,
                'locked': bool(stage.get('locked', True)), 'busy': bool(stage.get('busy', False)),
                'mock': bool(stage.get('mock', True)),
                'direction_calibrated': bool(stage.get('direction_calibrated', False)),
                'reference_valid': bool(stage.get('reference_valid', False)),
                'reference_side': stage.get('reference_side'),
                'reference_epoch': int(stage.get('reference_epoch', 0) or 0),
                'estimated_x0_mm': stage.get('estimated_x0_mm'),
                'soft_min_x0_mm': stage.get('soft_min_x0_mm', STAGE_SOFT_MIN_X0_MM),
                'soft_max_x0_mm': stage.get('soft_max_x0_mm', STAGE_SOFT_MAX_X0_MM),
                'manual_running': bool(stage.get('manual_running', False)),
                'manual_direction': int(stage.get('manual_direction', 0) or 0),
                'manual_speed_mm_s': stage.get('manual_speed_mm_s'),
                'manual_actual_speed_mm_s': stage.get('manual_actual_speed_mm_s'),
                'manual_speed_min_mm_s': stage.get('manual_speed_min_mm_s'),
                'manual_speed_max_mm_s': stage.get('manual_speed_max_mm_s'),
                'manual_speed_step_mm_s': stage.get('manual_speed_step_mm_s'),
                'last_reason': stage.get('last_reason', 'status_unavailable'),
            },
        }
        m = String(); m.data = json.dumps(payload, ensure_ascii=False, separators=(',', ':'))
        self._safe_publish(self.coordinator_status_pub, m)
        self._publish_calibration_status()

    def _publish_prompt(self, text):
        m = String(); m.data = text
        self._safe_publish(self.prompt_pub, m)
        if text:
            self.get_logger().info(f'[提示] {text}')

    def _set_state(self, new_state):
        self.state = new_state
        self._publish_state()

    def _reset_inspection_state(self):
        """清除只对当前样品预检有效的视觉授权，防止跨流程复用旧结果。"""
        self.bottle_in_roi = False
        self.bottle_complete = False
        self._inspect_complete_seen = False
        self._inspect_false_count = 0
        self._inspect_baseline_ready = False
        self._inspect_enter_frame = -1
        self._inspect_enter_t = None
        self._inspect_last_observation_frame = -1

    def _send_stage_motion(self, mode, value, teach_speed=None, teach_limits=None):
        """发布关联式绝对定位或有限相对微调命令。"""
        if self._pending_stage_motion is not None:
            self._enter_ERROR('内部错误: 上一条滑台自动运动尚未终结')
            return False
        if self._run_id is None:
            self._run_id = uuid.uuid4().hex
        self._motion_command_seq += 1
        command_id = self._motion_command_seq
        pending = {'run_id': self._run_id, 'command_id': command_id, 'mode': str(mode)}
        payload = {'schema': 2, 'run_id': self._run_id, 'command_id': command_id, 'mode': str(mode)}
        if mode in ('MOVE_ABS', 'REFERENCE_EXIT'):
            target = float(value)
            pending['target_x0_mm'] = target
            payload['target_x0_mm'] = target
        elif mode == 'JOG_REL':
            delta = float(value)
            pending['delta_mm'] = delta
            payload['delta_mm'] = delta
        else:
            self._enter_ERROR(f'内部错误: 无效滑台模式 {mode}')
            return False
        if teach_speed is not None:
            payload.update(speed_mm_s=teach_speed, min_x0_mm=teach_limits[0], max_x0_mm=teach_limits[1])
        self._pending_stage_motion = pending
        m = String(); m.data = json.dumps(payload, separators=(',', ':'))
        self._deferred_stage_message = m
        self._publish_stage_lock(False)
        if self._stage_status is not None and not self._stage_status.get('locked', True) and not self._stage_status.get('busy', False):
            self._flush_deferred_stage_motion()
        else:
            self._publish_prompt('正在等待滑台解锁确认后执行运动。')
        return True

    def _flush_deferred_stage_motion(self):
        if self._deferred_stage_message is None:
            return
        message = self._deferred_stage_message
        self._deferred_stage_message = None
        if not self._safe_publish(self.stage_motion_pub, message):
            self._pending_stage_motion = None
            self._enter_ERROR('滑台自动运动命令发布失败')

    def _send_stage_move(self, target_x0_mm, mode='MOVE_ABS'):
        return self._send_stage_motion(mode, target_x0_mm)

    def _send_stage_soft_stop(self):
        """请求驱动对在途关联运动做原位软停（整步边界停止，参考保留）。"""
        pending = self._pending_stage_motion
        if not pending:
            return
        payload = {
            'schema': 2, 'mode': 'SOFT_STOP',
            'run_id': pending['run_id'], 'command_id': pending['command_id'],
        }
        m = String(); m.data = json.dumps(payload, separators=(',', ':'))
        self._safe_publish(self.stage_motion_pub, m)

    def _send_stage_cmd(self, direction):
        m = Int8(); m.data = int(max(-1, min(1, direction)))
        self._safe_publish(self.stage_cmd_pub, m)

    def _send_pump(self, on):
        self._last_pump_command = bool(on)
        if on:
            if not self._pump_expect_running:
                self._pump_start_feedback_grace_t = self.get_clock().now()
            self._pump_expect_running = True
            self._pump_stop_sent_t = None
        else:
            self._pump_expect_running = False
            self._pump_start_feedback_grace_t = None
            if self._pump_stop_sent_t is None:
                self._pump_stop_sent_t = self.get_clock().now()
        self._pump_command_seq += 1
        session = getattr(self, '_pump_maintenance', None)
        if session and session.get('purpose') == 'FLOW_MEASUREMENT':
            m = String()
            m.data = json.dumps({'schema': 1, 'action': ('RUN_FLOW_MEASUREMENT' if on
                                                        else 'STOP_FLOW_MEASUREMENT'),
                                 'session_id': session['session_id'],
                                 'duration_s': session['max_s'],
                                 'expected_duty_percent': session['expected_duty_percent'],
                                 'issued_at_ns': self.get_clock().now().nanoseconds})
            self._safe_publish(self.pump_measurement_pub, m)
            if on:
                return
        m = Bool(); m.data = bool(on)
        self._safe_publish(self.pump_pub, m)

    def _start_pump_heartbeat(self):
        self._cancel_timer('_pump_heartbeat_timer')
        self._pump_heartbeat_timer = self.create_timer(1.0, self._pump_heartbeat_cb)

    def _stop_pump_heartbeat(self):
        self._cancel_timer('_pump_heartbeat_timer')

    def _pump_heartbeat_cb(self):
        if self.state in ('TITRATING', 'MANUAL_TITRATING', 'PUMP_FORWARD', 'PUMP_TITRATE_TEST'):
            self._send_pump(True)
        else:
            self._stop_pump_heartbeat()

    def _origin_prompt_for_side(self, side):
        x0 = self.stage_geometry.mechanical_endpoint_x0(side)
        return (
            f'请将托盘接触{self._side_name(side)}共同端面；确认后记录 X={x0:.1f} mm 并锁定坐标基准。'
        )

    def reference_confirm_cb(self, msg):
        side = str(msg.data).strip().upper()
        if side not in ('LEFT', 'RIGHT'):
            self._publish_prompt(f'拒绝无效物理端确认: {msg.data}')
            return
        if not self.system_active:
            self._publish_prompt('拒绝物理端确认: 系统尚未启用')
            return
        if self.state not in ('REFERENCE_REQUIRED', 'STOPPED_LOCKED', 'ERROR'):
            self._publish_prompt(f'拒绝物理端确认: 当前流程状态为 {self.state}')
            return
        if self.pump_state:
            self._send_pump(False)
            self._publish_prompt('拒绝物理端确认: 水泵反馈仍在运行，已发送停泵命令')
            return
        if self._pending_stage_motion is not None or (self._stage_status and self._stage_status.get('busy')):
            self._publish_prompt('拒绝物理端确认: 滑台仍在运动')
            return
        request_id = uuid.uuid4().hex
        self._reference_exit_intent = None
        self._pending_reference_request = {'request_id': request_id, 'side': side, 'sent': False}
        self._set_state('CONFIRMING_REFERENCE')
        self._publish_stage_lock(False)
        self._publish_prompt(self._origin_prompt_for_side(side) + ' 正在等待滑台解锁确认。')

    def stage_reference_result_cb(self, msg):
        try:
            data = json.loads(str(msg.data))
        except ValueError:
            return
        if not isinstance(data, dict) or data.get('schema') != 1:
            return
        pending = self._pending_reference_request
        if (
            not pending
            or not self.system_active
            or self.state != 'CONFIRMING_REFERENCE'
            or data.get('request_id') != pending['request_id']
            or str(data.get('side', '')).upper() != pending['side']
        ):
            return
        self._pending_reference_request = None
        if data.get('status') != 'DONE' or not data.get('reference_valid'):
            self._reference_exit_intent = None
            self._set_state('REFERENCE_REQUIRED')
            self._publish_stage_lock(True)
            self._publish_prompt(f'物理端确认失败: {data.get("reason", "unknown")}')
            return
        side = pending['side']
        try:
            mechanical_x = float(data.get('estimated_x0_mm'))
        except (TypeError, ValueError, OverflowError):
            mechanical_x = float('nan')
        expected_mechanical_x = self.stage_geometry.mechanical_endpoint_x0(side)
        if (not _valid_stage_feedback(data) or not math.isfinite(mechanical_x)
                or abs(mechanical_x - expected_mechanical_x) > self.stage_geometry.endpoint_tolerance_mm):
            self._reference_exit_intent = None
            self._set_state('REFERENCE_REQUIRED')
            self._publish_stage_lock(True)
            self._publish_prompt('物理端确认结果与配置不一致，请检查滑台节点和launch参数版本。')
            return
        self.start_side = side
        self.current_side = side
        self.stage_pos_mm = mechanical_x
        self.target_stage_pos_mm = mechanical_x
        self._stage_reference_epoch = int(data.get('reference_epoch', 0))
        self._stage_position_known = True
        self._run_id = uuid.uuid4().hex
        self._motion_command_seq = 0
        self._pending_stage_motion = None
        self._deferred_stage_message = None
        self._next_side_after_move = None
        self.loaded_slots = [False] * STAGE_SLOT_COUNT
        self._reference_exit_intent = None
        leftover_bottles = self._discard_calibration_session('物理端重新确认，未完成的示教标定已关闭')
        self._set_state('IDLE')
        self._publish_stage_lock(True)
        prompt = (
            f'已确认{self._side_name(side)}物理端 X={mechanical_x:.1f} mm。'
            '坐标已锁定；标定与滴定按示教坐标定位。'
        )
        if leftover_bottles:
            prompt += ' 上次未完成的示教已关闭，托盘上可能仍装有瓶。'
        self._publish_prompt(prompt)

    def _cancel_timer(self, attr):
        t = getattr(self, attr, None)
        if t is not None:
            t.cancel()
            setattr(self, attr, None)

    def _start_stage_timeout(self):
        self._cancel_timer('_stage_timer')
        self._stage_timer = self.create_timer(STAGE_MOVE_TIMEOUT_S, self._stage_timeout)

    def _stop_stage_timeout(self):
        self._cancel_timer('_stage_timer')

    def _remember_completed_stage_motion(self, key):
        self._completed_stage_motion_keys.add(key)
        self._completed_stage_motion_order.append(key)
        if len(self._completed_stage_motion_order) > 256:
            expired = self._completed_stage_motion_order.pop(0)
            self._completed_stage_motion_keys.discard(expired)

    def _invalidate_stage_position(self, reason):
        if self._stage_position_known:
            self.get_logger().warn(f'滑台软件位置失效: {reason}')
        self._stage_position_known = False
        self.stage_pos_mm = None
        self._stage_reference_epoch = 0
        if self._stage_status is not None:
            self._stage_status['reference_valid'] = False
            self._stage_status['estimated_x0_mm'] = None
            self._stage_status['reference_side'] = None

    def _begin_stage_stop_drain(self, reason):
        """停止自动有限运动并等待其唯一关联终态，期间保持执行器锁定。"""
        self._stop_stage_timeout()
        self._cancel_timer('_stage_stop_timer')
        # 排空即终止：参考将失效，暂停/停止滴定的恢复快照一并作废。
        self._cycle_paused = False
        self._paused_resume = None
        self._stop_titration_requested = False
        if self._deferred_stage_message is not None:
            self._deferred_stage_message = None
            self._pending_stage_motion = None
            self._stop_drain_reason = None
            self._send_stage_cmd(0)
            self._stop_pump_heartbeat()
            self._send_pump(False)
            self._invalidate_stage_position(reason)
            self._set_state('STOPPED_LOCKED')
            self._publish_stage_lock(True)
            self._publish_prompt('未发布的滑台运动已取消；参考位置未知，请重新确认左/右物理端。')
            return
        self._stop_drain_reason = str(reason)
        self._send_stage_cmd(0)
        self._stop_pump_heartbeat()
        self._send_pump(False)
        self._publish_stage_lock(True)
        if self._pending_stage_motion is None:
            self._invalidate_stage_position(reason)
            self._set_state('STOPPED_LOCKED')
            self._publish_prompt('已停止但滑台参考位置未知。请检查机构，将托盘移到标记的左/右物理端后重新确认。')
            return
        self._set_state('STOPPING_STAGE')
        self._publish_prompt(f'正在停止滑台并等待当前运动终态: {reason}')
        self._stage_stop_timer = self.create_timer(STAGE_STOP_DRAIN_TIMEOUT_S, self._stage_stop_drain_timeout)

    def _stage_stop_drain_timeout(self):
        self._cancel_timer('_stage_stop_timer')
        if self.state != 'STOPPING_STAGE':
            return
        self._invalidate_stage_position('停止后未收到关联运动终态')
        self._pending_stage_motion = None
        self._deferred_stage_message = None
        self._set_state('STOPPED_LOCKED')
        self._publish_stage_lock(True)
        self._publish_prompt('停止等待超时，滑台参考位置未知且保持锁定；请检查后重新确认左/右物理端。')

    def _slots_for_side(self, side):
        """该端装瓶确认后向对侧扫描滴定的一对孔位（即刚装入的一对）。"""
        return list(SWEEP_PAIR_SLOTS['RIGHT' if str(side).strip().upper() == 'RIGHT' else 'LEFT'])

    def _first_pass_slots(self, side):
        """标定后四瓶就位时的首轮全瓶顺序（从起始端扫描到对侧）。"""
        return list(FIRST_PASS_SLOTS['RIGHT' if str(side).strip().upper() == 'RIGHT' else 'LEFT'])

    def _transfer_slots_for_side(self, side):
        """返回托盘停在该工作端时位于该端装卸区、可安全交接的两个孔位。"""
        return list(ENDPOINT_TRANSFER_SLOTS['RIGHT' if str(side).strip().upper() == 'RIGHT' else 'LEFT'])

    def _end_pos_for_side(self, side):
        """该侧工作端X0坐标(左24mm/右216mm)，位于自动软限位内，可被MOVE_ABS直接命中。"""
        return self.stage_geometry.work_endpoint_x0('RIGHT' if str(side).strip().upper() == 'RIGHT' else 'LEFT')

    def _x_is_mechanical_endpoint(self, x0_mm, side=None):
        try:
            x = float(x0_mm)
        except (TypeError, ValueError):
            return False
        sides = (side,) if str(side or '').upper() in ('LEFT', 'RIGHT') else ('LEFT', 'RIGHT')
        tol = self.stage_geometry.endpoint_tolerance_mm
        return any(
            abs(x - self.stage_geometry.mechanical_endpoint_x0(item)) <= tol
            for item in sides
        )

    def _other_side(self, side):
        return 'LEFT' if side == 'RIGHT' else 'RIGHT'

    def _side_name(self, side):
        return '右端' if side == 'RIGHT' else '左端'

    def _active_slot(self):
        if not self.current_pair_slots or self.current_pair_index < 0 or self.current_pair_index >= len(self.current_pair_slots):
            return None
        return self.current_pair_slots[self.current_pair_index]

    def _slot_label(self, slot):
        """现场瓶号按托盘物理左到右1..4排列，内部slot仍为0..3。

        名义针下X0依次为216、152、88、24 mm；改变标签不改变物理孔位。
        """
        return f'{int(slot) + 1}号瓶'

    def _slots_label(self, slots):
        """按现场瓶号升序列出装卸区，例如slots [0,1]为1号瓶、2号瓶。"""
        return '、'.join(self._slot_label(slot) for slot in sorted(slots))

    # ════════════════════════════════
    #  状态机入口
    # ════════════════════════════════
    def _is_cycle_running(self):
        """完整/单瓶滴定流程是否正在占用执行器（不含已暂停的 IDLE）。"""
        if self.state in (
            'LOAD_PAIR', 'UNLOAD_PAIR', 'POSITION_SAMPLE', 'INSPECT_SAMPLE',
            'TITRATING', 'POST_WAIT', 'MOVE_TO_END',
            'MANUAL_INSPECT', 'MANUAL_TITRATING', 'MANUAL_POST_WAIT', 'PAUSING',
        ):
            return True
        if self.state == 'REFERENCE_EXIT':
            intent = self._reference_exit_intent or {}
            return intent.get('purpose') in ('START_CYCLE', 'START_MANUAL_VISUAL_TITRATION')
        return False

    def _pause_snapshot(self):
        return {
            'state': self.state,
            'side': self.current_side,
            'pair_slots': list(self.current_pair_slots or []),
            'pair_index': int(self.current_pair_index or 0),
            'next_side': self._next_side_after_move,
            'purpose': (
                (self._reference_exit_intent or {}).get('purpose')
                if isinstance(self._reference_exit_intent, dict) else None
            ),
        }

    def _pause_cycle(self):
        """停止泵并冻结本次流程；物理端参考、示教记录和托盘瓶位全部保留。"""
        if self._cal_session:
            self._publish_prompt('标定进行中不可暂停完整流程。请退出标定，或使用软件全停。')
            return
        if self.state == 'PAUSING':
            # 已在原位停住滑台；重复请求不得重写恢复快照。
            self._publish_prompt('正在暂停：滑台正在原位停住，请稍候。')
            return
        if getattr(self, '_cycle_paused', False) and self.state == 'IDLE':
            self._publish_prompt('流程已暂停，参考保持有效。可自当前工作端恢复。')
            return
        if not self._is_cycle_running():
            self._publish_prompt('当前没有正在运行的滴定流程。')
            return
        self._paused_resume = self._pause_snapshot()
        self._stop_pump_heartbeat()
        self._send_pump(False)
        for attr in (
            '_post_wait_timer', '_post_wait_tick_timer', '_safety_timer',
            '_bottle_verify_timer', '_delayed_pump_timer',
        ):
            self._cancel_timer(attr)
        self._pending_manual_ack = None
        self._reset_inspection_state()
        self._manual_visual_mode = False
        if isinstance(getattr(self, '_manual_visual', None), dict):
            self._manual_visual.update({
                'active': False, 'phase': 'IDLE', 'blocking_reason': None,
            })
        if self._deferred_stage_message is not None:
            # 运动命令尚未发给驱动（如 POST_WAIT 静置后滑台仍在等解锁确认）：
            # 直接撤销待发命令。硬件从未运动，参考保持有效，立即完成暂停。
            # 若此处转入 PAUSING，命令在 PAUSING 下永不放行，将永远等不到
            # 运动终态（死锁）。
            self._deferred_stage_message = None
            self._pending_stage_motion = None
            self._reference_exit_intent = None
            self._stop_stage_timeout()
            self._cycle_paused = True
            self._set_state('IDLE')
            self._publish_stage_lock(True)
            self._publish_prompt(
                '流程已暂停。泵已停止，参考保持有效。可自当前工作端恢复；软件全停将撤销参考。'
            )
            return
        if self._pending_stage_motion is not None:
            # 关联运动已在驱动执行：请求原位软停（整步边界停止、按已执行
            # 步数结算位置、参考保留），滑台停在当前位置即完成暂停。
            # 此时不得锁定滑台——驱动收到锁定会硬中止并撤销参考；
            # cycle_paused 也保持 False（暂停尚未落地，置位会让前端同时
            # 显示“暂停+继续”两个按钮），待终态回报后在结果回调中置位。
            self._send_stage_soft_stop()
            self._set_state('PAUSING')
            self._publish_stage_lock(False)
            self._publish_prompt(
                '正在原位停住滑台并完成暂停；泵已停止，参考保持有效。'
            )
            return
        self._cycle_paused = True
        self._set_state('IDLE')
        self._publish_stage_lock(True)
        self._publish_prompt(
            '流程已暂停。泵已停止，参考保持有效。可自当前工作端恢复；软件全停将撤销参考。'
        )

    def _stop_titration(self):
        """停止滴定：停泵并结束本次流程；物理端参考、示教记录与托盘瓶位保留。

        与软件全停（ABORT）不同：不撤销参考、不锁定系统；停止后可直接开始新
        流程，或通过 RESET_STAGE 将滑台复位至左端/右端工作位。
        接液检查的定位阶段走安全停止排空路径，停止后须重新确认物理端参考。"""
        if self._cal_session:
            self._publish_prompt('示教标定进行中不适用停止滴定；请退出标定，或使用标定工作区的软件全停。')
            return
        if self.state == 'DELIVERY_POSITION':
            if getattr(self, '_delivery_position', None):
                self._delivery_position['result'] = 'STOP_REQUESTED'
            self._begin_stage_stop_drain('操作者停止接液定位')
            return
        if self.state in ('PUMP_FORWARD', 'PUMP_TITRATE_TEST'):
            self._stop_pump_maintenance('操作者停止滴定')
            return
        if self.state == 'PAUSING':
            # 暂停排空进行中：登记停止请求，滑台停住后直接终止。
            self._stop_titration_requested = True
            self._publish_prompt('停止滴定已登记：滑台停住后立即结束本次流程。')
            return
        paused = getattr(self, '_cycle_paused', False) and self.state == 'IDLE'
        if not self._is_cycle_running() and not paused:
            if self.pump_state:
                self._send_pump(False)
            self._publish_prompt('当前没有正在运行的滴定流程；泵保持关闭，参考保持有效。')
            return
        if paused:
            self._finalize_titration_stop()
            return
        self._stop_titration_requested = True
        self._pause_cycle()
        if self.state == 'IDLE':
            self._finalize_titration_stop()

    def _finalize_titration_stop(self):
        self._stop_titration_requested = False
        self._cycle_paused = False
        self._paused_resume = None
        self.current_pair_slots = []
        self.current_pair_index = 0
        self._next_side_after_move = None
        self._set_state('IDLE')
        self._publish_stage_lock(True)
        self._publish_prompt(
            '滴定已停止：泵已关闭，本次流程已结束；参考与示教记录保持有效。'
            '可直接开始新流程，或将滑台复位至左端/右端工作位。'
        )

    def _reset_stage(self, data):
        """将滑台复位至所选工作端（左24mm/右216mm，即示教轨迹的起始工作位）。

        仅空闲且参考有效时允许；复位是软范围内的普通绝对定位，参考保持有效。"""
        side = 'RIGHT' if str(data.get('side', '')).strip().upper() == 'RIGHT' else 'LEFT'
        stage = self._stage_status or {}
        if self.state != 'IDLE' or self._cal_session or getattr(self, '_cycle_paused', False):
            self._publish_prompt('拒绝复位滑台：仅在空闲状态下允许复位。')
            return
        if not (self.system_active and stage.get('reference_valid') and self._stage_position_known):
            self._publish_prompt('拒绝复位滑台：须先启用执行器并确认物理端参考。')
            return
        if stage.get('busy') or self._pending_stage_motion is not None:
            self._publish_prompt('拒绝复位滑台：滑台仍有未完成运动。')
            return
        if self.pump_state:
            self._send_pump(False)
            self._publish_prompt('拒绝复位滑台：水泵反馈仍在运行，已发送停泵命令。')
            return
        target = self._end_pos_for_side(side)
        if abs(float(self.stage_pos_mm) - target) <= STAGE_POSITION_EPSILON_MM:
            self._publish_prompt(
                f'滑台已位于{self._side_name(side)}工作位 X={target:.1f}mm；参考保持有效。'
            )
            return
        self._reset_move_side = side
        self._set_state('STAGE_RESET')
        self._publish_stage_lock(False)
        self._publish_prompt(
            f'滑台正在复位至{self._side_name(side)}工作位 X={target:.1f}mm，请勿触碰设备。'
        )
        self._start_stage_timeout()
        self._send_stage_move(target, 'MOVE_ABS')

    def _resume_paused_cycle(self):
        snap = getattr(self, '_paused_resume', None) or {}
        self._cycle_paused = False
        self._paused_resume = None
        side = snap.get('side') or self.current_side or self.start_side
        if side not in ('LEFT', 'RIGHT'):
            side = self.start_side
        self.current_side = side
        slots = snap.get('pair_slots') or []
        if slots:
            self.current_pair_slots = list(slots)
            self.current_pair_index = int(snap.get('pair_index') or 0)
        previous = snap.get('state') or ''
        self._publish_prompt(
            f'自{self._side_name(side)}当前进度恢复；参考保持有效。'
        )
        if previous in ('TITRATING', 'INSPECT_SAMPLE', 'POSITION_SAMPLE', 'POST_WAIT'):
            if self._active_slot() is None:
                self._start_cycle_from_side(side)
                return
            self._enter_POSITION_SAMPLE()
            return
        if previous in ('LOAD_PAIR', 'UNLOAD_PAIR'):
            self._begin_side_handoff(side)
            return
        if previous == 'MOVE_TO_END':
            nxt = snap.get('next_side') or self._other_side(side)
            self._enter_MOVE_TO_END(nxt)
            return
        if previous in ('MANUAL_INSPECT', 'MANUAL_TITRATING', 'MANUAL_POST_WAIT'):
            self._begin_manual_visual_inspection()
            return
        if previous in ('REFERENCE_EXIT', 'PAUSING') and snap.get('purpose') in (
            'START_CYCLE', 'START_MANUAL_VISUAL_TITRATION',
        ):
            self._start_cycle_from_side(side)
            return
        self._start_cycle_from_side(side)

    def cycle_start_cb(self, _msg):
        if getattr(self, '_cycle_paused', False) and self.state == 'IDLE':
            resume_blockers = [
                b for b in self._cycle_start_blockers()
                if b.get('code') not in ('REFERENCE_SIDE_MISMATCH', 'PUMP_RUNNING', 'STATE_NOT_READY')
            ]
            if resume_blockers:
                reason = resume_blockers[0]['message']
                self._publish_prompt(f'拒绝继续: {reason}。流程仍暂停，参考保持有效。')
                self.get_logger().error(f'拒绝继续已暂停循环: {reason}')
                self._publish_structured_status()
                return
            self._resume_paused_cycle()
            return
        blockers = self._cycle_start_blockers()
        if blockers:
            reason = blockers[0]['message']
            self._publish_prompt(f'拒绝启动: {reason}；当前未执行任何装瓶或滑台运动。')
            self.get_logger().error(f'拒绝启动自动循环: {reason}')
            self._publish_structured_status()
            return
        if self.state != 'IDLE':
            self.get_logger().warn(f'当前 state={self.state}, 忽略 cycle/start'); return
        stage = self._stage_status or {}
        if not self._stage_position_known or not stage.get('reference_valid'):
            self._publish_prompt('拒绝启动: 请先把滑台放到左/右物理端并明确确认。')
            return
        if not stage.get('direction_calibrated'):
            self._publish_prompt('拒绝启动: 滑台电机方向尚未标定。')
            return
        if stage.get('busy'):
            self._publish_prompt('拒绝启动: 滑台仍在运动。')
            return
        confirmed_side = stage.get('reference_side')
        if confirmed_side != self.start_side:
            self._publish_prompt(f'拒绝启动: 已确认{confirmed_side}工作端，但当前选择{self.start_side}。')
            return
        if self.pump_state:
            self._publish_prompt('拒绝启动: 水泵反馈仍为运行。')
            return
        side = self.start_side
        self._run_id = uuid.uuid4().hex
        self._motion_command_seq = 0
        self._pending_stage_motion = None
        self._cycle_paused = False
        self._paused_resume = None
        self.stage_pos_mm = float(stage['estimated_x0_mm'])
        self.target_stage_pos_mm = self.stage_pos_mm
        self.current_side = side
        self._reset_inspection_state()
        self.get_logger().info(f'开始连续批量流程: 已确认{self._side_name(side)}物理端')
        if not (
            self._x_is_mechanical_endpoint(self.stage_pos_mm, side)
            or self.stage_geometry.inside_soft_limits(
                self.stage_pos_mm, tolerance=self.NEEDLE_TEACH_MAX_OFFSET_MM
            )
        ):
            self._publish_prompt('拒绝启动: 当前坐标既不是已确认物理端，也不在 24..216 mm 自动软范围。')
            return
        self._start_cycle_from_side(side)

    def _start_cycle_from_side(self, side):
        """已在该侧工作端：四瓶就位且未反应则首轮全瓶扫描，否则进入本端交接。"""
        self.current_side = side
        if all(self.loaded_slots) and not any(self.reacted_slots):
            self.current_pair_slots = self._first_pass_slots(side)
            self.current_pair_index = 0
            order_copy = ' → '.join(self._slot_label(slot) for slot in self.current_pair_slots)
            self._publish_prompt(
                f'标定后四瓶已就位：从{self._side_name(side)}开始首轮全瓶扫描滴定，顺序 {order_copy}。'
            )
            self._enter_POSITION_SAMPLE()
            return
        self._begin_side_handoff(side)

    def cycle_abort_cb(self, _msg):
        self.get_logger().warn('收到中止指令 → 全停')
        self._abort_all('用户中止')

    def start_side_cb(self, msg):
        side = str(msg.data).strip().upper()
        if side not in ('RIGHT', 'LEFT'):
            self.get_logger().warn(f'忽略无效启动侧: {msg.data}')
            return
        if (
            self._is_cycle_running()
            or getattr(self, '_cycle_paused', False)
            or self.state not in ('IDLE', 'REFERENCE_REQUIRED', 'STOPPED_LOCKED')
            or self._cal_session
            or (self._stage_status or {}).get('busy')
            or (self._stage_status or {}).get('manual_running')
        ):
            self.get_logger().warn(
                f'当前 state={self.state}, 忽略启动侧切换；已确认的物理端参考保持有效'
            )
            self._publish_prompt(
                f'流程进行中，启动端保持为{self._side_name(self.start_side)}。跨端运动不要求重新确认参考。'
            )
            self._publish_structured_status()
            return
        self.start_side = side
        side_name = self._side_name(side)
        self.get_logger().info(f'已选择启动侧={side_name}')
        self._publish_prompt(
            f'待机：已选择从{side_name}启动。须先确认同侧物理端以锁定坐标基准。'
        )
        self._publish_structured_status()

    def manual_ack_cb(self, msg):
        ack = str(msg.data)
        if not self._pending_manual_ack:
            self.get_logger().warn(f'当前不需要人工确认, 忽略 manual_ack={ack}')
            return
        if ack != self._pending_manual_ack:
            self.get_logger().warn(f'等待 {self._pending_manual_ack}, 忽略 manual_ack={ack}')
            return
        side = self.current_side
        transfer_slots = self._transfer_slots_for_side(side)
        self.get_logger().info(f'收到人工确认: {ack}')
        self._pending_manual_ack = None
        if ack.startswith('load_'):
            for slot in transfer_slots:
                self.loaded_slots[slot] = True
                self.reacted_slots[slot] = False
            self._start_sweep(side)
        elif ack.startswith('unload_'):
            for slot in transfer_slots:
                self.loaded_slots[slot] = False
                self.reacted_slots[slot] = False
            self._publish_prompt(
                f'人工卸瓶确认完成，请继续装入本端装卸区 {self._slots_label(transfer_slots)} 两只新瓶。'
            )
            self._enter_LOAD_PAIR()

    def _start_sweep(self, side):
        """装瓶确认后：向对侧扫描滴定刚装入的一对。"""
        self.current_side = side
        self.current_pair_slots = self._slots_for_side(side)
        self.current_pair_index = 0
        other = self._other_side(side)
        self._publish_prompt(
            f'{self._side_name(side)}装瓶确认完成，开始向{self._side_name(other)}扫描滴定 '
            f'{self._slots_label(self.current_pair_slots)}。'
        )
        self._enter_POSITION_SAMPLE()

    def _start_alignment_calibration(self, data=None):
        blockers = self._alignment_calibration_start_blockers()
        if blockers:
            self._publish_prompt(f'拒绝示教标定：{blockers[0]["message"]}')
            return
        stage = self._stage_status or {}
        side = str(stage.get('reference_side') or '').upper()
        origin_x = float(stage['estimated_x0_mm'])
        if self.stage_geometry.inside_soft_limits(
            origin_x, tolerance=self.NEEDLE_TEACH_MAX_OFFSET_MM
        ) or self._x_is_mechanical_endpoint(origin_x, side):
            self._begin_alignment_calibration_at_origin(side, origin_x)
            return
        self._publish_prompt('拒绝示教标定：当前坐标既不是已确认物理端，也不在 24..216 mm 自动软范围。')

    def _begin_alignment_calibration_at_origin(self, side, origin_x, from_reference_exit=False):
        stage = self._stage_status or {}
        if not self._stage_position_known or (not from_reference_exit and (not stage.get('reference_valid') or stage.get('busy'))):
            self._publish_prompt('拒绝示教标定：工作端位置或滑台参考无效。')
            return
        step_tolerance_mm = 1.0 / 25.6 + 1e-6
        in_soft = self.stage_geometry.inside_soft_limits(
            origin_x, tolerance=self.NEEDLE_TEACH_MAX_OFFSET_MM + step_tolerance_mm
        )
        if not in_soft and not self._x_is_mechanical_endpoint(origin_x, side):
            self._publish_prompt('拒绝示教标定：标定起点必须位于已确认物理端或 24..216 mm 自动软范围。')
            return
        # 两端各装一次瓶、四孔全部示教（与运行时的扫描轨迹一致）：
        # 左端起: 装2/1号 → 示教2号(152)→1号(216) → 到最右端装4/3号 → 示教3号(88)→4号(24) → 回最左端。
        # 右端起: 装4/3号 → 示教3号(88)→4号(24) → 到最左端装2/1号 → 示教2号(152)→1号(216) → 回最右端。
        other = self._other_side(side)
        slot_sequence = self._slots_for_side(side) + self._slots_for_side(other)
        self._cal_session = {
            'session_id': uuid.uuid4().hex,
            'side': side,
            'slot_sequence': slot_sequence,
            'slot_cursor': 0,
            'taught_x0_mm': {},
            'slot_idx': slot_sequence[0],
            'nominal_x': self.stage_geometry.slot_target_x0(slot_sequence[0]),
            'origin_x0_mm': origin_x,
            'origin_reference_epoch': self._stage_reference_epoch,
            'origin_reference_side': side,
            'reference_epoch': self._stage_reference_epoch,
            'net_executed_steps': 0,
            'phase': 'LOAD_FIRST',
            'pending_load_side': side,
            'loads_done': [],
        }
        self._cal_load_ack = uuid.uuid4().hex
        self._cal_candidate_record = None
        self._cal_exit_requested = False
        self._cal_exit_reason = None
        self._cal_teach_pending_id = None
        self._cal_teach_stop_requested = False
        self._set_state('CAL_WAIT_LOAD')
        self._publish_stage_lock(True)
        self._prompt_calibration_load()

    def _prompt_calibration_load(self):
        session = self._cal_session
        if not session:
            return
        load_side = session.get('pending_load_side')
        labels = self._slots_label(self._transfer_slots_for_side(load_side))
        first_pair = '、'.join(
            self._slot_label(slot) for slot in sorted(self._slots_for_side(load_side), reverse=True)
        )
        step_no = '2/6' if session.get('phase') == 'LOAD_FIRST' else '4/6'
        self._publish_prompt(
            f'示教标定 {step_no}：托盘位于{self._side_name(load_side)}。'
            f'请装入 {labels}，双手离开后确认“本端两瓶已装好”。'
            f'随后将 {first_pair} 依次移至针下示教。'
        )

    def _calibration_ack_loaded(self, data):
        if self.state != 'CAL_WAIT_LOAD' or not self._cal_session:
            return
        if data.get('calibration_session_id') != self._cal_session['session_id'] or data.get('ack_token') != self._cal_load_ack:
            self._publish_prompt('拒绝标定装瓶确认：会话或确认令牌已失效。')
            return
        session = self._cal_session
        self._cal_load_ack = None
        load_side = session.get('pending_load_side')
        for slot in self._transfer_slots_for_side(load_side):
            self.loaded_slots[slot] = True
            self.reacted_slots[slot] = False
        session['loads_done'] = list(session.get('loads_done') or []) + [load_side]
        session['pending_load_side'] = None
        if session.get('phase') == 'LOAD_FIRST':
            self._run_id = f"cal-{session['session_id']}"
            self._motion_command_seq = 0
            session['phase'] = 'TEACH_FIRST'
        else:
            session['phase'] = 'TEACH_SECOND'
        self._advance_calibration_slot()

    def _advance_calibration_slot(self):
        """把当前待示教孔位移动到针下；已在位则直接进入人工示教。"""
        session = self._cal_session
        if not session:
            return
        sequence = session['slot_sequence']
        cursor = int(session['slot_cursor'])
        if cursor >= len(sequence):
            return
        slot_idx = int(sequence[cursor])
        nominal_x = self.stage_geometry.slot_target_x0(slot_idx)
        session['slot_idx'] = slot_idx
        session['nominal_x'] = nominal_x
        session.pop('teach_x', None)
        if self.stage_pos_mm is not None and abs(float(self.stage_pos_mm) - nominal_x) <= STAGE_POSITION_EPSILON_MM:
            self._enter_calibration_teach()
            return
        self._cal_motion_purpose = 'SLOT'
        self._set_state('CAL_MOVE_NOMINAL')
        self._publish_stage_lock(False)
        self._publish_prompt(
            f'滑台正在移动到{self._slot_label(slot_idx)}标定位置 X={nominal_x:.1f}mm'
            f'（第{cursor + 1}/{len(sequence)}孔），请勿触碰设备。'
        )
        self._start_stage_timeout()
        self._send_stage_move(nominal_x, 'MOVE_ABS')

    def _calibration_is_live(self):
        return bool(self._cal_session) and str(self.state).startswith('CAL_')

    def _release_calibration_resources(self):
        self._cal_teach_pending_id = None

    def _clear_calibration_session(self):
        self._cal_teach_hold = None
        self._cal_teach_limit_event = None
        self._cal_session = None
        self._cal_load_ack = None
        self._cal_motion_purpose = None
        self._cal_candidate_record = None
        self._cal_exit_requested = False
        self._cal_exit_reason = None
        self._cal_teach_stop_requested = False

    def _discard_calibration_session(self, reason=None):
        """丢弃未完成的示教会话。全停、故障或重新确认物理端后必须调用，
        否则网页会一直显示标定页，且无法再次点“开始标定”。"""
        if not self._cal_session:
            self._cal_exit_requested = False
            self._cal_exit_reason = None
            return False
        bottles_on_tray = self._calibration_bottles_on_tray()
        if reason:
            self._cal_exit_reason = str(reason)
            self._last_calibration_outcome = {
                'status': 'CANCELLED',
                'reason': str(reason),
                'record_id': self.ALIGNMENT_RECORD_ID or None,
                'record_usable': (
                    not bool(self._alignment_calibration_issue())
                    and bool(self._slot_taught_x0_mm)
                ),
            }
        self._release_calibration_resources()
        self._clear_calibration_session()
        return bottles_on_tray

    def _calibration_bottles_on_tray(self):
        session = self._cal_session or {}
        return bool(session.get('loads_done'))

    def _begin_calibration_handoff_move(self):
        """前两孔示教完成：移动到对侧工作端进行第二次装瓶。"""
        session = self._cal_session
        if not session:
            return
        other = self._other_side(session['side'])
        target = self._end_pos_for_side(other)
        session['phase'] = 'MOVE_HANDOFF'
        session['pending_load_side'] = other
        if self.stage_pos_mm is not None and abs(float(self.stage_pos_mm) - target) <= STAGE_POSITION_EPSILON_MM:
            self._enter_calibration_second_load()
            return
        self._cal_motion_purpose = 'HANDOFF'
        self._set_state('CAL_MOVE_HANDOFF')
        self._publish_stage_lock(False)
        self._publish_prompt(
            f'前两孔示教完成，滑台正在移动到{self._side_name(other)}工作端 X={target:.1f}mm 进行第二次装瓶，请勿触碰设备。'
        )
        self._start_stage_timeout()
        self._send_stage_move(target, 'MOVE_ABS')

    def _enter_calibration_second_load(self):
        session = self._cal_session
        if not session:
            return
        session['phase'] = 'LOAD_SECOND'
        self._cal_load_ack = uuid.uuid4().hex
        self._set_state('CAL_WAIT_LOAD')
        self._publish_stage_lock(True)
        self._prompt_calibration_load()

    def _begin_calibration_home_return(self, reason=None):
        """结束（完成或退出）：返回本次标定的起始工作端。"""
        session = self._cal_session
        if not session or self.state == 'CAL_RETURN_HOME':
            return
        stage = self._stage_status or {}
        origin_x = session.get('origin_x0_mm')
        try:
            origin_x = float(origin_x)
        except (TypeError, ValueError):
            origin_x = float('nan')
        if (
            not self._stage_position_known
            or not stage.get('reference_valid')
            or int(stage.get('reference_epoch', 0) or 0) != int(session.get('origin_reference_epoch', 0) or 0)
            or not math.isfinite(origin_x)
        ):
            self._release_calibration_resources()
            self._enter_ERROR('滑台位置未知，无法自动返回标定起始端；保持锁定并人工检查')
            return
        if not self.stage_geometry.inside_soft_limits(
            origin_x, tolerance=self.NEEDLE_TEACH_MAX_OFFSET_MM
        ):
            origin_x = self._end_pos_for_side(session.get('side') or self.current_side)
        self._release_calibration_resources()
        session['phase'] = 'RETURN'
        if self.stage_pos_mm is not None and abs(float(self.stage_pos_mm) - origin_x) <= STAGE_POSITION_EPSILON_MM:
            self._complete_calibration()
            return
        self._cal_motion_purpose = 'HOME'
        self._set_state('CAL_RETURN_HOME')
        self._publish_stage_lock(False)
        self._publish_prompt(
            reason or f'正在返回标定起始端 X={origin_x:.2f}mm，请勿触碰设备。'
        )
        self._start_stage_timeout()
        self._send_stage_move(origin_x, 'MOVE_ABS')

    def _complete_calibration(self):
        """回到起始端后收尾：保存并启用记录（退出则不保存）；瓶保留在托盘上。"""
        session = self._cal_session or {}
        exited = self._cal_exit_requested
        bottles_on_tray = self._calibration_bottles_on_tray()
        save_error = ''
        if not exited and self._cal_candidate_record is not None:
            try:
                self._active_alignment_record = atomic_write_json(
                    self.ALIGNMENT_CALIBRATION_CONFIG_PATH,
                    self._cal_candidate_record,
                )
                self._alignment_load_error = ''
                self.ALIGNMENT_RECORD_ID = str(self._active_alignment_record['record_id'])
            except Exception as exc:
                save_error = str(exc)
        issue = self._alignment_calibration_issue()
        outcome_reason = self._cal_exit_reason or save_error
        outcome_status = 'SAVE_FAILED' if save_error else ('CANCELLED' if exited else 'PASSED')
        if exited and outcome_reason and '超时' in outcome_reason:
            outcome_status = 'TIMED_OUT'
        self._last_calibration_outcome = {
            'status': outcome_status,
            'reason': outcome_reason,
            'record_id': self.ALIGNMENT_RECORD_ID or None,
            'record_usable': not bool(issue) and bool(self._slot_taught_x0_mm),
        }
        self._release_calibration_resources()
        self._clear_calibration_session()
        self._set_state('IDLE')
        self._publish_stage_lock(True)
        if save_error:
            self._publish_prompt(f'标定结束，但记录保存失败：{save_error}；瓶保留在托盘上，请排查后重新示教。')
        elif exited:
            self._publish_prompt(
                '已退出示教标定，本次结果未保存；'
                + ('托盘上已装入的瓶保持原位。' if bottles_on_tray else '滑台参考保持有效。')
            )
        else:
            taught = self._slot_taught_x0_mm or {}
            summary = '，'.join(
                f'{self._slot_label(slot)}X={taught[slot]:.2f}mm'
                for slot in sorted(taught, reverse=True)
            )
            self._publish_prompt(
                f'四孔示教标定完成并已保存启用：{summary}。'
                '四瓶保留于托盘，可于运行页开始顺序滴定。'
            )

    def _exit_alignment_calibration(self, reason='用户退出示教标定'):
        if not self._cal_session:
            return
        self._cal_exit_requested = True
        self._cal_exit_reason = str(reason)
        self._cal_candidate_record = None
        if self.state == 'CAL_WAIT_LOAD' and not self._calibration_bottles_on_tray():
            self._discard_calibration_session(reason)
            self._set_state('IDLE')
            self._publish_stage_lock(True)
            self._publish_prompt('已退出示教标定；未装入任何瓶，滑台参考保持有效。')
            return
        if self.state in ('CAL_MOVE_NOMINAL', 'CAL_MOVE_HANDOFF'):
            self._publish_prompt('已请求退出标定；当前移动完成后将自动返回起始端。')
            return
        if self.state in ('CAL_WAIT_LOAD', 'CAL_NEEDLE_TEACH'):
            self._begin_calibration_home_return('正在退出标定并返回起始端；托盘上已装入的瓶保持原位。')
            return
        if self.state == 'CAL_NEEDLE_TEACH_MOVING':
            self._cal_teach_stop_requested = True
            self._publish_prompt('已请求退出；当前短点动完成后将自动返回起始端。')
            return
        if self.state == 'CAL_RETURN_HOME':
            self._publish_prompt('退出已请求；正在继续返回起始端，请勿触碰设备。')
            return
        # IDLE / STOPPED_LOCKED / ERROR / REFERENCE_*：会话残留时立即关闭，
        # 避免“退出已请求”永远不落地、开始标定按钮被挡住。
        bottles_on_tray = self._calibration_bottles_on_tray()
        keep_state = self.state
        self._discard_calibration_session(reason)
        if keep_state == 'IDLE':
            self._publish_stage_lock(True)
        self._publish_prompt(
            '已关闭示教标定页面；托盘上可能仍装有瓶，请检查机构。'
            if bottles_on_tray else '已关闭示教标定页面。'
        )

    def _enter_calibration_teach(self):
        if not self._cal_session:
            self._enter_ERROR('针头示教缺少有效标定会话')
            return
        session = self._cal_session
        self._cal_teach_hold = None
        self._cal_teach_limit_event = None
        self._cal_teach_pending_id = None
        self._cal_teach_stop_requested = False
        self._set_state('CAL_NEEDLE_TEACH')
        self._publish_stage_lock(True)
        cursor = int(session['slot_cursor'])
        total = len(session['slot_sequence'])
        self._publish_prompt(
            f'第{cursor + 1}/{total}孔 {self._slot_label(session["slot_idx"])} 人工示教：'
            '对照针头与瓶口点动，使瓶口中心对准针头正下方后确认“记住针下位置”。'
        )

    def _teach_limit(self, direction):
        low, high = self.stage_geometry.teach_envelope(
            self._cal_session['nominal_x'], self.NEEDLE_TEACH_MAX_OFFSET_MM)
        self._cal_teach_hold = None
        side = '左' if direction < 0 else '右'
        self._cal_teach_limit_event = {
            'id': uuid.uuid4().hex, 'side': side,
            'minimum_mm': low, 'maximum_mm': high,
            'position_mm': self.stage_pos_mm,
            'message': f'已到达本孔{side}侧允许移动边界，滑台已停止。'
                       f'本孔示教范围为 X={low:.1f}–{high:.1f} mm；可向另一侧调整。',
        }
        self._set_state('CAL_NEEDLE_TEACH')
        self._publish_stage_lock(True)
        self._publish_prompt(self._cal_teach_limit_event['message'])

    def _calibration_teach_start(self, data):
        if self.state != 'CAL_NEEDLE_TEACH' or not self._cal_session or not self.system_active:
            return
        if (data.get('calibration_session_id') != self._cal_session['session_id']
                or not self._web_control_recent() or getattr(self, '_cal_teach_hold', None)):
            return
        try:
            direction = float(data['direction'])
            speed = float(data['speed_mm_s'])
            token = str(data['hold_id'])
            if direction not in (-1, 1) or not token or len(token) > 128:
                return
            if not math.isfinite(speed) or not TEACH_SPEED_MIN_MM_S <= speed <= TEACH_SPEED_MAX_MM_S:
                return
        except (KeyError, TypeError, ValueError, OverflowError):
            return
        now = self.get_clock().now().nanoseconds / 1e9
        self._cal_teach_speed_mm_s = speed
        self._cal_teach_limit_event = None
        self._cal_teach_hold = dict(hold_id=token, direction=int(direction), speed=speed,
                                   session_id=self._cal_session['session_id'],
                                   reference_epoch=self._cal_session['reference_epoch'],
                                   expires=now + 1.0, maximum=now + 60.0)
        self._calibration_teach_hold_tick()

    def _calibration_teach_keepalive(self, data):
        hold = getattr(self, '_cal_teach_hold', None)
        if not hold or data.get('hold_id') != hold['hold_id'] or data.get('calibration_session_id') != hold['session_id']:
            return
        now = self.get_clock().now().nanoseconds / 1e9
        if now >= hold['expires'] or now >= hold['maximum']:
            self._calibration_teach_stop()
            return
        try:
            speed = float(data['speed_mm_s'])
            if not math.isfinite(speed) or not TEACH_SPEED_MIN_MM_S <= speed <= TEACH_SPEED_MAX_MM_S:
                return
        except (KeyError, TypeError, ValueError, OverflowError):
            return
        hold['expires'] = now + 1.0
        hold['speed'] = self._cal_teach_speed_mm_s = speed

    def _calibration_teach_hold_tick(self):
        hold = getattr(self, '_cal_teach_hold', None)
        if not hold:
            return
        now = self.get_clock().now().nanoseconds / 1e9
        if (not self.system_active or not self._web_control_recent()
                or not self._cal_session or self._cal_session['session_id'] != hold['session_id']
                or self.state not in ('CAL_NEEDLE_TEACH', 'CAL_NEEDLE_TEACH_MOVING')
                or now >= hold['expires'] or now >= hold['maximum']):
            self._calibration_teach_stop()
            return
        stage = self._stage_status or {}
        if (not self._stage_position_known or not stage.get('reference_valid')
                or int(stage.get('reference_epoch', -1)) != hold['reference_epoch']
                or self._stage_status_t is None
                or (self.get_clock().now() - self._stage_status_t).nanoseconds / 1e9 > 1.5
                or self.pump_state):
            self._calibration_teach_stop()
            return
        # DONE precedes the driver's acknowledgement of our subsequent LOCK.
        # Wait for that acknowledgement before requesting the next unlock;
        # cached UNLOCKED feedback could otherwise dispatch the next chunk
        # while the previous LOCK is still in flight on another ROS topic.
        if (self.state == 'CAL_NEEDLE_TEACH' and stage.get('locked') is True
                and not stage.get('busy') and self._pending_stage_motion is None):
            self._calibration_teach_jog({'direction': hold['direction'], 'held': True})

    def _calibration_teach_jog(self, data):
        if self.state != 'CAL_NEEDLE_TEACH' or not self._cal_session:
            return
        stage = self._stage_status or {}
        if (not self._stage_position_known or not stage.get('reference_valid')
                or stage.get('locked') is not True or stage.get('busy')
                or self._pending_stage_motion is not None
                or int(stage.get('reference_epoch', 0) or 0) != int(self._cal_session['reference_epoch'])):
            self._publish_prompt('拒绝针头移动：滑台参考、位置或运动状态无效。')
            return
        try:
            direction = float(data.get('direction', 0))
            step = 0.5 if data.get('held') else float(data.get('step_mm', 0.25))
        except (TypeError, ValueError, OverflowError):
            return
        if direction not in (-1, 1) or step not in (0.10, 0.25, 0.50):
            return
        low, high = self.stage_geometry.teach_envelope(
            self._cal_session['nominal_x'], self.NEEDLE_TEACH_MAX_OFFSET_MM)
        remaining = high - self.stage_pos_mm if direction > 0 else self.stage_pos_mm - low
        if not data.get('held') and step > remaining + 1e-6:
            self._teach_limit(direction)
            return
        # One full motor step is the smallest reachable displacement.
        if remaining < 1.0 / 25.6 - 1e-6:
            self._teach_limit(direction)
            return
        delta = direction * min(step, remaining)
        self._cal_teach_stop_requested = False
        self._set_state('CAL_NEEDLE_TEACH_MOVING')
        self._start_stage_timeout()
        speed = (getattr(self, '_cal_teach_hold', None) or {}).get('speed', TEACH_SPEED_MIN_MM_S)
        if self._send_stage_motion('JOG_REL', delta, teach_speed=speed, teach_limits=(low, high)):
            self._cal_teach_pending_id = self._pending_stage_motion['command_id']

    def _calibration_teach_stop(self, data=None):
        hold = getattr(self, '_cal_teach_hold', None)
        if data and data.get('hold_id') and hold and data['hold_id'] != hold['hold_id']:
            return
        self._cal_teach_hold = None
        if self.state not in ('CAL_NEEDLE_TEACH', 'CAL_NEEDLE_TEACH_MOVING'):
            return
        self._cal_teach_stop_requested = True
        if self._deferred_stage_message is not None:
            self._deferred_stage_message = None
            self._pending_stage_motion = None
            self._cal_teach_pending_id = None
            self._stop_stage_timeout()
            self._set_state('CAL_NEEDLE_TEACH')
        if self.state == 'CAL_NEEDLE_TEACH':
            self._publish_stage_lock(True)
            self._publish_prompt('滑台已停止并锁定，当前位置参考保持有效。')
        else:
            self._send_stage_soft_stop()
            self._publish_prompt('已请求停止示教移动，等待滑台停稳锁定。')

    def _calibration_teach_confirm(self):
        if self.state != 'CAL_NEEDLE_TEACH' or not self._cal_session:
            return
        if getattr(self, '_cal_teach_hold', None):
            self._publish_prompt('请先松开方向键并等待滑台停稳，再记录本孔。')
            return
        stage = self._stage_status or {}
        if (
            self._pending_stage_motion is not None or stage.get('busy')
            or not self._stage_position_known or not stage.get('reference_valid')
            or int(stage.get('reference_epoch', 0) or 0) != int(self._cal_session['reference_epoch'])
        ):
            self._publish_prompt('尚不能确认针下位置：请先停止点动并等待滑台锁定。')
            return
        session = self._cal_session
        slot_idx = int(session['slot_idx'])
        taught_x = float(self.stage_pos_mm)
        nominal_x = float(session['nominal_x'])
        session['taught_x0_mm'][slot_idx] = taught_x
        session['teach_x'] = taught_x
        session['slot_cursor'] = int(session['slot_cursor']) + 1
        cursor = int(session['slot_cursor'])
        total = len(session['slot_sequence'])
        self._publish_prompt(
            f'已记录{self._slot_label(slot_idx)}针下位置 X={taught_x:.2f}mm'
            f'（相对名义孔位偏移 {taught_x - nominal_x:+.2f}mm，{cursor}/{total}孔完成）。'
        )
        if cursor == 2:
            # 本端一对示教完成：移动到对侧工作端进行第二次装瓶。
            self._begin_calibration_handoff_move()
            return
        if cursor < total:
            self._advance_calibration_slot()
            return
        self._cal_candidate_record = self._build_slot_teach_record()
        self._begin_calibration_home_return('四个孔位针下位置全部记录完成，正在返回起始端；到达后保存并启用。')

    def _build_slot_teach_record(self):
        session = self._cal_session
        taught = {
            str(slot_idx): float(value)
            for slot_idx, value in sorted(session['taught_x0_mm'].items())
        }
        nominal = {
            str(slot_idx): float(self.stage_geometry.slot_target_x0(slot_idx))
            for slot_idx in range(self.stage_geometry.slot_count)
        }
        return {
            'schema': 7,
            'coordinate_frame': OPERATOR_COORDINATE_FRAME,
            'kind': 'ivts_slot_teach_calibration',
            'record_id': uuid.uuid4().hex,
            'passed': True,
            'created_at_utc': datetime.now(timezone.utc).isoformat(),
            'reference_side': str(session['side']),
            'slot_count': int(self.stage_geometry.slot_count),
            'slot_pitch_mm': float(self.stage_geometry.slot_pitch_mm),
            'slot_nominal_x0_mm': nominal,
            'slot_taught_x0_mm': taught,
            'slot_teach_offset_mm': {
                key: taught[key] - nominal[key] for key in taught
            },
            'datum_source': 'operator_taught_slot_positions',
        }

    def _current_web_session(self, data):
        session = str(data.get('session', '')).strip()
        return bool(
            session
            and session == self._web_control_session
            and self._web_control_recent()
        )

    def web_command_cb(self, msg):
        try:
            data = json.loads(str(msg.data))
        except ValueError:
            return
        if not isinstance(data, dict) or data.get('schema') != 1:
            return
        action = str(data.get('action', '')).strip().upper()
        if action != 'ABORT' and not self._current_web_session(data):
            self._publish_prompt(f'拒绝网页命令 {action or "UNKNOWN"}: 控制会话无效或已超时。')
            return
        stage_actions = {'CONFIRM_REFERENCE', 'SET_START_SIDE', 'START_CYCLE', 'RESET_STAGE', 'POSITION_DELIVERY_CHECK',
                         'START_ALIGNMENT_CALIBRATION', 'CALIBRATION_ACK_LOADED',
                         'CALIBRATION_TEACH_START', 'CALIBRATION_TEACH_KEEPALIVE',
                         'CALIBRATION_TEACH_JOG', 'CALIBRATION_TEACH_CONFIRM', 'MANUAL_ACK',
                         'EXIT_ALIGNMENT_CALIBRATION'}
        manual_command = data.get('command')
        manual_start = (action == 'MANUAL_STAGE' and isinstance(manual_command, dict)
                        and str(manual_command.get('action', '')).upper() in ('RUN', 'START', 'KEEPALIVE'))
        if (action in stage_actions or manual_start) and data.get('coordinate_frame') != OPERATOR_COORDINATE_FRAME:
            self._publish_prompt('左右定义已更新，请刷新控制页；旧页面不能发送滑台操作。')
            return
        if action == 'ABORT':
            self.cycle_abort_cb(Empty())
        elif action == 'START_CYCLE':
            self.cycle_start_cb(Empty())
        elif action == 'PAUSE_CYCLE':
            self._pause_cycle()
        elif action == 'STOP_TITRATION':
            self._stop_titration()
        elif action == 'RESET_STAGE':
            self._reset_stage(data)
        elif action == 'POSITION_DELIVERY_CHECK':
            self._position_delivery_check(data)
        elif action == 'SET_START_SIDE':
            m = String(); m.data = str(data.get('side', ''))
            self.start_side_cb(m)
        elif action == 'MANUAL_ACK':
            m = String(); m.data = str(data.get('ack', ''))
            self.manual_ack_cb(m)
        elif action == 'CONFIRM_REFERENCE':
            m = String(); m.data = str(data.get('side', ''))
            self.reference_confirm_cb(m)
        elif action == 'START_ALIGNMENT_CALIBRATION':
            self._start_alignment_calibration(data)
        elif action == 'CALIBRATION_ACK_LOADED':
            self._calibration_ack_loaded(data)
        elif action == 'CALIBRATION_TEACH_JOG':
            self._calibration_teach_jog(data)
        elif action == 'CALIBRATION_TEACH_START':
            self._calibration_teach_start(data)
        elif action == 'CALIBRATION_TEACH_KEEPALIVE':
            self._calibration_teach_keepalive(data)
        elif action == 'CALIBRATION_TEACH_STOP':
            self._calibration_teach_stop(data)
        elif action == 'CALIBRATION_TEACH_CONFIRM':
            self._calibration_teach_confirm()
        elif action == 'EXIT_ALIGNMENT_CALIBRATION':
            self._exit_alignment_calibration()
        elif action == 'MANUAL_STAGE':
            payload = data.get('command')
            if not isinstance(payload, dict):
                return
            if str(payload.get('action', '')).upper() == 'KEEPALIVE':
                payload['session'] = str(data.get('session', ''))
            m = String(); m.data = json.dumps(payload, ensure_ascii=False, separators=(',', ':'))
            self.stage_manual_cmd_cb(m)
        elif action == 'START_MANUAL_VISUAL_TITRATION':
            self._start_manual_visual_titration()
        elif action == 'START_PUMP_FORWARD':
            self._start_pump_maintenance('FORWARD', data)
        elif action == 'START_PUMP_TITRATE_TEST':
            self._start_pump_maintenance('TITRATE_TEST', data)
        elif action == 'START_PUMP_FLOW_MEASUREMENT':
            self._start_pump_maintenance('TITRATE_TEST', data, measurement=True)
        elif action == 'SET_TITRATION_DUTY':
            self._set_titration_duty(data)
        elif action == 'SET_MAINTENANCE_DUTY':
            self._set_maintenance_duty(data)
        elif action == 'SET_POST_TITRATE_S':
            self._set_post_titrate_s(data)
        elif action == 'PUMP_MAINTENANCE_KEEPALIVE':
            self._pump_maintenance_keepalive(data)
        elif action == 'STOP_PUMP_MAINTENANCE':
            self._stop_pump_maintenance(str(data.get('reason', '操作者松开或停止')))
        elif action == 'DISCONNECT':
            self._disconnect_web_control(data)
        elif action == 'MANUAL_PUMP':
            m = Bool(); m.data = bool(data.get('enabled'))
            self.manual_pump_cmd_cb(m)

    def _disconnect_web_control(self, data):
        request_id = str(data.get('request_id', '')).strip() or uuid.uuid4().hex
        session = str(data.get('session', '')).strip()
        # Cached idle values predate the stop request and are not acknowledgments.
        self._disconnect_ack = None
        self._disconnect_request = {'request_id': request_id, 'session': session,
                                    'stage_confirmed': False, 'pump_confirmed': False}
        self.system_active = False
        self._publish_system_switch(False)
        self._abort_all('网页请求断开控制')
        self._maybe_complete_disconnect()

    def _maybe_complete_disconnect(self):
        request = self._disconnect_request
        if not request:
            return
        stage = self._stage_status or {}
        stopped = (
            request.get('stage_confirmed') is True
            and request.get('pump_confirmed') is True
            and not self.pump_state
            and self._pending_stage_motion is None
            and not bool(stage.get('busy', False))
        )
        if not stopped:
            return
        self._disconnect_ack = {
            'request_id': request['request_id'],
            'session': request['session'],
            'stopped': True,
        }
        self._disconnect_request = None
        self._web_control_authorized = False
        self._last_web_control_heartbeat_t = None
        self._web_control_session = None
        self._publish_structured_status()
        self._publish_prompt('控制会话已安全撤销；泵和滑台均确认停止，网页可以断开。')

    def web_system_request_cb(self, msg):
        try:
            data = json.loads(str(msg.data))
        except ValueError:
            return
        if not isinstance(data, dict) or data.get('schema') != 1:
            return
        session = str(data.get('session', '')).strip()
        action = str(data.get('action', '')).strip().upper()
        if not session or action not in ('ENABLE', 'DISABLE'):
            return
        if action == 'ENABLE':
            if not self._web_control_recent() or session != self._web_control_session:
                self._publish_prompt('拒绝启用系统: 网页控制会话无效或心跳已超时，请重新连接。')
                return
            self.system_active = True
            self._publish_system_switch(True)
            if self.state == 'STOPPED_LOCKED' and self._pending_stage_motion is None and not self._calibration_is_live():
                self._set_state('REFERENCE_REQUIRED')
            self._publish_structured_status()
            self._publish_prompt('系统已启用。请确认物理端以锁定坐标基准。')
            return
        if session != self._web_control_session:
            self.get_logger().warn(f'接受非当前网页会话的安全关闭请求: {session}')
        self.system_active = False
        self._publish_system_switch(False)
        self._abort_all('系统关闭')
        self._publish_structured_status()

    def stage_manual_cmd_cb(self, msg):
        data = None
        try:
            data = json.loads(str(msg.data))
        except ValueError:
            return
        if not isinstance(data, dict) or data.get('schema') != 1:
            return
        action = str(data.get('action', '')).upper()
        session = str(data.get('session', '')).strip()
        if action == 'START':
            if session != self._web_control_session or not self._web_control_recent():
                self._publish_prompt('拒绝手动滑台: 控制会话无效或已超时')
                return
            if self._pending_manual_stage_start is not None:
                self._publish_prompt('拒绝手动滑台: 上一条启动请求仍在等待驱动确认')
                return
            if not self.system_active:
                self._publish_prompt('拒绝手动滑台: 系统尚未启用')
                return
            if self.state not in ('IDLE', 'REFERENCE_REQUIRED', 'STOPPED_LOCKED'):
                self._publish_prompt(f'拒绝手动滑台: 当前自动流程状态为 {self.state}')
                return
            stage = self._stage_status or {}
            if stage.get('reference_valid') or self._stage_position_known:
                self._publish_prompt('拒绝手动滑台: 物理端已经确认；为保护参考坐标，需先中止并使参考失效后才能手动移动')
                return
            if self._pending_stage_motion is not None:
                self._publish_prompt('拒绝手动滑台: 自动运动尚未结束')
                return
            self._send_pump(False)
            self._invalidate_stage_position('手动连续运动')
            self._set_state('REFERENCE_REQUIRED')
            self._pending_manual_stage_start = dict(data)
            self._manual_stage_session = session
            self._publish_stage_lock(False)
            self._publish_prompt('正在解锁滑台并启动手动连续运动；参考位置已失效，停止后请重新确认左/右物理端。')
            self._publish_structured_status()
            return
        elif action in ('STOP', 'SET_SPEED', 'ADJUST_SPEED', 'KEEPALIVE'):
            if action == 'KEEPALIVE' and session != self._manual_stage_session:
                return
            manual_active = (
                self._manual_stage_session is not None
                or self._pending_manual_stage_start is not None
            )
            occupying = (
                self._is_cycle_running()
                or self._calibration_is_live()
                or bool(getattr(self, '_cycle_paused', False))
                or self.state in (
                    'PUMP_FORWARD', 'PUMP_TITRATE_TEST', 'PUMP_MAINTENANCE_STOPPING',
                    'PAUSING', 'STAGE_RESET', 'DELIVERY_POSITION',
                )
            )
            if occupying and not manual_active:
                if action != 'KEEPALIVE':
                    self._publish_prompt('拒绝手动滑台: 协调器正被其它流程占用')
                return
            if action == 'STOP':
                self._pending_manual_stage_start = None
                self._manual_stage_session = None
        else:
            return
        forwarded = String(); forwarded.data = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
        self._safe_publish(self.stage_manual_pub, forwarded)
        self._publish_structured_status()

    # ════════════════════════════════
    #  批量流程
    # ════════════════════════════════
    def _begin_reference_exit(self, side, purpose):
        """遗留入口：历史上从机械端(0/240mm)受控移到工作端(24/216mm)。

        确认参考、开始标定/滴定已不再调用。保留以便消化仍在途的 REFERENCE_EXIT 结果。
        """
        work_x = self._end_pos_for_side(side)
        self.current_side = side
        self.target_stage_pos_mm = work_x
        self._reference_exit_intent = {
            'side': side,
            'target_x0_mm': work_x,
            'reference_epoch': self._stage_reference_epoch,
            'purpose': purpose,
        }
        self._set_state('REFERENCE_EXIT')
        self._publish_prompt(
            f'正在从{self._side_name(side)}物理端向内安全移动到工作端 X={work_x:.1f}mm。'
        )
        self._start_stage_timeout()
        self._send_stage_move(work_x, 'REFERENCE_EXIT')

    def _begin_side_handoff(self, side):
        """到达该侧工作端后的交接：已反应对先卸后装，空位则直接装，随后向对侧扫描。"""
        self.current_side = side
        transfer_slots = self._transfer_slots_for_side(side)
        if any(self.loaded_slots[slot] for slot in transfer_slots):
            self._enter_UNLOAD_PAIR()
        else:
            self._enter_LOAD_PAIR()

    def _enter_LOAD_PAIR(self):
        self._set_state('LOAD_PAIR')
        self._publish_stage_lock(True)
        self.bottle_in_roi = False
        self.bottle_complete = False
        transfer_slots = self._transfer_slots_for_side(self.current_side)
        side_name = self._side_name(self.current_side)
        other_name = self._side_name(self._other_side(self.current_side))
        self._pending_manual_ack = f'load_{self.current_side}'
        self._publish_prompt(
            f'{side_name}: 请手动装上两只新瓶到本端装卸区孔位 {self._slots_label(transfer_slots)}，'
            f'双手离开后确认装瓶。随后向{other_name}扫描滴定该对。'
        )
        self._publish_structured_status()

    def _enter_UNLOAD_PAIR(self):
        self._set_state('UNLOAD_PAIR')
        self._publish_stage_lock(True)
        transfer_slots = self._transfer_slots_for_side(self.current_side)
        side_name = self._side_name(self.current_side)
        self._pending_manual_ack = f'unload_{self.current_side}'
        self._publish_prompt(
            f'{side_name}: 请手动卸下本端装卸区孔位 {self._slots_label(transfer_slots)} 的两只已完成瓶，'
            '双手离开后确认卸瓶。'
        )
        self._publish_structured_status()

    def _enter_POSITION_SAMPLE(self):
        if not self._stage_position_known:
            self._enter_ERROR('滑台软件位置未知，禁止自动定位；请重新确认物理原点')
            return
        alignment_issue = self._alignment_calibration_issue()
        if alignment_issue:
            self._enter_ERROR(alignment_issue)
            return
        slot = self._active_slot()
        self._titration_round = 0
        self._post_recheck = False
        self._set_state('POSITION_SAMPLE')
        self._publish_stage_lock(False)
        self.bottle_complete = False

        # 定位完全依赖滑台绝对坐标：优先四孔示教标定值，否则固定孔距名义值。
        target_pos = self._slot_titration_x0(slot)
        taught = slot in (self._slot_taught_x0_mm or {})
        self.target_stage_pos_mm = target_pos
        self._publish_prompt(
            f'按{"示教标定" if taught else "固定孔距"}定位到{self._slot_label(slot)}：'
            f'当前X0={self.stage_pos_mm:.1f}mm → 目标X0={target_pos:.2f}mm；到位后进入样品预检。'
        )
        self.get_logger().info(
            f'绝对位置移动样品: side={self.current_side}, slot={self._slot_label(slot)}(internal={slot}), '
            f'current_x0={self.stage_pos_mm:.1f}mm, target_x0={target_pos:.2f}mm, taught={taught}'
        )
        if abs(target_pos - self.stage_pos_mm) <= STAGE_POSITION_EPSILON_MM:
            # 残差小于一整步(约0.039mm)无法再驱动，直接视为到位（如4号瓶24mm/1号瓶216mm恰在工作端）。
            self._enter_INSPECT_SAMPLE()
            return
        self._start_stage_timeout()
        self._send_stage_move(target_pos, 'MOVE_ABS')

    def _enter_INSPECT_SAMPLE(self, recheck=False):
        self._post_recheck = bool(recheck)
        self._reset_inspection_state()
        self._inspect_enter_frame = self._last_vision_frame
        self._inspect_last_observation_frame = self._inspect_enter_frame
        self._inspect_enter_t = self.get_clock().now()
        self._set_state('INSPECT_SAMPLE')
        self._publish_stage_lock(True)
        self._cancel_timer('_bottle_verify_timer')
        self._bottle_verify_timer = self.create_timer(BOTTLE_VERIFY_TIMEOUT_S, self._bottle_verify_timeout)
        if self._post_recheck:
            self._publish_prompt(
                f'{self._slot_label(self._active_slot())}静置结束，正在复检终点颜色；'
                '仍为淡黄则进入下一瓶，回褪则补滴。'
            )
        else:
            self._publish_prompt(
                f'{self._slot_label(self._active_slot())}已到针下，等待 {STAGE_VISUAL_REARM_S:.1f}s '
                '画面稳定后确认终点与滴定前基线。'
            )

    def _maybe_decide_sample(self):
        if self.state != 'INSPECT_SAMPLE':
            return
        if not self._inspect_complete_seen:
            return
        if self.bottle_complete:
            self._cancel_timer('_bottle_verify_timer')
            self._inspect_false_count = 0
            if self._post_recheck:
                self.get_logger().info(f'{self._slot_label(self._active_slot())}静置复检确认已到终点')
                self._publish_prompt(
                    f'{self._slot_label(self._active_slot())}静置复检确认已到终点，进入下一瓶。'
                )
            else:
                self.get_logger().info(f'{self._slot_label(self._active_slot())}已判定反应完成, 跳过滴定')
                self._publish_prompt(f'{self._slot_label(self._active_slot())}已反应完成, 跳过滴定。')
            self._finish_current_slot()
            return

        if self._inspect_false_count < INSPECT_FALSE_CONFIRM_MSGS:
            self._inspect_false_count += 1
        if self._inspect_false_count < INSPECT_FALSE_CONFIRM_MSGS:
            self.get_logger().info(
                f'{self._slot_label(self._active_slot())}终点颜色未确认: '
                f'{self._inspect_false_count}/{INSPECT_FALSE_CONFIRM_MSGS}'
            )
            return
        if not self._inspect_baseline_ready:
            self.get_logger().info(
                f'{self._slot_label(self._active_slot())}未达终点状态已确认, 等待滴定前视觉基线就绪'
            )
            return
        if not self._vision_recent():
            self.get_logger().warn('视觉心跳不新鲜, 暂不允许进入自动滴定')
            return
        self._cancel_timer('_bottle_verify_timer')
        self._enter_TITRATING()

    def _enter_TITRATING(self):
        if (
            self.state != 'INSPECT_SAMPLE'
            or not self._inspect_baseline_ready
            or self._inspect_false_count < INSPECT_FALSE_CONFIRM_MSGS
            or not self._vision_recent()
        ):
            self._enter_ERROR('滴定前安全条件不完整，未启动滴定泵')
            return
        self._titration_round = int(self._titration_round or 0) + 1
        self._post_recheck = False
        self._set_state('TITRATING')
        self._publish_stage_lock(True)
        self._titrate_start_t = self.get_clock().now()
        self._titration_done_seen = False
        if self._titration_round > 1:
            self._publish_prompt(
                f'{self._slot_label(self._active_slot())}静置复检未到终点，'
                f'开始第 {self._titration_round:.0f} 次补滴。'
            )
        else:
            self._publish_prompt(f'{self._slot_label(self._active_slot())}未达到终点颜色且基线就绪, 开始自动滴定。')
        self._cancel_timer('_safety_timer')
        self._safety_timer = self.create_timer(SAFE_MAX_TITRATE_S, self._safety_titrate_timeout)
        self._start_pump_heartbeat()
        self._cancel_timer('_delayed_pump_timer')
        self._delayed_pump_timer = self.create_timer(0.2, self._delayed_start_pump)

    def _delayed_start_pump(self):
        self._cancel_timer('_delayed_pump_timer')
        if self.state not in ('TITRATING', 'MANUAL_TITRATING'):
            return
        pump_issue = self._pump_readiness_issue()
        camera_issue = self._camera_pipeline_issue()
        stage_blockers = self._stage_status_blockers()
        stage_issue = stage_blockers[0]['message'] if stage_blockers else None
        if not stage_issue and not (self._stage_status or {}).get('locked', False):
            stage_issue = '滑台未保持停止锁定'
        if pump_issue or camera_issue or stage_issue or not self._vision_recent() or not self._web_control_recent():
            self._send_pump(False)
            self._enter_ERROR(
                '开泵前安全复检失败: '
                + (pump_issue or camera_issue or stage_issue or '视觉或网页控制心跳已失效')
            )
            return
        if self.state == 'MANUAL_TITRATING':
            stage = self._stage_status or {}
            manual_issue = None
            if self.bottle_complete or not self._inspect_baseline_ready:
                manual_issue = '单瓶终点或基线状态已变化'
            elif bool(stage.get('busy', False)) or not bool(stage.get('locked', True)):
                manual_issue = '滑台未保持停止锁定'
            if manual_issue:
                self._send_pump(False)
                self._enter_ERROR(f'开泵前单瓶安全复检失败: {manual_issue}')
                return
        self._send_pump(True)

    def _enter_POST_WAIT(self):
        if self.state != 'TITRATING' or not self._titration_done_seen:
            self._enter_ERROR('非法进入滴定后处理: 未确认自然终点')
            return
        self._set_state('POST_WAIT')
        self._publish_stage_lock(True)
        self._stop_pump_heartbeat()
        self._send_pump(False)
        self._publish_prompt(
            f'{self._slot_label(self._active_slot())}滴定结束, 静置 {self._post_titrate_seconds():.0f} 秒后复检终点。'
        )
        self._arm_post_wait_timer()

    def _post_wait_done(self):
        self._clear_post_wait()
        if self.state != 'POST_WAIT':
            return
        self._enter_INSPECT_SAMPLE(recheck=True)

    def _finish_current_slot(self):
        finished_slot = self._active_slot()
        if finished_slot is not None:
            self.reacted_slots[finished_slot] = True
        self.current_pair_index += 1
        if self.current_pair_index < len(self.current_pair_slots):
            self._enter_POSITION_SAMPLE()
            return
        next_side = self._other_side(self.current_side)
        self._enter_MOVE_TO_END(next_side)

    def _enter_MOVE_TO_END(self, next_side):
        if not self._stage_position_known:
            self._enter_ERROR('滑台软件位置未知，禁止自动跨端移动；请重新确认物理原点')
            return
        self._set_state('MOVE_TO_END')
        self._publish_stage_lock(False)
        self._next_side_after_move = next_side
        self.target_stage_pos_mm = self._end_pos_for_side(next_side)
        transfer_slots = self._transfer_slots_for_side(next_side)
        self._publish_prompt(
            f'本轮扫描滴定完成，滑台移动到{self._side_name(next_side)}工作端 '
            f'X={self.target_stage_pos_mm:.1f}mm；到达后在该端交接 {self._slots_label(transfer_slots)}。'
        )
        self.get_logger().info(
            f'移动到{self._side_name(next_side)}: current_x0={self.stage_pos_mm:.1f}mm, '
            f'target_x0={self.target_stage_pos_mm:.1f}mm'
        )
        if abs(self.target_stage_pos_mm - self.stage_pos_mm) <= STAGE_POSITION_EPSILON_MM:
            next_side = self._next_side_after_move
            self._next_side_after_move = None
            self._begin_side_handoff(next_side)
            return
        self._start_stage_timeout()
        self._send_stage_move(self.target_stage_pos_mm, 'MOVE_ABS')

    # ════════════════════════════════
    #  各状态的回调推进
    # ════════════════════════════════
    def stage_state_cb(self, msg):
        # 通用状态仅供显示/诊断；自动状态机只由完全关联的 motion_result 推进。
        self.get_logger().info(f'滑台显示状态: {msg.data} (coordinator={self.state})')

    def stage_status_cb(self, msg):
        try:
            data = json.loads(str(msg.data))
        except ValueError:
            return
        if not _valid_stage_feedback(data) or data.get('schema') != 1:
            return
        self._stage_status = data
        self._stage_status_t = self.get_clock().now()
        request = getattr(self, '_disconnect_request', None)
        if request:
            request['stage_confirmed'] = (
                data.get('system_active') is False and data.get('busy') is False
                and data.get('manual_running') is False and data.get('reference_valid') is False
            )
        driver_reference_valid = bool(data.get('reference_valid'))
        driver_epoch = int(data.get('reference_epoch', 0) or 0)
        if self._stage_position_known:
            if not driver_reference_valid:
                self._invalidate_stage_position(data.get('last_reason', 'driver_reference_invalid'))
            elif driver_epoch != self._stage_reference_epoch:
                self.get_logger().error(
                    f'检测到未关联的滑台参考代次变化: expected={self._stage_reference_epoch}, actual={driver_epoch}'
                )
                self._invalidate_stage_position('unexpected_reference_epoch')
        if not self._stage_position_known:
            if self.state in ('TITRATING', 'MANUAL_TITRATING', 'INSPECT_SAMPLE', 'MANUAL_INSPECT'):
                self._stop_pump_heartbeat()
                self._send_pump(False)
                self._enter_ERROR('滴定联锁失效: 请先确认左端或右端物理参考')
                return
            if self.state in ('PUMP_FORWARD', 'PUMP_TITRATE_TEST', 'PUMP_MAINTENANCE_STOPPING'):
                # 维护泵送与滑台参考无关：未确认左右端时允许按住泵送。
                # 参考缺失不得把 PUMP_* 打回 REFERENCE_REQUIRED，否则泵驱动
                # 会立刻因“协调器状态不再授权泵送”停泵（按住约几十毫秒即断）。
                session = self._pump_maintenance
                if session and session.get('return_state') == 'IDLE':
                    session['return_state'] = 'REFERENCE_REQUIRED'
            elif self.state not in ('CONFIRMING_REFERENCE', 'STOPPING_STAGE', 'PAUSING'):
                if self._cal_session and self.state.startswith('CAL_'):
                    self._discard_calibration_session('滑台参考位置在示教标定期间失效')
                    self._set_state('ERROR')
                    self._publish_stage_lock(True)
                    self._publish_prompt('滑台参考位置在示教标定期间失效；已停止标定并保持锁定。托盘上可能仍装有瓶，请人工检查后重新确认物理端。')
                elif self.state not in ('REFERENCE_REQUIRED', 'STOPPED_LOCKED', 'ERROR'):
                    self._set_state('REFERENCE_REQUIRED')
                    self._publish_prompt('滑台参考位置已失效，请重新移动到左/右物理端面并确认。')
        if self._pending_reference_request is not None and not self._pending_reference_request.get('sent') and self.system_active and self.state == 'CONFIRMING_REFERENCE' and not data.get('locked', True) and not data.get('busy', False):
            pending = self._pending_reference_request
            pending['sent'] = True
            payload = {'schema': 1, 'request_id': pending['request_id'], 'side': pending['side']}
            reference = String(); reference.data = json.dumps(payload, separators=(',', ':'))
            self._safe_publish(self.stage_reference_pub, reference)
            self._publish_prompt(self._origin_prompt_for_side(pending['side']))
        if self._pending_manual_stage_start is not None and not data.get('locked', True) and not data.get('busy', False):
            if self._manual_stage_session != self._web_control_session or not self._web_control_recent():
                self._pending_manual_stage_start = None
                self._manual_stage_session = None
                self._publish_stage_lock(True)
                self._publish_prompt('已取消手动滑台启动: 网页控制会话已失效。')
            else:
                pending = self._pending_manual_stage_start
                self._pending_manual_stage_start = None
                forwarded = String(); forwarded.data = json.dumps(pending, ensure_ascii=False, separators=(',', ':'))
                self._safe_publish(self.stage_manual_pub, forwarded)
                self._publish_prompt('手动连续运动已启动；请持续观察机构并在接触物理端面前低速停止。')
        if self._deferred_stage_message is not None and self.system_active and self.state not in ('STOPPING_STAGE', 'STOPPED_LOCKED', 'ERROR', 'PAUSING') and not data.get('locked', True) and not data.get('busy', False):
            self._flush_deferred_stage_motion()
        self._publish_structured_status()
        self._maybe_complete_disconnect()

    def stage_motion_result_cb(self, msg):
        try:
            data = json.loads(str(msg.data))
        except ValueError:
            self.get_logger().warn(f'忽略格式错误的滑台结果: {msg.data}')
            return
        if not _valid_stage_feedback(data) or data.get('schema') != 2:
            return
        try:
            command_id = int(data.get('command_id', -1))
        except (TypeError, ValueError, OverflowError):
            return
        run_id = str(data.get('run_id', ''))
        key = (run_id, command_id)
        if key in self._completed_stage_motion_keys:
            return
        pending = self._pending_stage_motion
        if not pending or run_id != pending['run_id'] or command_id != pending['command_id'] or data.get('mode') != pending['mode']:
            self.get_logger().warn(f'忽略迟到/不匹配滑台结果: {data}')
            return
        status = data.get('status')
        if status not in ('DONE', 'ABORTED', 'REJECTED'):
            return
        self._remember_completed_stage_motion(key)
        self._pending_stage_motion = None
        self._deferred_stage_message = None
        self._maybe_complete_disconnect()
        self._stop_stage_timeout()
        self._stage_position_known = bool(data.get('reference_valid')) and data.get('estimated_x0_mm') is not None
        self._stage_reference_epoch = int(data.get('reference_epoch', self._stage_reference_epoch) or 0)
        self.stage_pos_mm = float(data['estimated_x0_mm']) if self._stage_position_known else None
        result_stage = dict(self._stage_status or {})
        result_stage.update({
            'busy': False,
            'reference_valid': bool(data.get('reference_valid')),
            'reference_epoch': int(data.get('reference_epoch', self._stage_reference_epoch) or 0),
            'estimated_x0_mm': data.get('estimated_x0_mm'),
        })
        self._stage_status = result_stage
        if self._cal_session and (status == 'DONE' or (status == 'ABORTED' and data.get('reason') == 'soft_pause')):
            try:
                self._cal_session['net_executed_steps'] = int(self._cal_session.get('net_executed_steps', 0)) + int(data.get('signed_completed_steps', 0))
            except (TypeError, ValueError):
                self._cal_session['net_executed_steps'] = 0

        if pending['mode'] != 'JOG_REL' and self.state in ('CAL_MOVE_NOMINAL', 'CAL_MOVE_HANDOFF', 'CAL_RETURN_HOME'):
            if status != 'DONE' or not self._stage_position_known:
                self._enter_ERROR(f'示教标定滑台运动失败: {status} {data.get("reason", "")}')
                return
            purpose = self._cal_motion_purpose
            self._cal_motion_purpose = None
            if purpose in ('SLOT', 'HANDOFF') and self._cal_exit_requested:
                self._begin_calibration_home_return('当前移动已完成，正在退出并返回起始端。')
            elif purpose == 'SLOT':
                self._enter_calibration_teach()
            elif purpose == 'HANDOFF':
                self._enter_calibration_second_load()
            elif purpose == 'HOME':
                origin_x = float(self._cal_session['origin_x0_mm'])
                if not self.stage_geometry.inside_soft_limits(
                    origin_x, tolerance=self.NEEDLE_TEACH_MAX_OFFSET_MM
                ):
                    origin_x = self._end_pos_for_side(self._cal_session.get('side'))
                step_tolerance_mm = 1.0 / 25.6 + 1e-6
                if abs(float(self.stage_pos_mm) - origin_x) > step_tolerance_mm:
                    self._enter_ERROR('标定返回完成，但最终位置未回到记录的起始端')
                    return
                self._complete_calibration()
            return

        if self.state == 'PAUSING':
            self._reference_exit_intent = None
            if not self._stage_position_known:
                # 排空的滑台运动以参考丢失收场（硬中止/驱动异常）：
                # 不得谎称“参考保持有效”，恢复快照作废。
                self._cycle_paused = False
                self._paused_resume = None
                self._stop_titration_requested = False
                self._set_state('REFERENCE_REQUIRED')
                self._publish_stage_lock(True)
                self._publish_prompt(
                    '暂停等待的滑台运动未正常完成，参考已失效；'
                    '请将托盘移到左/右物理端并重新确认。'
                )
                return
            # DONE（软停前恰好到位）或 ABORTED/soft_pause（原位停住）都算
            # 暂停落地：位置精确已知、参考有效。
            self._cycle_paused = True
            self._set_state('IDLE')
            self._publish_stage_lock(True)
            if getattr(self, '_stop_titration_requested', False):
                # 停止滴定在滑台停住后落地：终止而非暂停。
                self._finalize_titration_stop()
                return
            self._publish_prompt(
                '流程已暂停：滑台已停在当前位置，泵已停止，参考保持有效。'
                '可自当前进度恢复；软件全停将撤销参考。'
            )
            return

        if self.state == 'STOPPING_STAGE':
            self._cancel_timer('_stage_stop_timer')
            self._set_state('STOPPED_LOCKED')
            self._publish_stage_lock(True)
            self._publish_prompt('滑台已停止且参考位置失效；检查后重新确认左/右物理端，系统将开始新循环。')
            return

        if pending['mode'] == 'JOG_REL':
            if self.state == 'CAL_NEEDLE_TEACH_MOVING' and command_id == self._cal_teach_pending_id:
                self._cal_teach_pending_id = None
                if (status != 'DONE' and not (status == 'ABORTED' and data.get('reason') == 'soft_pause')) or not self._stage_position_known:
                    self._cal_teach_hold = None
                    self._enter_ERROR(f'针头示教点动未完成: {status} {data.get("reason", "")}')
                    return
                if self._cal_exit_requested:
                    self._begin_calibration_home_return('点动完成，正在退出并返回起始端。')
                    return
                self._set_state('CAL_NEEDLE_TEACH')
                self._publish_stage_lock(True)
                self._publish_prompt(
                    f'点动完成，当前位置 X={self.stage_pos_mm:.2f}mm；'
                    '可继续微调、停止锁定，或确认针下位置。'
                )
            return

        if status != 'DONE' or not self._stage_position_known:
            self._enter_ERROR(f'直线滑台未完成运动: {status} {data.get("reason", "")}')
            return
        target = float(pending['target_x0_mm'])
        if abs(self.stage_pos_mm - target) > 0.05:
            self._enter_ERROR('滑台结果估算位置与绝对目标不一致')
            return
        if self.state == 'DELIVERY_POSITION':
            check = getattr(self, '_delivery_position', None) or {}
            if (check.get('reference_epoch') != self._stage_reference_epoch
                    or check.get('calibration_record_id') != (self._active_alignment_record or {}).get('record_id')):
                self._enter_ERROR('接液定位期间参考或示教记录发生变化')
                return
            check.update(result='DONE', final_x0_mm=self.stage_pos_mm)
            self._publish_stage_lock(True)
            self._set_state('IDLE')
            self._publish_prompt(f'接液检查{check.get("bottle_number")}号瓶已定位并锁定；泵保持关闭，等待限时送水。')
        elif self.state == 'STAGE_RESET':
            side = getattr(self, '_reset_move_side', None) or 'LEFT'
            self._reset_move_side = None
            self._set_state('IDLE')
            self._publish_stage_lock(True)
            self._publish_prompt(
                f'滑台已复位至{self._side_name(side)}工作位 X={self.stage_pos_mm:.1f}mm；参考保持有效。'
            )
        elif self.state == 'POSITION_SAMPLE':
            self._enter_INSPECT_SAMPLE()
        elif self.state == 'MOVE_TO_END':
            next_side = self._next_side_after_move
            self._next_side_after_move = None
            self._begin_side_handoff(next_side)
        elif self.state == 'REFERENCE_EXIT':
            self.target_stage_pos_mm = self.stage_pos_mm
            intent = self._reference_exit_intent
            self._reference_exit_intent = None
            purpose = intent.get('purpose') if isinstance(intent, dict) else None
            if isinstance(intent, dict):
                if (
                    str(intent.get('side')) != str(self.current_side)
                    or abs(float(intent.get('target_x0_mm')) - float(self.stage_pos_mm)) > 0.05
                    or int(intent.get('reference_epoch', -1)) != int(data.get('reference_epoch', -2))
                ):
                    self._enter_ERROR('物理端离端结果与授权上下文不一致')
                    return
            if purpose == 'START_CALIBRATION':
                if not self.system_active or not self._web_control_recent():
                    self._enter_ERROR('到达工作端时网页控制授权已失效，未创建标定装瓶会话')
                    return
                self._begin_alignment_calibration_at_origin(
                    self.current_side, float(self.stage_pos_mm),
                    from_reference_exit=True,
                )
                return
            if purpose == 'START_MANUAL_VISUAL_TITRATION':
                if not self.system_active or not self._web_control_recent():
                    self._enter_ERROR('到达工作端时网页控制授权已失效，未开始单瓶预检')
                    return
                self._publish_prompt(
                    f'已到{self._side_name(self.current_side)}工作端 X={self.stage_pos_mm:.1f}mm，开始单瓶滴定预检。'
                )
                self._begin_manual_visual_inspection()
                return
            alignment_issue = self._alignment_calibration_issue()
            if purpose == 'START_CYCLE':
                if alignment_issue:
                    self._set_state('IDLE')
                    self._publish_stage_lock(True)
                    self._publish_prompt(
                        f'物理端参考完成，但自动流程尚未启动：{alignment_issue}。'
                        '滑台已停于工作端。完成示教标定后开始流程。'
                    )
                    return
                self._publish_prompt(
                    f'物理端参考完成，已到{self._side_name(self.current_side)}工作端'
                    f'X={self.stage_pos_mm:.1f}mm；自动进入本端流程。'
                )
                self._start_cycle_from_side(self.current_side)
                return
            self._set_state('IDLE')
            self._publish_stage_lock(True)
            self._publish_prompt(
                f'物理端参考和离端运动完成：已到{self._side_name(self.current_side)}工作端'
                f'X={self.stage_pos_mm:.1f}mm，可开始新循环。'
            )

    def titrate_done_cb(self, msg):
        if not msg.data:
            return
        if self.state == 'TITRATING':
            self._titration_done_seen = True
            self._cancel_timer('_safety_timer')
            self._enter_POST_WAIT()
        elif self.state == 'MANUAL_TITRATING':
            self._enter_MANUAL_POST_WAIT()

    def pump_status_cb(self, msg):
        try:
            data = json.loads(str(msg.data))
        except ValueError:
            return
        if not isinstance(data, dict) or data.get('schema') != 1:
            return
        self._pump_status = data
        self._pump_status_t = self.get_clock().now()
        request = getattr(self, '_disconnect_request', None)
        if request:
            request['pump_confirmed'] = (
                data.get('system_active') is False and data.get('running') is False
                and data.get('ready') is True and not data.get('fault_code')
            )
        if self.state in ('TITRATING', 'MANUAL_TITRATING', 'PUMP_FORWARD', 'PUMP_TITRATE_TEST') and not data.get('ready', False):
            self._send_pump(False)
            if self.state in ('PUMP_FORWARD', 'PUMP_TITRATE_TEST'):
                self._stop_pump_maintenance(
                    f'水泵驱动故障: {data.get("detail") or data.get("fault_code") or "unknown"}'
                )
            else:
                self._enter_ERROR(f'水泵驱动故障: {data.get("detail") or data.get("fault_code") or "unknown"}')
            return
        self._publish_structured_status()
        self._maybe_complete_disconnect()

    def pump_state_cb(self, msg):
        self.pump_state = bool(msg.data)
        pump_states = ('TITRATING', 'MANUAL_TITRATING', 'PUMP_FORWARD', 'PUMP_TITRATE_TEST')
        if self.state == 'PUMP_MAINTENANCE_STOPPING' and not self.pump_state:
            self._finish_pump_maintenance_stop()
            self._maybe_complete_disconnect()
            return
        if self.state not in pump_states and self.state != 'PUMP_MAINTENANCE_STOPPING' and self.pump_state:
            # 停泵反馈宽限：离开滴定态的瞬间，驱动 0.5s 周期的“运行中”反馈可能
            # 仍在途（例如 TITRATING→POST_WAIT 与停泵命令交叠），先重发停泵，
            # 仅当停泵命令发出后反馈超期仍为运行才判定为故障。
            now = self.get_clock().now()
            stop_age = (
                (now - self._pump_stop_sent_t).nanoseconds / 1e9
                if self._pump_stop_sent_t is not None else None
            )
            self._send_pump(False)
            if stop_age is None or stop_age <= self.PUMP_STOP_FEEDBACK_GRACE_S:
                return
            if self.state not in ('ERROR',):
                self._enter_ERROR('泵驱动反馈仍在运行, 但协调器不处于授权泵送状态')
            return
        if self.state in pump_states and self._pump_expect_running and not self.pump_state:
            grace_elapsed = 999.0
            if self._pump_start_feedback_grace_t is not None:
                grace_elapsed = (self.get_clock().now() - self._pump_start_feedback_grace_t).nanoseconds / 1e9
            if grace_elapsed >= 1.0:
                self._stop_pump_heartbeat()
                self._send_pump(False)
                self._enter_ERROR('泵驱动意外停止, 已中止滴定')
        self._maybe_complete_disconnect()

    def web_control_heartbeat_cb(self, msg):
        try:
            data = json.loads(str(msg.data))
        except ValueError:
            return
        if not isinstance(data, dict) or data.get('schema') != 1:
            return
        session = str(data.get('session', '')).strip()
        if not session:
            return
        if self.system_active and self._web_control_session not in (None, session):
            self.get_logger().warn(f'忽略非当前网页会话心跳: {session}')
            return
        if self._web_control_session != session:
            self._web_control_session = session
            self.get_logger().info(f'网页控制会话已建立: {session}')
        self._last_web_control_heartbeat_t = self.get_clock().now()
        self._web_control_authorized = True
        self._admission_status_tick()

    def _web_control_recent(self):
        if not self._web_control_authorized or self._last_web_control_heartbeat_t is None:
            return False
        elapsed = (self.get_clock().now() - self._last_web_control_heartbeat_t).nanoseconds / 1e9
        return elapsed <= self.WEB_CONTROL_TIMEOUT_S

    def vision_heartbeat_cb(self, msg):
        self._last_vision_heartbeat_t = self.get_clock().now()
        data = str(msg.data)
        for part in data.split():
            if part.startswith('frame='):
                try:
                    self._last_vision_frame = int(part.split('=', 1)[1])
                except ValueError:
                    pass

    def camera_status_cb(self, msg):
        try:
            data = json.loads(str(msg.data))
        except ValueError:
            data = {'schema': 1, 'state': str(msg.data), 'ready': str(msg.data).startswith('OK')}
        if isinstance(data, dict):
            self._last_camera_status = data
            self._publish_structured_status()

    def camera_heartbeat_cb(self, msg):
        self._last_camera_heartbeat_t = self.get_clock().now()
        try:
            data = json.loads(str(msg.data))
        except ValueError:
            return
        if isinstance(data, dict):
            self._last_camera_status = data
            self._admission_status_tick()

    def vision_observation_cb(self, msg):
        if self.state not in ('INSPECT_SAMPLE', 'MANUAL_INSPECT'):
            return

        expected_state = self.state
        data = str(msg.data)
        parts = {}
        for part in data.split():
            if '=' in part:
                key, value = part.split('=', 1)
                parts[key] = value

        # 透明瓶模式：观测来自固定针下ROI，不再要求瓶子轨迹字段。
        required_bool_fields = ('sample', 'complete', 'baseline_ready')
        if (
            parts.get('schema') != '1'
            or parts.get('state') != expected_state
            or any(parts.get(key) not in ('0', '1') for key in required_bool_fields)
        ):
            return
        try:
            frame = int(parts.get('frame', '-1'))
            stamp_ns = int(parts.get('stamp_ns', '0'))
        except ValueError:
            return
        now_ns = self.get_clock().now().nanoseconds
        source_age_s = (now_ns - stamp_ns) / 1e9
        if stamp_ns <= 0 or source_age_s < -0.05 or source_age_s > 0.75:
            return
        if frame < 0 or frame <= self._inspect_enter_frame:
            return
        if self._inspect_enter_t is None:
            return
        inspect_age = (self.get_clock().now() - self._inspect_enter_t).nanoseconds / 1e9
        if inspect_age < STAGE_VISUAL_REARM_S:
            return
        if frame <= self._inspect_last_observation_frame:
            return

        self._inspect_last_observation_frame = frame
        self.bottle_in_roi = parts['sample'] == '1'
        self.bottle_complete = parts['complete'] == '1'
        self._inspect_baseline_ready = parts['baseline_ready'] == '1'
        self._inspect_complete_seen = True
        if expected_state == 'MANUAL_INSPECT':
            self._maybe_decide_manual_sample()
        else:
            self._maybe_decide_sample()

    def _maybe_decide_manual_sample(self):
        if self.state != 'MANUAL_INSPECT':
            return
        if not self._inspect_complete_seen:
            return
        if self.bottle_complete:
            self._manual_complete_count += 1
            self._manual_visual.update({
                'endpoint_absent_confirmed': False,
                'blocking_reason': f'正在复核终点颜色 {self._manual_complete_count}/3',
            })
            if self._manual_complete_count >= 3:
                self._finish_manual_visual_attempt('ALREADY_AT_ENDPOINT', '单瓶预检未通过：样品已呈终点颜色。')
            else:
                self._publish_prompt('单瓶视觉预检：检测到终点颜色，正在复核，泵保持关闭。')
            return
        self._manual_complete_count = 0
        if not self._inspect_baseline_ready:
            self._manual_visual.update({
                'endpoint_absent_confirmed': True,
                'baseline_ready': False, 'blocking_reason': '未达终点已确认，正在采集滴定前基线',
            })
            self._publish_prompt('单瓶视觉预检：未达终点已确认，正在采集滴定前基线。')
            return
        self._manual_visual.update({
            'endpoint_absent_confirmed': True,
            'baseline_ready': True, 'phase': 'TITRATE', 'blocking_reason': '预检通过，准备开泵',
        })
        self._cancel_timer('_bottle_verify_timer')
        self._enter_MANUAL_TITRATING()

    def pump_cmd_cb(self, msg):
        elapsed = (self.get_clock().now() - self._startup_time).nanoseconds / 1e9
        if elapsed < self._STARTUP_GRACE_S:
            self.get_logger().info(f'启动保护期 ({elapsed:.1f}s < {self._STARTUP_GRACE_S}s), 忽略 pump_cmd')
            return
        if self.state == 'TITRATING' and msg.data is False:
            if self._titration_done_seen:
                return
            self.get_logger().warn('TITRATING 收到 /pump_cmd=False, 但未收到 /titration/done=True')
            self._cancel_timer('_safety_timer')
            self._enter_ERROR('滴定泵停止但视觉未确认自然终点')

    def manual_pump_cmd_cb(self, msg):
        if not self.system_active:
            self.get_logger().warn('系统未启动, 忽略手动泵请求')
            return
        if msg.data is True:
            self._start_manual_visual_titration()
            return
        if self.state in ('MANUAL_INSPECT', 'MANUAL_TITRATING'):
            self._send_pump(False)
            if self.state == 'MANUAL_TITRATING':
                self._enter_MANUAL_POST_WAIT()
            else:
                self._finish_manual_visual_attempt('OPERATOR_CANCELLED', '操作者已取消单瓶滴定预检。')
        elif self.state == 'TITRATING':
            self._send_pump(False)
            self._enter_ERROR('手动急停: 自动滴定中收到停泵请求')
        else:
            self._send_pump(False)

    def vision_error_cb(self, msg):
        reason = str(msg.data).strip() or '视觉错误'
        # 预检底色已是碘色：样品已到终点或刚滴过，按跳过处理，不得进 ERROR 撤参考。
        if str(reason).startswith('pre_baseline_too_dark'):
            if self.state == 'INSPECT_SAMPLE':
                self.bottle_complete = True
                self._inspect_complete_seen = True
                self._publish_prompt(
                    f'{self._slot_label(self._active_slot())}预检见到底色已呈碘色，按已到终点跳过滴定。'
                )
                self._finish_current_slot()
                return
            if self.state == 'MANUAL_INSPECT':
                self._finish_manual_visual_attempt(
                    'ALREADY_AT_ENDPOINT',
                    '单瓶预检未通过：滴定前底色已呈碘色。',
                )
                return
        if self.state in ('TITRATING', 'MANUAL_TITRATING'):
            self._send_pump(False)
            if self.state == 'MANUAL_TITRATING':
                self._enter_ERROR(f'手动滴定视觉错误: {reason}')
            else:
                self._enter_ERROR(f'视觉终点检测错误: {reason}')
        elif self.state in ('INSPECT_SAMPLE', 'MANUAL_INSPECT'):
            label = '手动视觉预检' if self.state == 'MANUAL_INSPECT' else '视觉预检'
            self._enter_ERROR(f'{label}错误: {reason}')

    # ────── 手动滴定模式 ──────
    def _start_manual_visual_titration(self):
        blockers = self._manual_visual_start_blockers()
        if blockers:
            self._publish_prompt(f'拒绝单瓶滴定: {blockers[0]["message"]}')
            self._send_pump(False)
            return
        stage = self._stage_status or {}
        side = str(stage.get('reference_side') or '').upper()
        self.current_side = side
        self._run_id = uuid.uuid4().hex
        self._motion_command_seq = 0
        self._pending_stage_motion = None
        self.stage_pos_mm = float(stage['estimated_x0_mm'])
        self.target_stage_pos_mm = self.stage_pos_mm
        if self._x_is_mechanical_endpoint(self.stage_pos_mm, side):
            self._publish_prompt(
                '拒绝单瓶滴定: 当前位置在物理端。请先把样品孔移到针下后再开始。'
            )
            self._send_pump(False)
            return
        self._begin_manual_visual_inspection()

    def _begin_manual_visual_inspection(self):
        alignment_issue = self._alignment_calibration_issue()
        if alignment_issue:
            self._enter_ERROR(f'单瓶滴定标定复检失败: {alignment_issue}')
            return
        if self.stage_pos_mm is None or not self.stage_geometry.inside_soft_limits(
            float(self.stage_pos_mm), tolerance=self.NEEDLE_TEACH_MAX_OFFSET_MM
        ):
            self._enter_ERROR('单瓶滴定开始位置不在 24..216mm 安全工作范围')
            return
        # 透明瓶模式：瓶子位置由操作者摆放并负责，视觉只做终点颜色预检和基线。
        self._manual_visual_mode = True
        self._manual_visual.update({
            'active': True, 'sample_confirmed': False,
            'endpoint_absent_confirmed': False, 'baseline_ready': False,
            'retryable': True, 'last_outcome': None,
        })
        self._enter_MANUAL_INSPECT()

    def _finish_manual_visual_attempt(self, outcome, message):
        self._cancel_timer('_bottle_verify_timer')
        self._send_pump(False)
        self._manual_visual_mode = False
        self._reset_inspection_state()
        self._manual_complete_count = 0
        self._manual_visual.update({
            'active': False, 'phase': 'IDLE', 'blocking_reason': message,
            'retryable': True,
            'last_outcome': str(outcome),
        })
        self._set_state('IDLE')
        self._publish_stage_lock(True)
        self._publish_prompt(f'{message} 泵从未启动，滑台参考保持有效，可检查后重试。')

    def _enter_MANUAL_INSPECT(self):
        if not self._manual_visual_mode:
            self._enter_ERROR('单瓶样品预检缺少有效会话')
            return
        self._reset_inspection_state()
        self._inspect_enter_frame = self._last_vision_frame
        self._inspect_last_observation_frame = self._inspect_enter_frame
        self._inspect_enter_t = self.get_clock().now()
        self._manual_complete_count = 0
        self._manual_visual.update({
            'phase': 'INSPECT',
            'blocking_reason': '等待未达终点证据和滴定前基线',
        })
        self._set_state('MANUAL_INSPECT')
        self._publish_stage_lock(True)
        self._send_pump(False)
        self._cancel_timer('_bottle_verify_timer')
        self._bottle_verify_timer = self.create_timer(12.0, self._bottle_verify_timeout)
        self._publish_prompt(
            '单瓶滴定 1/2：请确认目标瓶已人工放到针头正下方；'
            '正在用固定针下观察区确认未达终点并采集滴定前基线。'
        )

    def _enter_MANUAL_TITRATING(self):
        recent_vision = self._vision_recent()
        pump_issue = self._pump_readiness_issue()
        stage = self._stage_status or {}
        stage_still = bool(stage.get('locked', True)) and not bool(stage.get('busy', False))
        if (self.state != 'MANUAL_INSPECT' or not recent_vision
                or self.bottle_complete or not self._inspect_baseline_ready or not stage_still
                or pump_issue):
            self._publish_prompt(f'拒绝单瓶开泵: {pump_issue or "终点或基线复检尚未完成，或滑台未锁定"}。')
            self._send_pump(False)
            return
        self._manual_visual.update({'phase': 'TITRATE', 'blocking_reason': '滴定中，持续监测视觉终点'})
        self._set_state('MANUAL_TITRATING')
        self._publish_stage_lock(True)
        self._start_pump_heartbeat()
        self._cancel_timer('_delayed_pump_timer')
        self._delayed_pump_timer = self.create_timer(0.2, self._delayed_start_pump)
        self._publish_prompt('单瓶滴定 2/2：滴定中，持续监测终点颜色。')
        self._cancel_timer('_safety_timer')
        self._safety_timer = self.create_timer(SAFE_MAX_TITRATE_S,
                                               self._safety_titrate_timeout_manual)

    def _enter_MANUAL_POST_WAIT(self):
        self._set_state('MANUAL_POST_WAIT')
        self._publish_stage_lock(True)
        self._stop_pump_heartbeat()
        self._send_pump(False)
        self._publish_prompt(f'手动滴定结束, {self._post_titrate_seconds():.0f}秒后解锁。')
        self._cancel_timer('_safety_timer')
        self._arm_post_wait_timer()

    def _manual_post_wait_done(self):
        self._clear_post_wait()
        self._manual_visual_mode = False
        self._manual_visual.update({'active': False, 'phase': 'IDLE', 'blocking_reason': '单瓶滴定与后处理完成', 'last_outcome': 'COMPLETED'})
        self._reset_inspection_state()
        self._set_state('IDLE')
        self._publish_stage_lock(True)
        self._publish_prompt('手动滴定后处理结束，滑台保持锁定；需要动作时由协调器按流程解锁。')

    def _vision_recent(self):
        if self._last_vision_heartbeat_t is None:
            return False
        elapsed = (self.get_clock().now() - self._last_vision_heartbeat_t).nanoseconds / 1e9
        return elapsed <= self.VISION_STALE_TIMEOUT_S

    def _vision_watchdog_cb(self):
        if self.system_active and not self._web_control_recent():
            if self.state in ('PUMP_FORWARD', 'PUMP_TITRATE_TEST', 'PUMP_MAINTENANCE_STOPPING'):
                self._stop_pump_maintenance('网页控制租约失效')
            elapsed = None
            if self._last_web_control_heartbeat_t is not None:
                elapsed = (self.get_clock().now() - self._last_web_control_heartbeat_t).nanoseconds / 1e9
            self._web_control_authorized = False
            detail = '从未收到网页控制心跳' if elapsed is None else f'网页控制心跳超时 {elapsed:.1f}s'
            self.get_logger().error(f'{detail}，执行软件全停并关闭系统')
            self.system_active = False
            self._publish_system_switch(False)
            self._abort_all(detail)
            self._publish_structured_status()
            return
        if self.state not in ('INSPECT_SAMPLE', 'MANUAL_INSPECT', 'TITRATING', 'MANUAL_TITRATING'):
            return
        if self.state in ('TITRATING', 'MANUAL_TITRATING'):
            stage_blockers = self._stage_status_blockers()
            stage_issue = stage_blockers[0]['message'] if stage_blockers else None
            if not stage_issue and not (self._stage_status or {}).get('locked', False):
                stage_issue = '滑台未保持停止锁定'
            interlock_issue = stage_issue or self._camera_pipeline_issue()
            if interlock_issue:
                self._stop_pump_heartbeat()
                self._send_pump(False)
                self._enter_ERROR(f'滴定联锁失效: {interlock_issue}')
                return
            pump_issue = self._pump_readiness_issue()
            if pump_issue:
                self._stop_pump_heartbeat()
                self._send_pump(False)
                if self.state in ('PUMP_FORWARD', 'PUMP_TITRATE_TEST'):
                    self._stop_pump_maintenance(f'水泵状态监督失效: {pump_issue}')
                else:
                    self._enter_ERROR(f'水泵状态监督失效: {pump_issue}')
                return
        if self._last_vision_heartbeat_t is None:
            elapsed = None
        else:
            elapsed = (self.get_clock().now() - self._last_vision_heartbeat_t).nanoseconds / 1e9
        stale = elapsed is None or elapsed > self.VISION_STALE_TIMEOUT_S
        if stale and self.state in ('PUMP_FORWARD', 'PUMP_TITRATE_TEST'):
            self._stop_pump_maintenance('维护泵送期间网页或内部监督链路失效')
        elif stale and self.state in ('TITRATING', 'MANUAL_TITRATING'):
            self._send_pump(False)
            detail = '从未收到视觉帧' if elapsed is None else f'视觉帧超时 {elapsed:.1f}s'
            self._enter_ERROR(f'{detail}, 已强制停泵')
        elif stale and self.state == 'MANUAL_INSPECT':
            self._send_pump(False)
            detail = '从未收到视觉帧' if elapsed is None else f'视觉帧超时 {elapsed:.1f}s'
            self._enter_ERROR(f'{detail}, 单瓶滴定准备已中止')

    def _safety_titrate_timeout_manual(self):
        self._cancel_timer('_safety_timer')
        if self.state == 'MANUAL_TITRATING':
            self.get_logger().error(f'手动滴定超过 {SAFE_MAX_TITRATE_S}s → 强停泵 + 30s 缓冲')
            self._send_pump(False)
            self._enter_MANUAL_POST_WAIT()

    def _safety_titrate_timeout(self):
        self._cancel_timer('_safety_timer')
        if self.state == 'TITRATING':
            self.get_logger().error(f'滴定超过 {SAFE_MAX_TITRATE_S}s 仍未出终点 → 强停泵 + ERROR')
            self._send_pump(False)
            self._enter_ERROR(f'滴定超过 {SAFE_MAX_TITRATE_S:.0f}s 仍未检测到自然终点')

    def _stage_timeout(self):
        self._stop_stage_timeout()
        if self.state in ('POSITION_SAMPLE', 'MOVE_TO_END', 'REFERENCE_EXIT', 'PAUSING', 'STAGE_RESET', 'DELIVERY_POSITION', 'CAL_MOVE_NOMINAL', 'CAL_MOVE_HANDOFF', 'CAL_RETURN_HOME', 'CAL_NEEDLE_TEACH_MOVING') and self._pending_stage_motion is not None:
            if self.state.startswith('CAL_'):
                self._discard_calibration_session(
                    f'直线滑台运动超过 {STAGE_MOVE_TIMEOUT_S:.0f}s 未完成'
                )
            self._begin_stage_stop_drain(f'直线滑台运动超过 {STAGE_MOVE_TIMEOUT_S:.0f}s 未完成')

    def _bottle_verify_timeout(self):
        self._cancel_timer('_bottle_verify_timer')
        if self.state == 'MANUAL_INSPECT':
            self._finish_manual_visual_attempt('BASELINE_TIMEOUT', '单瓶预检超时：终点状态或基线未完成确认。')
            return
        if self.state == 'INSPECT_SAMPLE':
            self._enter_ERROR(f'样品预检在 {BOTTLE_VERIFY_TIMEOUT_S:.0f}s 内未完成终点状态与基线确认')

    def _enter_ERROR(self, reason):
        self._last_error_reason = str(reason)
        self._reference_exit_intent = None
        self._pending_reference_request = None
        if self._pending_stage_motion is not None and self.state != 'STOPPING_STAGE':
            self._discard_calibration_session(reason)
            self._begin_stage_stop_drain(reason)
            return
        self._stop_stage_timeout()
        self._discard_calibration_session(reason)
        self._send_stage_cmd(0)
        self._cancel_timer('_bottle_verify_timer')
        self._cancel_timer('_post_wait_timer')
        self._cancel_timer('_safety_timer')
        self._stop_pump_heartbeat()
        self._cancel_timer('_delayed_pump_timer')
        self._pending_manual_stage_start = None
        self._manual_stage_session = None
        self._pending_manual_ack = None
        self._reset_inspection_state()
        self._manual_visual_mode = False
        self._manual_visual.update({
            'active': False, 'phase': 'ERROR', 'blocking_reason': str(reason),
            'retryable': False,
        })
        self._set_state('ERROR')
        self._send_pump(False)
        self._publish_stage_lock(True)
        self._publish_prompt(
            f'故障：{reason}。已发送泵与滑台停止命令，流程已锁定。'
            '确认设备停止后检查故障；恢复前重新确认左/右物理端参考。'
        )
        self.get_logger().error(f'进入ERROR: {reason}')

    # ════════════════════════════════
    #  紧急中止
    # ════════════════════════════════
    def _abort_all(self, reason, publish=True):
        self._cancel_timer('_pump_maintenance_timer')
        self._cancel_timer('_pump_maintenance_stop_timer')
        self._pump_maintenance = None
        self._reference_exit_intent = None
        self._pending_reference_request = None
        self._stop_titration_requested = False
        self._reset_move_side = None
        bottles_on_tray = self._discard_calibration_session(reason)
        if publish and self._pending_stage_motion is not None:
            for t_attr in ('_post_wait_timer', '_post_wait_tick_timer', '_safety_timer', '_stage_timer', '_bottle_verify_timer', '_pump_heartbeat_timer', '_delayed_pump_timer'):
                self._cancel_timer(t_attr)
            self._reset_inspection_state()
            self._begin_stage_stop_drain(reason)
            return
        for t_attr in ('_post_wait_timer', '_post_wait_tick_timer', '_safety_timer', '_stage_timer', '_stage_stop_timer', '_bottle_verify_timer', '_pump_heartbeat_timer', '_delayed_pump_timer'):
            self._cancel_timer(t_attr)
        if publish:
            self._send_pump(False)
            self._pending_manual_stage_start = None
            self._manual_stage_session = None
            manual_stop = String(); manual_stop.data = json.dumps({'schema': 1, 'action': 'STOP'}, separators=(',', ':'))
            self._safe_publish(self.stage_manual_pub, manual_stop)
            self._send_stage_cmd(0)
        self._pending_manual_stage_start = None
        self._manual_stage_session = None
        self._pending_manual_ack = None
        self._next_side_after_move = None
        self._cycle_paused = False
        self._paused_resume = None
        self._reset_inspection_state()
        if publish:
            self._invalidate_stage_position(f'循环中止: {reason}')
            self.state = 'STOPPED_LOCKED'
            self._publish_state()
            self._send_pump(False)
            self._publish_stage_lock(True)
            if bottles_on_tray:
                self._publish_prompt('已中止并保持锁定，滑台参考已失效；托盘上可能仍装有瓶。请检查机构并重新确认物理端。')
            else:
                self._publish_prompt('已中止并保持锁定，滑台参考已失效；请将托盘移到标记的左/右物理端并重新确认。')
        else:
            self.state = 'IDLE'
        self.get_logger().warn(f'已中止, 原因: {reason}')

    def destroy_node(self):
        try:
            self._send_pump(False)
            manual_stop = String(); manual_stop.data = json.dumps({'schema': 1, 'action': 'STOP'}, separators=(',', ':'))
            self._safe_publish(self.stage_manual_pub, manual_stop)
            self._send_stage_cmd(0)
            self._publish_stage_lock(True)
        except Exception as e:
            self.get_logger().error(f'协调器退出安全命令失败: {e}')
        self._destroying = True
        try:
            self._abort_all('协调器节点退出', publish=False)
        except Exception as e:
            self.get_logger().error(f'协调器退出本地清理失败: {e}')
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = Coordinator()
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
