import rclpy
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, HistoryPolicy, QoSProfile, ReliabilityPolicy
from sensor_msgs.msg import Image
from std_msgs.msg import Bool, String
from cv_bridge import CvBridge
import cv2
import numpy as np
import json
from pathlib import Path

try:
    from .bottle_tracker import BottleTracker, BottleTrackerConfig
except ImportError:
    from bottle_tracker import BottleTracker, BottleTrackerConfig

try:
    from .figure_export import FigureEvidenceRecorder, default_capture_directory
except ImportError:
    from figure_export import FigureEvidenceRecorder, default_capture_directory


class ImageProcessor(Node):
    # 透明瓶模式：协调器不再消费瓶子轨迹，跟踪器保持关闭以节省算力。
    # 视觉唯一职责是固定针下观察区的碘液终点颜色检测（预检基线 + 滴定终点）：
    # I2/乙腈为供体溶剂电荷转移，稀溶液淡黄、浓溶液深褐；反应中碘滴
    # 入会瞬时局部发黄再褪回无色，只有持续淡黄才是终点。
    # 网格 z-score 剔除搅拌气泡/高光/搅拌子（doi:10.3390/app16094557 A2），
    # 再对保留格做色相门控 + 基线相对增长 + 持续确认。
    TRACKING_STATES = frozenset()
    SAMPLE_STATES = frozenset({
        'INSPECT_SAMPLE', 'MANUAL_INSPECT', 'TITRATING', 'MANUAL_TITRATING',
    })

    def __init__(self):
        super().__init__('image_processor')
        self._received_system_switch = False
        self._received_coordinator_state = False

        analysis_qos = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            durability=DurabilityPolicy.VOLATILE,
            history=HistoryPolicy.KEEP_LAST,
            depth=1,
        )
        self.image_sub = self.create_subscription(
            Image, '/camera/image_analysis', self.image_callback, analysis_qos,
        )
        self.coordinator_state_sub = self.create_subscription(String, '/coordinator/state', self.coordinator_state_callback, 10)
        self.coordinator_status_sub = self.create_subscription(
            String, '/coordinator/status', self.coordinator_status_callback, 10,
        )
        # /pump_cmd is treated as the coordinator's command/state hint only.
        # Image processing must never directly command the pump; it publishes
        # perception events and lets coordinator own actuator decisions.
        self.cmd_sub = self.create_subscription(Bool, '/pump_cmd', self.cmd_callback, 10)
        self.debug_pub = self.create_publisher(Image, '/camera/image_debug', 1)
        self.bottle_roi_pub = self.create_publisher(Bool, '/bottle/in_roi', 1)
        self.bottle_complete_pub = self.create_publisher(Bool, '/bottle/complete', 10)
        self.titrate_done_pub = self.create_publisher(Bool, '/titration/done', 10)
        self.vision_error_pub = self.create_publisher(String, '/titration/vision_error', 10)
        self.vision_heartbeat_pub = self.create_publisher(String, '/vision/heartbeat', 10)
        self.vision_observation_pub = self.create_publisher(String, '/vision/observation', 10)
        self.vision_status_pub = self.create_publisher(String, '/vision/status', 10)
        self.alignment_pub = self.create_publisher(String, '/vision/bottle_alignment', 10)
        self.bottle_tracks_pub = self.create_publisher(String, '/vision/bottle_tracks', 10)
        self.track_control_result_pub = self.create_publisher(String, '/vision/track_control_result', 10)
        self.track_control_sub = self.create_subscription(String, '/vision/track_control', self.track_control_callback, 10)
        self.stage_status_sub = self.create_subscription(String, '/conveyor/status', self.stage_status_callback, 10)
        self.switch_sub = self.create_subscription(Bool, '/system/switch', self.switch_callback, 10)
        self.bridge = CvBridge()

        # These thresholds are deliberately exposed as ROS parameters so the
        # chemical method/camera/lighting can be calibrated without editing code.
        self.declare_parameter('endpoint_relative_increase_pixels', 8000)
        self.declare_parameter('endpoint_relative_increase_fraction', 0.08)
        self.declare_parameter('endpoint_consecutive_frames', 10)
        self.declare_parameter('endpoint_persist_seconds', 1.0)
        self.declare_parameter('endpoint_min_titration_seconds', 2.0)
        self.declare_parameter('baseline_warmup_frames', 20)
        self.declare_parameter('baseline_safety_limit_pixels', 18000)
        self.declare_parameter('baseline_safety_limit_fraction', 0.35)
        self.declare_parameter('baseline_min_valid_frames', 6)
        self.declare_parameter('pre_titration_baseline_frames', 3)
        self.declare_parameter('bottle_complete_dark_pixels', 8000)
        self.declare_parameter('bottle_complete_dark_fraction', 0.14)
        self.declare_parameter('roi_center_x_offset', -90)
        self.declare_parameter('roi_center_y_offset', 128)
        self.declare_parameter('roi_radius', 200)
        self.declare_parameter('sample_min_dark_pixels', 1200)
        self.declare_parameter('sample_min_dark_fraction', 0.025)
        self.declare_parameter('sample_min_edge_pixels', 35)
        self.declare_parameter('enable_clear_sample_edge_fallback', False)
        self.declare_parameter('sample_min_clear_edge_pixels', 160)
        self.declare_parameter('sample_confirm_frames', 3)
        self.declare_parameter('sample_lost_frames', 6)
        self.declare_parameter('complete_confirm_frames', 3)
        self.declare_parameter('inspection_settle_seconds', 1.2)
        self.declare_parameter('reaction_roi_y1_ratio', 0.58)
        self.declare_parameter('reaction_roi_y2_ratio', 0.88)
        self.declare_parameter('reaction_roi_x_half_width', 90)
        self.declare_parameter('alignment_target_x_ratio', 0.5)
        self.declare_parameter('needle_target_x_px', -1.0)
        self.declare_parameter('alignment_record_id', '')
        self.declare_parameter('alignment_search_y1_ratio', 0.35)
        self.declare_parameter('alignment_search_y2_ratio', 0.95)
        self.declare_parameter('bottle_bottom_min_radius_px', 28)
        self.declare_parameter('bottle_bottom_max_radius_px', 90)
        self.declare_parameter('bottle_bottom_min_circularity', 0.68)
        self.declare_parameter('bottle_bottom_min_confidence', 0.58)
        self.declare_parameter('alignment_deadband_px', 8.0)
        self.declare_parameter('bottle_verify_min_confidence', 0.66)
        self.declare_parameter('bottle_verify_window_frames', 6)
        self.declare_parameter('bottle_verify_required_hits', 3)
        self.declare_parameter('bottle_scale_min_count', 2)
        self.declare_parameter('red_saturation_min', 25)
        self.declare_parameter('red_value_min', 20)
        self.declare_parameter('red_opponent_min', 15)
        self.declare_parameter('red_lab_a_min', 130)
        self.declare_parameter('red_lab_b_max', 185)
        self.declare_parameter('print_min_components', 3)
        self.declare_parameter('track_settle_frames', 4)
        self.declare_parameter('track_settle_jitter_px', 5.0)
        self.declare_parameter('debug_publish_fps', 2.0)

        # I2/乙腈终点：机器相机下持续淡黄约 H=20–32、S=16–30、V=145–170；
        # 过量后深褐约 H=8–16、S=40–140、V=115–150。无色透明底 S≈3–12，
        # 旧 sat_min=25 会漏掉现场淡黄。高光 V≥230 与搅拌气泡/白搅拌子
        # 按 Appl. Sci. 2026, 16, 4557 Algorithm A2 做格亮度 z-score 剔除。
        self.declare_parameter('endpoint_iodine_hue_max', 40)
        self.declare_parameter('endpoint_iodine_hue_wrap_min', 170)
        self.declare_parameter('endpoint_iodine_sat_min', 16)
        self.declare_parameter('endpoint_iodine_val_min', 40)
        self.declare_parameter('endpoint_dark_value_max', 60)
        self.declare_parameter('endpoint_glare_value_min', 230)
        self.declare_parameter('endpoint_zscore_thresh', 2.5)
        self.declare_parameter('endpoint_min_kept_cells_fraction', 0.25)
        self.declare_parameter('endpoint_grid_rows', 6)
        self.declare_parameter('endpoint_grid_cols', 6)
        self.declare_parameter('endpoint_grid_cell_fraction', 0.5)
        self.declare_parameter('endpoint_grid_min_cells_fraction', 0.45)
        self.ENDPOINT_IODINE_HUE_MAX = int(self.get_parameter('endpoint_iodine_hue_max').value)
        self.ENDPOINT_IODINE_HUE_WRAP_MIN = int(self.get_parameter('endpoint_iodine_hue_wrap_min').value)
        self.ENDPOINT_IODINE_SAT_MIN = int(self.get_parameter('endpoint_iodine_sat_min').value)
        self.ENDPOINT_IODINE_VAL_MIN = int(self.get_parameter('endpoint_iodine_val_min').value)
        self.ENDPOINT_DARK_VALUE_MAX = int(self.get_parameter('endpoint_dark_value_max').value)
        self.ENDPOINT_GLARE_VALUE_MIN = int(self.get_parameter('endpoint_glare_value_min').value)
        self.ENDPOINT_ZSCORE_THRESH = float(self.get_parameter('endpoint_zscore_thresh').value)
        self.ENDPOINT_MIN_KEPT_CELLS_FRACTION = float(self.get_parameter('endpoint_min_kept_cells_fraction').value)
        self.ENDPOINT_GRID_ROWS = max(1, int(self.get_parameter('endpoint_grid_rows').value))
        self.ENDPOINT_GRID_COLS = max(1, int(self.get_parameter('endpoint_grid_cols').value))
        self.ENDPOINT_GRID_CELL_FRACTION = float(self.get_parameter('endpoint_grid_cell_fraction').value)
        self.ENDPOINT_GRID_MIN_CELLS_FRACTION = float(self.get_parameter('endpoint_grid_min_cells_fraction').value)
        # 低明度兜底分量（高浓度碘液接近黑褐色）。
        self.lower_color = np.array([0, 0, 0])
        self.upper_color = np.array([180, 255, self.ENDPOINT_DARK_VALUE_MAX])
        self._last_endpoint_grid_fraction = 0.0
        self._last_consensus_is_iodine = False
        self._endpoint_hold_t = None

        # Endpoint detection parameters.
        self.ENDPOINT_RELATIVE_INCREASE_PIXELS = int(self.get_parameter('endpoint_relative_increase_pixels').value)
        self.ENDPOINT_RELATIVE_INCREASE_FRACTION = float(self.get_parameter('endpoint_relative_increase_fraction').value)
        self.ENDPOINT_CONSECUTIVE_FRAMES = int(self.get_parameter('endpoint_consecutive_frames').value)
        self.ENDPOINT_PERSIST_SECONDS = float(self.get_parameter('endpoint_persist_seconds').value)
        self.ENDPOINT_MIN_TITRATION_SECONDS = float(self.get_parameter('endpoint_min_titration_seconds').value)
        self.BASELINE_WARMUP_FRAMES = int(self.get_parameter('baseline_warmup_frames').value)
        self.BASELINE_SAFETY_LIMIT_PIXELS = int(self.get_parameter('baseline_safety_limit_pixels').value)
        self.BASELINE_SAFETY_LIMIT_FRACTION = float(self.get_parameter('baseline_safety_limit_fraction').value)
        self.BASELINE_MIN_VALID_FRAMES = int(self.get_parameter('baseline_min_valid_frames').value)
        self.PRE_TITRATION_BASELINE_FRAMES = int(self.get_parameter('pre_titration_baseline_frames').value)
        self.BOTTLE_COMPLETE_DARK_PIXELS = int(self.get_parameter('bottle_complete_dark_pixels').value)
        self.BOTTLE_COMPLETE_DARK_FRACTION = float(self.get_parameter('bottle_complete_dark_fraction').value)

        # 滴定分析ROI: 当前相机下向瓶身左移60px，中心相对画面中心(-90,+128)。
        # 分析ROI不改变网页标定准星或四孔坐标；实际液体覆盖需按起始液量核对。
        self.ROI_CENTER_X_OFFSET = int(self.get_parameter('roi_center_x_offset').value)
        self.ROI_CENTER_Y_OFFSET = int(self.get_parameter('roi_center_y_offset').value)
        self.ROI_RADIUS = int(self.get_parameter('roi_radius').value)
        # 固定孔位模式: 样品存在不再只依赖深色像素；透明/浅色样品用边缘/液面证据确认。
        self.SAMPLE_MIN_DARK_PIXELS = int(self.get_parameter('sample_min_dark_pixels').value)
        self.SAMPLE_MIN_DARK_FRACTION = float(self.get_parameter('sample_min_dark_fraction').value)
        self.SAMPLE_MIN_EDGE_PIXELS = int(self.get_parameter('sample_min_edge_pixels').value)
        # 透明样品检测不能只看边缘；空孔/托盘文字也有边缘。
        # 默认关闭边缘-only兜底，避免无瓶时误开泵。需要调透明样品时再小心开启。
        self.ENABLE_CLEAR_SAMPLE_EDGE_FALLBACK = bool(self.get_parameter('enable_clear_sample_edge_fallback').value)
        self.SAMPLE_MIN_CLEAR_EDGE_PIXELS = int(self.get_parameter('sample_min_clear_edge_pixels').value)
        self.SAMPLE_CONFIRM_FRAMES = int(self.get_parameter('sample_confirm_frames').value)
        self.SAMPLE_LOST_FRAMES = int(self.get_parameter('sample_lost_frames').value)
        self.COMPLETE_CONFIRM_FRAMES = int(self.get_parameter('complete_confirm_frames').value)
        self.INSPECTION_SETTLE_SECONDS = float(self.get_parameter('inspection_settle_seconds').value)
        self.REACTION_ROI_Y1_RATIO = float(self.get_parameter('reaction_roi_y1_ratio').value)
        self.REACTION_ROI_Y2_RATIO = float(self.get_parameter('reaction_roi_y2_ratio').value)
        self.REACTION_ROI_X_HALF_WIDTH = int(self.get_parameter('reaction_roi_x_half_width').value)
        self.ALIGNMENT_TARGET_X_RATIO = float(self.get_parameter('alignment_target_x_ratio').value)
        configured_target = float(self.get_parameter('needle_target_x_px').value)
        self.NEEDLE_TARGET_X_PX = configured_target if configured_target >= 0 else None
        self.ALIGNMENT_RECORD_ID = str(self.get_parameter('alignment_record_id').value)
        self.ALIGNMENT_SEARCH_Y1_RATIO = float(self.get_parameter('alignment_search_y1_ratio').value)
        self.ALIGNMENT_SEARCH_Y2_RATIO = float(self.get_parameter('alignment_search_y2_ratio').value)
        self.BOTTLE_BOTTOM_MIN_RADIUS_PX = int(self.get_parameter('bottle_bottom_min_radius_px').value)
        self.BOTTLE_BOTTOM_MAX_RADIUS_PX = int(self.get_parameter('bottle_bottom_max_radius_px').value)
        self.BOTTLE_BOTTOM_MIN_CIRCULARITY = float(self.get_parameter('bottle_bottom_min_circularity').value)
        self.BOTTLE_BOTTOM_MIN_CONFIDENCE = float(self.get_parameter('bottle_bottom_min_confidence').value)
        self.ALIGNMENT_DEADBAND_PX = float(self.get_parameter('alignment_deadband_px').value)
        tracker_config = BottleTrackerConfig(
            verify_min_confidence=float(self.get_parameter('bottle_verify_min_confidence').value),
            verify_window_frames=int(self.get_parameter('bottle_verify_window_frames').value),
            verify_required_hits=int(self.get_parameter('bottle_verify_required_hits').value),
            scale_min_count=int(self.get_parameter('bottle_scale_min_count').value),
            red_saturation_min=int(self.get_parameter('red_saturation_min').value),
            red_value_min=int(self.get_parameter('red_value_min').value),
            red_opponent_min=int(self.get_parameter('red_opponent_min').value),
            red_lab_a_min=int(self.get_parameter('red_lab_a_min').value),
            red_lab_b_max=int(self.get_parameter('red_lab_b_max').value),
            print_min_components=int(self.get_parameter('print_min_components').value),
            settle_frames=int(self.get_parameter('track_settle_frames').value),
            settle_center_jitter_px=float(self.get_parameter('track_settle_jitter_px').value),
        )
        self.bottle_tracker = BottleTracker(tracker_config)
        self.active_acquisition_id = ''
        self.locked_track_id = None
        self.pending_track_lock = None
        self.stage_busy = False
        self.tracker_snapshot = {'tracks': [], 'acquisition_id': ''}
        self.alignment_debug = {'detected': False, 'reason': 'inactive'}
        self.pre_titration_baseline_samples = []
        self.pre_titration_baseline_ready = False
        self._pre_baseline_already_colored = False

        self.baseline_pixel_count = None
        self.last_pixel_count = 0
        self.warmup_counter = 0
        self.baseline_samples = []
        self.success_frame_counter = 0
        self.bottle_present_counter = 0
        self.bottle_lost_counter = 0
        self.complete_present_counter = 0
        self.complete_lost_counter = 0
        self.bottle_in_roi = False
        self.bottle_complete = False
        self.endpoint_latched = False
        self.vision_error_latched = False
        self.titration_start_time = None
        self.bottle_debug = {
            'sample': False,
            'sample_raw': False,
            'sample_dark': False,
            'sample_clear': False,
            'sample_pixels': 0,
            'sample_fraction': 0.0,
            'sample_edges': 0,
        }

        self.pump_is_running = False
        self.stop_triggered = False
        self.system_active = False
        self.coordinator_state = 'IDLE'
        self.inspection_enter_time = None
        self.frame_seq = 0
        self.last_frame_time = None
        self._last_vision_heartbeat_time = 0.0
        self.VISION_HEARTBEAT_INTERVAL_S = 0.5
        self._last_processing_ms = 0.0
        self._vision_frame_times = []
        self._vision_callback_fps = 0.0
        self._last_source_age_ms = 0.0
        self.DEBUG_PUBLISH_FPS = max(0.1, float(self.get_parameter('debug_publish_fps').value))
        self._last_debug_publish_time = 0.0
        self.VISION_STALE_TIMEOUT_S = 2.5

        self.declare_parameter('figure_export_enabled', False)
        self.declare_parameter('figure_export_directory', default_capture_directory())
        self.declare_parameter('figure_export_queue_size', 32)
        self.declare_parameter('figure_export_max_frames', 18000)
        self.declare_parameter('figure_export_max_mb', 512)
        self.declare_parameter('figure_export_max_seconds', 600.0)
        self.declare_parameter('figure_export_min_free_mb', 512)
        self._figure_recorder = FigureEvidenceRecorder(
            str(self.get_parameter('figure_export_directory').value),
            queue_size=int(self.get_parameter('figure_export_queue_size').value),
            max_frames=int(self.get_parameter('figure_export_max_frames').value),
            max_bytes=int(self.get_parameter('figure_export_max_mb').value) * 1024 * 1024,
            max_seconds=float(self.get_parameter('figure_export_max_seconds').value),
            min_free_bytes=int(self.get_parameter('figure_export_min_free_mb').value) * 1024 * 1024,
        )
        self._figure_evidence = None
        self._figure_decision = None
        self._figure_last_status = None
        self.figure_export_status_pub = self.create_publisher(String, '/vision/figure_export/status', 10)
        self.figure_export_sub = self.create_subscription(
            Bool, '/vision/figure_export/enable', self.figure_export_callback, 10)
        self.figure_export_timer = self.create_timer(1.0, self._publish_figure_export_status)
        if bool(self.get_parameter('figure_export_enabled').value):
            self._start_figure_export()

        self.get_logger().info('Image Processor Started')

    def _figure_enabled(self):
        recorder = getattr(self, '_figure_recorder', None)
        return recorder is not None and recorder.accepting

    def _start_figure_export(self):
        prefixes = ('ENDPOINT_', 'BASELINE_', 'PRE_TITRATION_BASELINE_', 'ROI_',
                    'REACTION_ROI_', 'COMPLETE_CONFIRM_', 'INSPECTION_SETTLE_')
        parameters = {key.lower(): value for key, value in vars(self).items()
                      if key.startswith(prefixes) and isinstance(value, (bool, int, float))}
        started = self._figure_recorder.start({
            'parameters': parameters,
            'source_topic': '/camera/image_analysis',
            'source_paths': [str(Path(__file__).resolve()), str(Path(__file__).with_name('figure_export.py').resolve())],
            'source_stamp_definition': 'ROS Image.header.stamp, assigned by the camera publisher; not a hardware exposure timestamp',
            'crop_convention': 'xyxy coordinates with exclusive x2/y2; grid bounds are y1,y2,x1,x2',
            'processing': {'gaussian_kernel': [5, 5], 'morphological_open_kernel': [5, 5],
                           'f_denominator': 'complete reaction ROI area',
                           'C_domain': 'all original R pixels retained by K'},
            'state_at_start': self.coordinator_state,
            'baseline_at_start': {'pre_samples': list(self.pre_titration_baseline_samples),
                                  'P0': self.baseline_pixel_count,
                                  'pump_command_running': bool(self.pump_is_running)},
        })
        if not started:
            self.get_logger().warn('图像导出仍在收尾，请等 CLOSED 后重新启用')

    def figure_export_callback(self, msg):
        if msg.data:
            self._start_figure_export()
        else:
            self._figure_recorder.stop()
        self._publish_figure_export_status()

    def _publish_figure_export_status(self):
        status = self._figure_recorder.status()
        encoded = json.dumps(status, ensure_ascii=False, separators=(',', ':'))
        message = String(); message.data = encoded
        self.figure_export_status_pub.publish(message)
        semantic = (status['state'], status.get('session'), status.get('error'),
                    status.get('dropped_frames', 0), status.get('dropped_events', 0))
        if semantic != self._figure_last_status:
            self._figure_last_status = semantic
            self.get_logger().info('FIGURE_EXPORT ' + encoded)

    def _figure_event(self, event, **values):
        if not self._figure_enabled():
            return
        try:
            self._figure_recorder.submit_event({
                'event': event, 'observed_ros_time_ns': self.get_clock().now().nanoseconds,
                'last_processed_frame': self.frame_seq,
                'source_stamp_ns': int(getattr(self, '_current_source_stamp_ns', 0)),
                'coordinator_state': self.coordinator_state, **values,
            })
        except Exception as exc:
            self._figure_recorder.fail('event_export_error: ' + str(exc))

    def _export_figure_frame(self, image, roi, bounds, stamp_ns, preview_only=False,
                             baseline_counts_before=(0, 0), endpoint_before=False):
        if not self._figure_enabled():
            return
        try:
            evidence = self._figure_evidence if not preview_only else None
            if evidence is None:
                evidence = self._compute_endpoint_evidence(roi)
            reaction, mask_m, mask_k, mask_u, kept_boxes, q, consensus = evidence
            x1, y1, _, _ = bounds
            rh, rw = reaction.shape[:2]
            ox = max(0, roi.shape[1] // 2 - min(self.REACTION_ROI_X_HALF_WIDTH, max(1, roi.shape[1] // 2 - 1)))
            oy = max(0, min(roi.shape[0] - 1, int(roi.shape[0] * self.REACTION_ROI_Y1_RATIO)))
            baseline = self.baseline_pixel_count if not preview_only else None
            metadata = {
                'source_stamp_ns': int(stamp_ns), 'processed_ros_time_ns': self.get_clock().now().nanoseconds,
                'processed_frame': None if preview_only else self.frame_seq,
                'source_width': int(image.shape[1]), 'source_height': int(image.shape[0]),
                'coordinator_state': self.coordinator_state, 'system_active': bool(self.system_active),
                'pump_command_running': bool(self.pump_is_running),
                'purpose': 'preview_only' if preview_only else 'live_processing',
                'outer_roi_xyxy': list(bounds), 'reaction_roi_xyxy': [x1 + ox, y1 + oy, x1 + ox + rw, y1 + oy + rh],
                'reaction_area': rh * rw, 'P': int(cv2.countNonZero(mask_u)),
                'f': cv2.countNonZero(mask_u) / float(rh * rw), 'q': q, 'C': bool(consensus),
                'grid_cells_y1y2x1x2': [list(b) for b in self._iter_grid_cells(reaction)],
                'kept_cells': len(kept_boxes),
                'baseline_P0': baseline, 'baseline_f0': None if baseline is None else baseline / float(rh * rw),
                'pre_baseline_samples': [] if preview_only else list(self.pre_titration_baseline_samples),
                'pre_baseline_ready': not preview_only and bool(self.pre_titration_baseline_ready),
                'pre_baseline_P0': (int(np.median(self.pre_titration_baseline_samples))
                                    if not preview_only and self.pre_titration_baseline_ready
                                    and self.pre_titration_baseline_samples else None),
                'baseline_samples': [] if preview_only else list(self.baseline_samples),
                'pre_baseline_sample_added': not preview_only and len(self.pre_titration_baseline_samples) > baseline_counts_before[0],
                'baseline_sample_added': not preview_only and len(self.baseline_samples) > baseline_counts_before[1],
                'decision': None if preview_only else self._figure_decision,
                'endpoint_latched': False if preview_only else bool(self.endpoint_latched),
                'endpoint_emitted_this_frame': not preview_only and bool(self.endpoint_latched) and not endpoint_before,
            }
            self._figure_recorder.submit_frame({'R': reaction, 'M': mask_m, 'K': mask_k, 'U': mask_u}, metadata, image)
        except Exception as exc:
            # Recording failure must never turn into an actuator/vision command.
            self._figure_recorder.fail('frame_export_error: ' + str(exc))
            self.get_logger().error('FIGURE_EXPORT ' + str(exc))

    def _export_inactive_preview(self, msg):
        try:
            image = self.bridge.imgmsg_to_cv2(msg, 'bgr8')
            h, w = image.shape[:2]
            cx = min(w - 1, max(0, w // 2 + self.ROI_CENTER_X_OFFSET))
            cy = min(h - 1, max(0, h // 2 + self.ROI_CENTER_Y_OFFSET))
            r = self.ROI_RADIUS
            bounds = (max(0, cx-r), max(0, cy-r), min(w, cx+r), min(h, cy+r))
            x1, y1, x2, y2 = bounds
            stamp = int(msg.header.stamp.sec) * 1000000000 + int(msg.header.stamp.nanosec)
            self._export_figure_frame(image, image[y1:y2, x1:x2], bounds, stamp, preview_only=True)
        except Exception as exc:
            self._figure_recorder.fail('preview_export_error: ' + str(exc))

    def destroy_node(self):
        recorder = getattr(self, '_figure_recorder', None)
        if recorder is not None and not recorder.close(5.0):
            self.get_logger().warn('FIGURE_EXPORT shutdown timeout; manifest remains incomplete')
        return super().destroy_node()

    def _publish_track_control_result(self, request, status, reason):
        message = String()
        message.data = json.dumps({
            'schema': 1,
            'action': 'LOCK',
            'request_id': str(request.get('request_id', '')),
            'acquisition_id': str(request.get('acquisition_id', '')),
            'track_id': int(request.get('track_id', -1)),
            'status': str(status),
            'reason': str(reason),
            'frame': int(getattr(self, 'frame_seq', 0)),
            'stamp_ns': int(getattr(self, '_current_source_stamp_ns', 0)),
        }, ensure_ascii=False, separators=(',', ':'))
        self.track_control_result_pub.publish(message)

    def _resolve_pending_track_lock(self):
        request = self.pending_track_lock
        if not request:
            return None
        if request.get('acquisition_id') != self.active_acquisition_id:
            self.pending_track_lock = None
            return (request, 'REJECTED', 'acquisition_mismatch')
        requested_id = int(request.get('track_id', -1))
        track = next((item for item in self.tracker_snapshot.get('tracks', [])
                      if int(item.get('track_id', -1)) == requested_id), None)
        if track is None:
            self.pending_track_lock = None
            return (request, 'REJECTED', 'track_not_found')
        if not (
            track.get('verified') and track.get('settled')
            and track.get('status') == 'STABLE'
            and int(track.get('missed_frames', 0)) == 0
        ):
            self.pending_track_lock = None
            return (request, 'REJECTED', 'track_not_fresh_and_stable')
        if not self.bottle_tracker.lock_track(request['acquisition_id'], requested_id):
            self.pending_track_lock = None
            return (request, 'REJECTED', 'tracker_lock_rejected')
        self.locked_track_id = requested_id
        self.tracker_snapshot['active_track_id'] = requested_id
        for item in self.tracker_snapshot.get('tracks', []):
            item['locked'] = int(item.get('track_id', -1)) == requested_id
        self.pending_track_lock = None
        return (request, 'LOCKED', 'verified_settled_on_source_frame')

    def track_control_callback(self, msg):
        try:
            data = json.loads(str(msg.data))
        except ValueError:
            return
        if not isinstance(data, dict) or data.get('schema') != 1:
            return
        action = str(data.get('action', '')).upper()
        acquisition_id = str(data.get('acquisition_id', ''))
        if action == 'RESET':
            self.active_acquisition_id = acquisition_id
            self.locked_track_id = None
            self.pending_track_lock = None
            mode = str(data.get('tracking_mode', 'NORMAL')).upper()
            self.bottle_tracker.reset(acquisition_id, None, mode)
        elif action == 'LOCK':
            request_id = str(data.get('request_id', '')).strip()
            try:
                track_id = int(data.get('track_id'))
            except (TypeError, ValueError):
                return
            if request_id:
                request = {
                    'request_id': request_id,
                    'acquisition_id': acquisition_id,
                    'track_id': track_id,
                }
                if acquisition_id != self.active_acquisition_id:
                    self._publish_track_control_result(request, 'REJECTED', 'acquisition_mismatch')
                    return
                self.pending_track_lock = request
            elif self.bottle_tracker.lock_track(acquisition_id, track_id):
                # Legacy best-effort path; coordinator always uses correlated requests.
                self.active_acquisition_id = acquisition_id
                self.locked_track_id = track_id
        elif action == 'RELEASE':
            self.pending_track_lock = None
            self.bottle_tracker.release_track()
            self.locked_track_id = None
        elif action == 'CONFIGURE_ALIGNMENT':
            try:
                target_x = float(data.get('needle_target_x_px'))
            except (TypeError, ValueError):
                return
            if not np.isfinite(target_x) or target_x < 0:
                return
            self.NEEDLE_TARGET_X_PX = target_x
            self.ALIGNMENT_RECORD_ID = str(data.get('record_id', ''))

    def stage_status_callback(self, msg):
        try:
            data = json.loads(str(msg.data))
        except ValueError:
            return
        if isinstance(data, dict) and data.get('schema') == 1:
            self.stage_busy = bool(data.get('busy', False))

    def coordinator_status_callback(self, msg):
        """Bootstrap a replacement node from stopped, non-cycle status only.

        The switch/state topics are volatile and may have been sent before this
        node started. Once a direct message or initial snapshot is received, do
        not let later status snapshots overwrite newer transition messages.
        A restart during a running cycle remains subject to the vision watchdog.
        """
        if self._received_system_switch and self._received_coordinator_state:
            return
        try:
            data = json.loads(msg.data)
        except (TypeError, ValueError):
            return
        if (not isinstance(data, dict) or type(data.get('system_active')) is not bool
                or not isinstance(data.get('state'), str) or not data['state'].strip()
                or data.get('cycle_running') is not False
                or data.get('pump_feedback') is not False
                or data['state'] in self.SAMPLE_STATES):
            return
        if not self._received_coordinator_state:
            state = String(); state.data = data['state']
            self.coordinator_state_callback(state)
        if not self._received_system_switch:
            switch = Bool(); switch.data = data['system_active']
            self.switch_callback(switch)

    def switch_callback(self, msg):
        self._received_system_switch = True
        self._figure_event('system_switch_observed', value=bool(msg.data))
        self.system_active = msg.data
        if not self.system_active:
            self.pending_track_lock = None
            self._reset_titration_tracking()
            self.bottle_in_roi = False
            self.bottle_complete = False
            # 不在系统关闭时发布 false 作为视觉观测；协调器只应依据真实帧判断样品/终点。
            self.get_logger().info('System Sleep')
        else:
            self.get_logger().info('System Wakeup')

    def coordinator_state_callback(self, msg):
        self._received_coordinator_state = True
        state = str(msg.data).strip()
        previous_state = self.coordinator_state
        if state != previous_state:
            self._figure_event('coordinator_state_observed', previous=previous_state, next=state)
        self.coordinator_state = state
        if state != previous_state and state in self.SAMPLE_STATES:
            self.bottle_present_counter = 0
            self.bottle_lost_counter = 0
            self.complete_present_counter = 0
            self.complete_lost_counter = 0
            self.bottle_in_roi = False
            self.bottle_complete = False
            if state in ('INSPECT_SAMPLE', 'MANUAL_INSPECT'):
                self._reset_pre_titration_baseline()
                self.inspection_enter_time = self.get_clock().now()
            # 这里只重置内部状态，不发布 false；false 必须来自下一帧真实图像，
            # 否则 coordinator 会把“清零”误判成“空瓶/未完成”的观测。
        if state not in self.SAMPLE_STATES:
            self.bottle_in_roi = False
            self.bottle_complete = False
            self.inspection_enter_time = None
            self._reset_pre_titration_baseline()
            self._reset_titration_tracking()

    def cmd_callback(self, msg):
        self._figure_event('pump_command_observed', topic='/pump_cmd', value=bool(msg.data))
        if not self.system_active:
            return
        if msg.data is True:
            if self.coordinator_state not in ('TITRATING', 'MANUAL_TITRATING'):
                if self.coordinator_state not in ('PUMP_FORWARD', 'PUMP_TITRATE_TEST'):
                    self.get_logger().warn(f'忽略非滴定状态 pump_cmd=True: state={self.coordinator_state}')
                return
            if not self.pre_titration_baseline_ready:
                self._publish_vision_error('pre_titration_baseline_not_ready')
                return
            already_running = self.pump_is_running
            self.pump_is_running = True
            self.stop_triggered = False
            if not already_running:
                self._reset_endpoint_tracking()
                if self.pre_titration_baseline_samples:
                    self.baseline_pixel_count = int(np.median(np.array(self.pre_titration_baseline_samples, dtype=np.int32)))
                    self.warmup_counter = len(self.pre_titration_baseline_samples)
                    self.baseline_samples = list(self.pre_titration_baseline_samples)
                self.titration_start_time = self.get_clock().now()
                self.get_logger().info('Pump Start - using pre-titration vision baseline')
        else:
            self.pump_is_running = False
            self.stop_triggered = self.endpoint_latched or self.vision_error_latched
            self.get_logger().info('Pump Stop')

    def _reset_endpoint_tracking(self):
        self.warmup_counter = 0
        self.baseline_samples = []
        self.baseline_pixel_count = None
        self.last_pixel_count = 0
        self.success_frame_counter = 0
        self.endpoint_latched = False
        self._endpoint_hold_t = None
        self._last_consensus_is_iodine = False
        self._last_endpoint_grid_fraction = 0.0
        self.vision_error_latched = False

    def _reset_pre_titration_baseline(self):
        self.pre_titration_baseline_samples = []
        self.pre_titration_baseline_ready = False
        self._pre_baseline_already_colored = False

    def _sample_pre_titration_baseline(self, roi_frame):
        if self.pre_titration_baseline_ready or self._pre_baseline_already_colored:
            return
        pixel_count = self._endpoint_pixel_count(roi_frame)
        reaction_area = self._reaction_roi_area(roi_frame)
        self.pre_titration_baseline_samples.append(pixel_count)
        if len(self.pre_titration_baseline_samples) < self.PRE_TITRATION_BASELINE_FRAMES:
            self._publish_vision_status(
                f'PRE_BASELINE_{len(self.pre_titration_baseline_samples)}/{self.PRE_TITRATION_BASELINE_FRAMES}'
            )
            return
        baseline = int(np.median(np.array(self.pre_titration_baseline_samples, dtype=np.int32)))
        baseline_fraction = baseline / float(reaction_area)
        if baseline > self.BASELINE_SAFETY_LIMIT_PIXELS or baseline_fraction > self.BASELINE_SAFETY_LIMIT_FRACTION:
            # 预检见到底色已是碘色：这是“已经到终点/刚滴过”，不是相机故障。
            # 发 vision_error 会让协调器进 ERROR 并撤销滑台参考。
            self._pre_baseline_already_colored = True
            self.pre_titration_baseline_ready = False
            self._publish_bottle_complete(True)
            self._publish_vision_status(
                f'PRE_BASELINE_ALREADY_COLORED pixels={baseline} fraction={baseline_fraction:.3f}'
            )
            self.get_logger().info(
                f'Pre-titration baseline already iodine-colored: pixels={baseline}, '
                f'fraction={baseline_fraction:.3f}; treat as endpoint and skip'
            )
            return
        self.pre_titration_baseline_ready = True
        self._publish_vision_status(f'PRE_BASELINE_READY pixels={baseline} fraction={baseline_fraction:.3f}')
        self.get_logger().info(f'Pre-titration baseline ready: pixels={baseline}, fraction={baseline_fraction:.3f}')

    def _reset_titration_tracking(self):
        self.pump_is_running = False
        self.stop_triggered = False
        self.titration_start_time = None
        self._reset_endpoint_tracking()
        self._reset_pre_titration_baseline()

    def _publish_bottle_roi(self, present):
        changed = (self.bottle_in_roi != present)
        self.bottle_in_roi = present
        msg = Bool()
        msg.data = bool(present)
        self.bottle_roi_pub.publish(msg)
        if changed:
            self.get_logger().info(f'Sample liquid in titration ROI = {present}')

    def _publish_bottle_complete(self, complete):
        changed = (self.bottle_complete != complete)
        self.bottle_complete = complete
        msg = Bool()
        msg.data = bool(complete)
        self.bottle_complete_pub.publish(msg)
        if changed:
            self.get_logger().info(f'Bottle complete = {complete}')

    def _publish_vision_error(self, reason):
        if self.vision_error_latched:
            return
        self.vision_error_latched = True
        msg = String()
        msg.data = str(reason)
        self.vision_error_pub.publish(msg)
        self.get_logger().error(f'Vision error: {reason}')

    def _publish_titration_done_once(self):
        if self.endpoint_latched:
            return
        if self.coordinator_state not in ('TITRATING', 'MANUAL_TITRATING'):
            self.get_logger().warn(f'忽略非滴定状态终点发布: state={self.coordinator_state}')
            return
        self.endpoint_latched = True
        done_msg = Bool()
        done_msg.data = True
        self.titrate_done_pub.publish(done_msg)
        self._figure_event('endpoint_published', topic='/titration/done', value=True)
        self.get_logger().warn('Endpoint Reached -> publish /titration/done=True')

    def _publish_vision_heartbeat(self, now=None):
        if now is None:
            now = self.get_clock().now().nanoseconds / 1e9
        if now - self._last_vision_heartbeat_time < self.VISION_HEARTBEAT_INTERVAL_S:
            return
        self._last_vision_heartbeat_time = now
        msg = String()
        msg.data = (
            f'frame={self.frame_seq} state={self.coordinator_state} '
            f'tracking={1 if self.coordinator_state in self.TRACKING_STATES else 0} '
            f'processing_ms={self._last_processing_ms:.1f} '
            f'callback_fps={self._vision_callback_fps:.1f} '
            f'source_age_ms={self._last_source_age_ms:.1f}'
        )
        self.vision_heartbeat_pub.publish(msg)

    def _publish_bottle_tracks(self, snapshot):
        payload = {
            'schema': 1,
            'frame': self.frame_seq,
            'stamp_ns': int(getattr(self, '_current_source_stamp_ns', 0)),
            'width': int(getattr(self, '_current_source_width', 0)),
            'height': int(getattr(self, '_current_source_height', 0)),
            'coordinator_state': self.coordinator_state,
            **snapshot,
        }
        msg = String(); msg.data = json.dumps(payload, ensure_ascii=False, separators=(',', ':'))
        self.bottle_tracks_pub.publish(msg)

    def _locked_track(self, require_stable=False):
        for track in self.tracker_snapshot.get('tracks', []):
            if track.get('track_id') == self.locked_track_id:
                if require_stable and not (
                    track.get('verified')
                    and (track.get('settled') or track.get('stable_frames', 0) >= 1)
                    and track.get('status') in ('STABLE', 'VERIFIED')
                    and int(track.get('missed_frames', 0)) <= 3
                ):
                    return None
                return track
        return None

    def _publish_vision_observation(self, complete_pixels):
        msg = String()
        dbg = self.bottle_debug
        source_stamp_ns = int(getattr(self, '_current_source_stamp_ns', 0))
        source_width = int(getattr(self, '_current_source_width', 0))
        source_height = int(getattr(self, '_current_source_height', 0))
        roi_x1 = int(getattr(self, '_current_roi_x1', 0))
        roi_y1 = int(getattr(self, '_current_roi_y1', 0))
        roi_x2 = int(getattr(self, '_current_roi_x2', 0))
        roi_y2 = int(getattr(self, '_current_roi_y2', 0))
        reaction_x1 = int(getattr(self, '_current_reaction_x1', 0))
        reaction_y1 = int(getattr(self, '_current_reaction_y1', 0))
        reaction_x2 = int(getattr(self, '_current_reaction_x2', 0))
        reaction_y2 = int(getattr(self, '_current_reaction_y2', 0))
        # 透明瓶模式：观测来自固定针下ROI，verified/settled固定为1表示观测有效。
        msg.data = (
            f'schema=1 frame={self.frame_seq} stamp_ns={source_stamp_ns} '
            f'width={source_width} height={source_height} state={self.coordinator_state} '
            f'acquisition_id=fixed_roi track_id=-1 '
            f'verified=1 settled=1 '
            f'roi_x1={roi_x1} roi_y1={roi_y1} roi_x2={roi_x2} roi_y2={roi_y2} '
            f'reaction_x1={reaction_x1} reaction_y1={reaction_y1} '
            f'reaction_x2={reaction_x2} reaction_y2={reaction_y2} '
            f'sample={int(self.bottle_in_roi)} sample_raw={int(dbg.get("sample_raw", dbg["sample"]))} '
            f'sample_dark={int(dbg.get("sample_dark", False))} sample_clear={int(dbg.get("sample_clear", False))} '
            f'complete={int(self.bottle_complete)} baseline_ready={int(self.pre_titration_baseline_ready)} '
            f'sample_pixels={dbg["sample_pixels"]} sample_fraction={dbg["sample_fraction"]:.4f} '
            f'edges={dbg["sample_edges"]} complete_pixels={int(complete_pixels)}'
        )
        self.vision_observation_pub.publish(msg)

    def _publish_vision_status(self, status):
        msg = String()
        msg.data = f'{status} frame={self.frame_seq} state={self.coordinator_state}'
        self.vision_status_pub.publish(msg)

    def _reaction_roi(self, roi_frame):
        """只取瓶底附近的液体观察区, 避免整瓶身/托盘阴影影响终点颜色判断。"""
        roi_h, roi_w = roi_frame.shape[:2]
        cx = roi_w // 2
        half_w = min(self.REACTION_ROI_X_HALF_WIDTH, max(1, roi_w // 2 - 1))
        x1 = max(0, cx - half_w)
        x2 = min(roi_w, cx + half_w + 1)
        y1 = max(0, min(roi_h - 1, int(roi_h * self.REACTION_ROI_Y1_RATIO)))
        y2 = max(y1 + 1, min(roi_h, int(roi_h * self.REACTION_ROI_Y2_RATIO)))
        return roi_frame[y1:y2, x1:x2]

    def _endpoint_mask(self, reaction_frame):
        """I2/乙腈终点掩码：持续淡黄 + 琥珀/深褐 ∪ 低明度深色。

        现场淡黄饱和度只有约 16–30，必须低于旧门限；液面高光 V≥230
        单独剔除，避免白斑被算进碘色。"""
        blurred = cv2.GaussianBlur(reaction_frame, (5, 5), 0)
        hsv_image = cv2.cvtColor(blurred, cv2.COLOR_BGR2HSV)
        iodine_mask = cv2.inRange(
            hsv_image,
            np.array([0, self.ENDPOINT_IODINE_SAT_MIN, self.ENDPOINT_IODINE_VAL_MIN]),
            np.array([self.ENDPOINT_IODINE_HUE_MAX, 255, self.ENDPOINT_GLARE_VALUE_MIN - 1]),
        )
        wrap_mask = cv2.inRange(
            hsv_image,
            np.array([self.ENDPOINT_IODINE_HUE_WRAP_MIN, self.ENDPOINT_IODINE_SAT_MIN, self.ENDPOINT_IODINE_VAL_MIN]),
            np.array([180, 255, self.ENDPOINT_GLARE_VALUE_MIN - 1]),
        )
        dark_mask = cv2.inRange(hsv_image, self.lower_color, self.upper_color)
        mask = cv2.bitwise_or(cv2.bitwise_or(iodine_mask, wrap_mask), dark_mask)
        kernel = np.ones((5, 5), np.uint8)
        return cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)

    def _iter_grid_cells(self, frame):
        rows, cols = self.ENDPOINT_GRID_ROWS, self.ENDPOINT_GRID_COLS
        h, w = frame.shape[:2]
        if h < rows or w < cols:
            yield 0, 0, h, 0, w
            return
        cell_h, cell_w = h // rows, w // cols
        for row in range(rows):
            for col in range(cols):
                y1 = row * cell_h
                y2 = (row + 1) * cell_h if row < rows - 1 else h
                x1 = col * cell_w
                x2 = (col + 1) * cell_w if col < cols - 1 else w
                yield y1, y2, x1, x2

    def _cell_luminance(self, bgr_cell):
        """Rec. 709 亮度，与 Appl. Sci. 2026, 16, 4557 Algorithm A2 一致。"""
        if bgr_cell.size == 0:
            return 0.0
        mean_bgr = bgr_cell.reshape(-1, 3).mean(axis=0)
        blue, green, red = (float(v) for v in mean_bgr)
        return 0.2126 * red + 0.7152 * green + 0.0722 * blue

    def _zscore_keep(self, values):
        arr = np.asarray(values, dtype=np.float64)
        if arr.size == 0:
            return np.zeros(0, dtype=bool)
        std = float(arr.std())
        if std < 1e-6:
            return np.ones(arr.size, dtype=bool)
        z = np.abs((arr - arr.mean()) / std)
        return z <= self.ENDPOINT_ZSCORE_THRESH

    def _hsv_is_iodine(self, hue, sat, val):
        if val <= self.ENDPOINT_DARK_VALUE_MAX:
            return True
        if sat < self.ENDPOINT_IODINE_SAT_MIN or val < self.ENDPOINT_IODINE_VAL_MIN:
            return False
        if val >= self.ENDPOINT_GLARE_VALUE_MIN:
            return False
        return hue <= self.ENDPOINT_IODINE_HUE_MAX or hue >= self.ENDPOINT_IODINE_HUE_WRAP_MIN

    def _kept_cell_mask(self, reaction_frame):
        """Algorithm A2：按格亮度 z-score 丢掉气泡、高光、白搅拌子等离群格。"""
        cells = list(self._iter_grid_cells(reaction_frame))
        luminances = [
            self._cell_luminance(reaction_frame[y1:y2, x1:x2])
            for y1, y2, x1, x2 in cells
        ]
        keep = self._zscore_keep(luminances)
        mask = np.zeros(reaction_frame.shape[:2], dtype=np.uint8)
        kept_boxes = []
        for flag, (y1, y2, x1, x2) in zip(keep, cells):
            if not flag:
                continue
            mask[y1:y2, x1:x2] = 255
            kept_boxes.append((y1, y2, x1, x2))
        return mask, kept_boxes

    def _grid_positive_fraction(self, color_mask, kept_boxes):
        """在 z-score 保留格上统计碘色正格占比；局部瞬时发黄只能点亮少数格。"""
        if not kept_boxes:
            return 0.0
        min_kept = max(1, int(np.ceil(
            self.ENDPOINT_GRID_ROWS * self.ENDPOINT_GRID_COLS * self.ENDPOINT_MIN_KEPT_CELLS_FRACTION
        )))
        if len(kept_boxes) < min_kept:
            return 0.0
        positive = 0
        for y1, y2, x1, x2 in kept_boxes:
            cell = color_mask[y1:y2, x1:x2]
            area = max(1, (y2 - y1) * (x2 - x1))
            if cv2.countNonZero(cell) / float(area) >= self.ENDPOINT_GRID_CELL_FRACTION:
                positive += 1
        return positive / float(len(kept_boxes))

    def _consensus_is_iodine(self, reaction_frame, kept_mask):
        """保留像素的平均色：无色透明底不会落到碘色，持续淡黄/深褐会。"""
        pixels = reaction_frame[kept_mask > 0]
        if pixels.size == 0:
            return False
        mean_bgr = pixels.reshape(-1, 3).mean(axis=0).reshape(1, 1, 3).astype(np.uint8)
        hue, sat, val = cv2.cvtColor(mean_bgr, cv2.COLOR_BGR2HSV)[0, 0]
        return self._hsv_is_iodine(int(hue), int(sat), int(val))

    def _compute_endpoint_evidence(self, roi_frame):
        """One implementation for detection and explicitly labelled preview exports."""
        reaction_frame = self._reaction_roi(roi_frame)
        color_mask = self._endpoint_mask(reaction_frame)
        kept_mask, kept_boxes = self._kept_cell_mask(reaction_frame)
        usable = cv2.bitwise_and(color_mask, kept_mask)
        grid_fraction = self._grid_positive_fraction(color_mask, kept_boxes)
        consensus = self._consensus_is_iodine(reaction_frame, kept_mask)
        return reaction_frame, color_mask, kept_mask, usable, kept_boxes, grid_fraction, consensus

    def _endpoint_pixel_count(self, roi_frame):
        evidence = self._compute_endpoint_evidence(roi_frame)
        _, _, _, usable, _, grid_fraction, consensus = evidence
        self._last_endpoint_grid_fraction = grid_fraction
        self._last_consensus_is_iodine = consensus
        if self._figure_enabled():
            self._figure_evidence = evidence
        return cv2.countNonZero(usable)

    def _reaction_roi_area(self, roi_frame):
        reaction_frame = self._reaction_roi(roi_frame)
        rh, rw = reaction_frame.shape[:2]
        return max(1, rh * rw)

    def _detect_bottle_complete(self, roi_frame):
        """不开泵预判: 只在瓶底已到中心时, 判断观察区是否已呈现碘液终点颜色。"""
        pixel_count = self._endpoint_pixel_count(roi_frame)
        dark_fraction = pixel_count / float(self._reaction_roi_area(roi_frame))
        if self._pre_baseline_already_colored:
            self._publish_bottle_complete(True)
            return pixel_count

        complete_now = (
            pixel_count >= self.BOTTLE_COMPLETE_DARK_PIXELS
            or dark_fraction >= self.BOTTLE_COMPLETE_DARK_FRACTION
        ) and self._last_endpoint_grid_fraction >= self.ENDPOINT_GRID_MIN_CELLS_FRACTION and self._last_consensus_is_iodine

        if complete_now:
            self.complete_present_counter += 1
            self.complete_lost_counter = 0
        else:
            self.complete_lost_counter += 1
            self.complete_present_counter = 0

        if self.complete_present_counter >= self.COMPLETE_CONFIRM_FRAMES:
            self._publish_bottle_complete(True)
        elif self.complete_lost_counter >= self.COMPLETE_CONFIRM_FRAMES:
            self._publish_bottle_complete(False)

        return pixel_count

    def _detect_sample_liquid_in_roi(self, roi_frame):
        """只判断滴定观察区内是否有样品液体；孔位/空洞本身不能触发滴定。"""
        reaction_frame = self._reaction_roi(roi_frame)
        gray = cv2.cvtColor(reaction_frame, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        edges = cv2.Canny(blurred, 50, 150)
        edge_pixels = cv2.countNonZero(edges)

        hsv_image = cv2.cvtColor(cv2.GaussianBlur(reaction_frame, (5, 5), 0), cv2.COLOR_BGR2HSV)
        dark_mask = cv2.inRange(hsv_image, self.lower_color, self.upper_color)
        kernel = np.ones((5, 5), np.uint8)
        dark_mask = cv2.morphologyEx(dark_mask, cv2.MORPH_OPEN, kernel)
        sample_pixels = cv2.countNonZero(dark_mask)
        sample_fraction = sample_pixels / float(self._reaction_roi_area(roi_frame))

        dark_sample_now = (
            sample_pixels >= self.SAMPLE_MIN_DARK_PIXELS
            and sample_fraction >= self.SAMPLE_MIN_DARK_FRACTION
            and edge_pixels >= self.SAMPLE_MIN_EDGE_PIXELS
        )
        clear_sample_now = (
            self.ENABLE_CLEAR_SAMPLE_EDGE_FALLBACK
            and edge_pixels >= self.SAMPLE_MIN_CLEAR_EDGE_PIXELS
        )
        sample_now = dark_sample_now or clear_sample_now

        self.bottle_debug = {
            'sample': bool(sample_now),
            'sample_raw': bool(sample_now),
            'sample_dark': bool(dark_sample_now),
            'sample_clear': bool(clear_sample_now),
            'sample_pixels': int(sample_pixels),
            'sample_fraction': float(sample_fraction),
            'sample_edges': int(edge_pixels),
        }

        if sample_now:
            self.bottle_present_counter += 1
            self.bottle_lost_counter = 0
        else:
            self.bottle_lost_counter += 1
            self.bottle_present_counter = 0

        if self.bottle_present_counter >= self.SAMPLE_CONFIRM_FRAMES:
            self._publish_bottle_roi(True)
        elif self.bottle_lost_counter >= self.SAMPLE_LOST_FRAMES:
            self._publish_bottle_roi(False)

        return sample_pixels, edge_pixels

    def _elapsed_titration_seconds(self):
        if self.titration_start_time is None:
            return 0.0
        return (self.get_clock().now() - self.titration_start_time).nanoseconds / 1e9

    def _update_endpoint_detection(self, roi_frame):
        current_pixel_count = self._endpoint_pixel_count(roi_frame)
        reaction_area = self._reaction_roi_area(roi_frame)
        current_fraction = current_pixel_count / float(reaction_area)

        # 绝对位置模式下，滴定过程不再用视觉 ROI 判断“瓶子是否仍在位”；
        # 滑台位置由固定孔距保证，视觉只负责颜色终点检测。
        if self.endpoint_latched:
            return current_pixel_count, 'FINISHED', f'Endpoint latched P:{current_pixel_count}'

        if self.vision_error_latched:
            return current_pixel_count, 'VISION_ERROR', f'Vision error latched P:{current_pixel_count}'

        if self.baseline_pixel_count is None:
            self.baseline_samples.append(current_pixel_count)
            self.warmup_counter = len(self.baseline_samples)
            self.last_pixel_count = current_pixel_count
            status = f'CALIB: {self.warmup_counter}/{self.BASELINE_WARMUP_FRAMES}'
            info = f'Base samples, P:{current_pixel_count}, Sample:YES'

            if self.warmup_counter >= self.BASELINE_WARMUP_FRAMES:
                if len(self.baseline_samples) < self.BASELINE_MIN_VALID_FRAMES:
                    self._publish_vision_error('baseline_insufficient_samples')
                    return current_pixel_count, 'VISION_ERROR', info
                baseline = int(np.median(np.array(self.baseline_samples, dtype=np.int32)))
                baseline_fraction = baseline / float(reaction_area)
                if (
                    baseline > self.BASELINE_SAFETY_LIMIT_PIXELS
                    or baseline_fraction > self.BASELINE_SAFETY_LIMIT_FRACTION
                ):
                    self._publish_vision_error(
                        f'baseline_too_dark pixels={baseline} fraction={baseline_fraction:.3f}'
                    )
                    return current_pixel_count, 'VISION_ERROR', info
                self.baseline_pixel_count = baseline
                self._publish_vision_status(f'BASELINE_READY pixels={baseline} fraction={baseline_fraction:.3f}')
                self.get_logger().info(
                    f'Vision baseline ready: pixels={baseline}, fraction={baseline_fraction:.3f}'
                )
            else:
                self._publish_vision_status(status.replace(' ', '_'))
            return current_pixel_count, status, info

        baseline_fraction = self.baseline_pixel_count / float(reaction_area)
        total_increase = max(0, current_pixel_count - self.baseline_pixel_count)
        delta_fraction = max(0.0, current_fraction - baseline_fraction)
        elapsed_s = self._elapsed_titration_seconds()
        # 终点 = 基线相对增长 ∧ 保留格整体变色 ∧ 平均色已是碘色。
        # 反应中碘滴入的瞬时局部发黄不满足网格/持续窗口，不会停泵。
        grid_fraction = self._last_endpoint_grid_fraction
        condition_met = (
            elapsed_s >= self.ENDPOINT_MIN_TITRATION_SECONDS
            and (
                total_increase >= self.ENDPOINT_RELATIVE_INCREASE_PIXELS
                or delta_fraction >= self.ENDPOINT_RELATIVE_INCREASE_FRACTION
            )
            and grid_fraction >= self.ENDPOINT_GRID_MIN_CELLS_FRACTION
            and self._last_consensus_is_iodine
        )

        hold_s = 0.0
        if condition_met:
            if self._endpoint_hold_t is None:
                self._endpoint_hold_t = self.get_clock().now()
            hold_s = (self.get_clock().now() - self._endpoint_hold_t).nanoseconds / 1e9
        else:
            self._endpoint_hold_t = None

        status = 'MONITORING'
        info = (
            f'Inc:{total_increase}/{self.ENDPOINT_RELATIVE_INCREASE_PIXELS} '
            f'dF:{delta_fraction:.3f}/{self.ENDPOINT_RELATIVE_INCREASE_FRACTION:.3f} '
            f'grid:{grid_fraction:.2f}/{self.ENDPOINT_GRID_MIN_CELLS_FRACTION:.2f} '
            f'hold:{hold_s:.1f}/{self.ENDPOINT_PERSIST_SECONDS:.1f}s '
            f't:{elapsed_s:.1f}s Sample:YES'
        )

        if condition_met:
            self.success_frame_counter += 1
            status = f'CONFIRMING: {self.success_frame_counter}/{self.ENDPOINT_CONSECUTIVE_FRAMES}'
            if (
                self.success_frame_counter >= self.ENDPOINT_CONSECUTIVE_FRAMES
                and hold_s >= self.ENDPOINT_PERSIST_SECONDS
            ):
                self._publish_titration_done_once()
                status = 'FINISHED'
        else:
            self.success_frame_counter = 0

        if self._figure_enabled():
            self._figure_decision = {
                'evaluated': True, 'condition_met': bool(condition_met),
                'delta_P': int(total_increase), 'delta_f': float(delta_fraction),
                'titration_elapsed_s': float(elapsed_s), 'hold_s': float(hold_s),
                'consecutive_qualifying_frames': int(self.success_frame_counter),
                'status': status,
            }
        self.last_pixel_count = current_pixel_count
        return current_pixel_count, status, info

    def _draw_tracking_debug(self, cv_image):
        for track in self.tracker_snapshot.get('tracks', []):
            x1, y1, x2, y2 = [int(v) for v in track.get('bbox', [0, 0, 1, 1])]
            status = str(track.get('status', 'CANDIDATE'))
            color = (0, 255, 0) if track.get('settled') else ((255, 200, 0) if track.get('verified') else (0, 200, 255))
            cv2.rectangle(cv_image, (x1, y1), (x2, y2), color, 2)
            label = f'#{track.get("track_id")} {status} {track.get("confidence", 0.0):.2f} P{track.get("print_score", 0.0):.2f} S{track.get("scale_score", 0.0):.2f} W{track.get("side_score", 0.0):.2f}'
            cv2.putText(cv_image, label, (x1, max(20, y1 - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.48, color, 1)
            for key, component_color in (('print_bbox', (0, 0, 255)), ('scale_bbox', (255, 0, 255))):
                box = track.get(key)
                if box:
                    a, b, c, d = [int(v) for v in box]
                    cv2.rectangle(cv_image, (a, b), (c, d), component_color, 1)

    def image_callback(self, msg):
        if not self.system_active:
            if self._figure_enabled():
                self._export_inactive_preview(msg)
            return

        try:
            self._figure_evidence = None
            self._figure_decision = None
            baseline_counts_before = (len(self.pre_titration_baseline_samples), len(self.baseline_samples))
            endpoint_before = self.endpoint_latched
            cv_image = self.bridge.imgmsg_to_cv2(msg, "bgr8")
            now = self.get_clock().now().nanoseconds / 1e9
            processing_started = now
            self.frame_seq += 1
            self.last_frame_time = self.get_clock().now()
            h, w, _ = cv_image.shape
            self._current_source_width = w
            self._current_source_height = h
            self._current_source_stamp_ns = (
                int(msg.header.stamp.sec) * 1000000000 + int(msg.header.stamp.nanosec)
            )
            self._last_source_age_ms = max(
                0.0, (self.get_clock().now().nanoseconds - self._current_source_stamp_ns) / 1e6
            )
            self._vision_frame_times.append(now)
            if len(self._vision_frame_times) > 30:
                self._vision_frame_times.pop(0)
            if len(self._vision_frame_times) >= 2:
                callback_elapsed = self._vision_frame_times[-1] - self._vision_frame_times[0]
                if callback_elapsed > 0:
                    self._vision_callback_fps = (len(self._vision_frame_times) - 1) / callback_elapsed
            center_x = min(w - 1, max(0, w // 2 + self.ROI_CENTER_X_OFFSET))
            center_y = min(h - 1, max(0, h // 2 + self.ROI_CENTER_Y_OFFSET))
            roi_radius = self.ROI_RADIUS

            y1 = max(0, center_y - roi_radius)
            y2 = min(h, center_y + roi_radius)
            x1 = max(0, center_x - roi_radius)
            x2 = min(w, center_x + roi_radius)

            roi_frame = cv_image[y1:y2, x1:x2]
            roi_h = y2 - y1
            reaction_half = self.REACTION_ROI_X_HALF_WIDTH
            reaction_y1 = y1 + int(roi_h * self.REACTION_ROI_Y1_RATIO)
            reaction_y2 = y1 + int(roi_h * self.REACTION_ROI_Y2_RATIO)
            self._current_roi_x1 = x1
            self._current_roi_y1 = y1
            self._current_roi_x2 = x2
            self._current_roi_y2 = y2
            self._current_reaction_x1 = max(x1, center_x - reaction_half)
            self._current_reaction_y1 = reaction_y1
            self._current_reaction_x2 = min(x2, center_x + reaction_half)
            self._current_reaction_y2 = reaction_y2
            tracking_active = self.coordinator_state in self.TRACKING_STATES
            if tracking_active:
                self.tracker_snapshot = self.bottle_tracker.process_frame(
                    cv_image,
                    stamp_ns=self._current_source_stamp_ns,
                    stage_busy=self.stage_busy,
                )
                if self.locked_track_id is not None and self.tracker_snapshot.get('active_track_id') is None:
                    self.locked_track_id = None
                lock_result = self._resolve_pending_track_lock()
                self._publish_bottle_tracks(self.tracker_snapshot)
                if lock_result is not None:
                    request, status, reason = lock_result
                    self._publish_track_control_result(request, status, reason)
            else:
                self.tracker_snapshot = {
                    'tracks': [],
                    'acquisition_id': self.active_acquisition_id,
                    'mode': 'INACTIVE',
                }
            self.alignment_debug = {'detected': False, 'reason': 'inactive'}
            inspection_settling = False
            if self.coordinator_state in ('INSPECT_SAMPLE', 'MANUAL_INSPECT') and self.inspection_enter_time is not None:
                inspection_age = (self.get_clock().now() - self.inspection_enter_time).nanoseconds / 1e9
                inspection_settling = inspection_age < self.INSPECTION_SETTLE_SECONDS

            # 透明瓶模式：终点/基线检测始终使用固定针下ROI，不依赖任何瓶子轨迹。
            if self.coordinator_state in self.SAMPLE_STATES:
                if inspection_settling:
                    # 稳定期内不累计终点或基线证据，等待画面稳定。
                    self.bottle_present_counter = 0
                    self.bottle_lost_counter = 0
                    self.complete_present_counter = 0
                    self.complete_lost_counter = 0
                    self.bottle_in_roi = False
                    self.bottle_complete = False
                    self._reset_pre_titration_baseline()
                    complete_pixels = 0
                else:
                    self._detect_sample_liquid_in_roi(roi_frame)
                    complete_pixels = self._detect_bottle_complete(roi_frame)
                    if self.coordinator_state in ('INSPECT_SAMPLE', 'MANUAL_INSPECT') and not self.bottle_complete:
                        self._sample_pre_titration_baseline(roi_frame)
                self._publish_vision_observation(complete_pixels)
            else:
                complete_pixels = 0

            status_text = "STANDBY"
            dbg = self.bottle_debug
            info_text = (
                f"Sample:{'YES' if self.bottle_in_roi else 'NO'} "
                f"P:{dbg['sample_pixels']} F:{dbg['sample_fraction']:.3f} E:{dbg['sample_edges']} "
                f"Complete:{'YES' if self.bottle_complete else 'NO'} EP:{complete_pixels}"
            )
            color = (0, 0, 255) if self.bottle_complete else ((0, 200, 0) if self.bottle_in_roi else (200, 200, 200))

            if self.pump_is_running or self.stop_triggered:
                _, status_text, info_text = self._update_endpoint_detection(roi_frame)
                if status_text.startswith('CALIB'):
                    color = (0, 255, 255)
                elif status_text.startswith('CONFIRMING'):
                    color = (0, 165, 255)
                elif status_text == 'FINISHED':
                    color = (0, 0, 255)
                elif status_text == 'VISION_ERROR':
                    color = (0, 0, 255)
                elif self.pump_is_running:
                    color = (0, 255, 0)
                elif self.stop_triggered:
                    status_text = 'STOPPED'
                    color = (0, 0, 255)

            # Copy real evidence before drawing rectangles/text into the source array.
            self._export_figure_frame(
                cv_image, roi_frame, (x1, y1, x2, y2), self._current_source_stamp_ns,
                preview_only=inspection_settling or self.coordinator_state not in self.SAMPLE_STATES,
                baseline_counts_before=baseline_counts_before, endpoint_before=endpoint_before,
            )
            publish_debug = (
                self.debug_pub.get_subscription_count() > 0
                and now - self._last_debug_publish_time >= 1.0 / self.DEBUG_PUBLISH_FPS
            )
            if publish_debug:
                cv2.rectangle(cv_image, (x1, y1), (x2, y2), color, 3)
                cv2.rectangle(
                    cv_image,
                    (self._current_reaction_x1, self._current_reaction_y1),
                    (self._current_reaction_x2, self._current_reaction_y2),
                    (0, 255, 255),
                    2,
                )
                self._draw_tracking_debug(cv_image)
                cv2.putText(cv_image, status_text, (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.0, color, 2)
                if info_text:
                    cv2.putText(cv_image, info_text, (20, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
                out_msg = self.bridge.cv2_to_imgmsg(cv_image, encoding='bgr8')
                out_msg.header = msg.header
                self.debug_pub.publish(out_msg)
                self._last_debug_publish_time = now

            finished = self.get_clock().now().nanoseconds / 1e9
            self._last_processing_ms = max(0.0, (finished - processing_started) * 1000.0)
            self._publish_vision_heartbeat(finished)

        except Exception as e:
            self._figure_event('image_processing_error', error=str(e))
            self.get_logger().error(f'Error: {str(e)}')
            if self.coordinator_state in ('INSPECT_SAMPLE', 'MANUAL_INSPECT', 'TITRATING', 'MANUAL_TITRATING'):
                self._publish_vision_error(f'image_processing_exception: {e}')


def main(args=None):
    rclpy.init(args=args)
    node = ImageProcessor()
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
