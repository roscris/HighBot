# launch代码 (ivts_launch.py)
from pathlib import Path
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import (
    DeclareLaunchArgument,
    ExecuteProcess,
    GroupAction,
    LogInfo,
    RegisterEventHandler,
    TimerAction,
)
from launch.event_handlers import OnProcessExit
from launch.conditions import UnlessCondition
from launch.substitutions import LaunchConfiguration, PythonExpression
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    config_dir = Path.home() / ".config" / "highbot"
    capture_dir = Path.home() / ".local" / "share" / "highbot" / "figure_capture"
    web_dir = str(Path(get_package_share_directory("ivts_core")) / "web")
    def make_camera_parameters(capture_backend_override=None):
        capture_backend = (
            capture_backend_override
            if capture_backend_override is not None
            else ParameterValue(LaunchConfiguration('v4l2_capture_backend'), value_type=str)
        )
        return [{
            'camera_backend': ParameterValue(LaunchConfiguration('camera_backend'), value_type=str),
            'camera_device': ParameterValue(LaunchConfiguration('camera_device'), value_type=str),
            'v4l2_capture_backend': capture_backend,
            'width': ParameterValue(LaunchConfiguration('camera_width'), value_type=int),
            'height': ParameterValue(LaunchConfiguration('camera_height'), value_type=int),
            'fps': ParameterValue(LaunchConfiguration('camera_fps'), value_type=float),
            'analysis_width': 1280, 'analysis_height': 720,
            # 预览限 15fps：树莓派上 web_video_server 的 JPEG 重编码是主要 CPU
            # 负载来源，30fps 预览会挤占采集/分析并放大浏览器端延迟。
            'preview_width': 960, 'preview_height': 540, 'preview_fps': 15.0,
            'publish_full_resolution_raw': False,
            'frame_stale_timeout_s': 1.5,
            'pipeline_id': 'uvc-mjpg-720p30-analysis-720p-v2',
            'strict_mode': ParameterValue(LaunchConfiguration('camera_strict_mode'), value_type=bool),
            'fps_tolerance': 1.0, 'minimum_measured_fps': 20.0,
            'fps_measure_window': 30, 'start_active': True,
            'keep_active_when_system_off': True, 'allow_mode_fallback': False,
            'pin_v4l2_mode': True, 'probe_warmup_frames': 1,
            'stream_failure_threshold': 3,
            'device_stable_checks': 4,
            'device_stable_interval_s': 0.5,
            'retry_interval_s': ParameterValue(LaunchConfiguration('camera_retry_initial_s'), value_type=float),
            'retry_max_s': ParameterValue(LaunchConfiguration('camera_retry_max_s'), value_type=float),
            'enable_picamera2_fallback': False, 'picamera2_camera_index': 0,
            'failure_log_interval_s': 30.0,
            'native_open_timeout_s': 5.0,
            'native_read_timeout_s': 3.0,
            'native_watchdog_poll_s': 0.25,
            # 相机仍被识别时可做设备协议复位；完全掉出总线时等待重新识别。
            # Pi 4 USB供电与其他外设共享，采集节点不自动切断整组端口。
            'usb_recovery_enabled': True,
            'usb_recovery_after_failures': 3,
            'usb_recovery_min_interval_s': 60.0,
            'usb_power_cycle_enabled': False,
            'usb_power_cycle_hub': '1-1',
        }]

    gstreamer_timeout_codes = {75, 76}
    opencv_timeout_codes = {77, 78}
    camera_restart_delays = (2.0, 5.0, 15.0)
    camera_restart_count = {'value': 0}

    def make_supervised_camera_actions(capture_backend_override=None):
        camera_node = Node(
            package='ivts_core', executable='camera_node', name='camera_node',
            output='screen', parameters=make_camera_parameters(capture_backend_override),
        )

        def handle_camera_exit(event, context):
            # Unconditional entry diagnostic — always visible regardless of
            # whether the restart logic below succeeds or throws.
            raw_returncode = event.returncode
            is_shutdown = context.is_shutdown
            entry_log = LogInfo(msg=(
                f'[CAMERA_SUPERVISOR] camera_node exited: '
                f'returncode={raw_returncode!r} is_shutdown={is_shutdown}'
            ))
            try:
                returncode = int(raw_returncode) if raw_returncode is not None else -1
            except (TypeError, ValueError):
                returncode = -1
            try:
                configured_backend = LaunchConfiguration('v4l2_capture_backend').perform(context).strip().lower()
                if is_shutdown:
                    return [entry_log, LogInfo(msg=(
                        f'[CAMERA_SUPERVISOR] restart suppressed: launch is shutting down '
                        f'(exit={returncode})'
                    ))]
                if returncode in gstreamer_timeout_codes:
                    next_backend = 'opencv' if configured_backend == 'auto' else 'gstreamer'
                    timeout_name = 'GStreamer open/read timeout'
                elif returncode in opencv_timeout_codes:
                    next_backend = 'opencv'
                    timeout_name = 'OpenCV open/read timeout'
                else:
                    return [entry_log, LogInfo(msg=(
                        f'[CAMERA_SUPERVISOR] camera_node exit code {returncode} is not a '
                        f'recognised timeout; not restarting'
                    ))]
                attempt = camera_restart_count['value']
                delay = camera_restart_delays[min(attempt, len(camera_restart_delays) - 1)]
                camera_restart_count['value'] = attempt + 1
                return [
                    entry_log,
                    LogInfo(msg=(
                        f'ERROR: camera_node {timeout_name} (exit={returncode}); '
                        f'restart {attempt + 1} in {delay:.0f}s with '
                        f'v4l2_capture_backend:={next_backend}'
                    )),
                    TimerAction(
                        period=delay,
                        actions=make_supervised_camera_actions(next_backend),
                    ),
                ]
            except Exception as exc:
                return [entry_log, LogInfo(msg=(
                    f'[CAMERA_SUPERVISOR] INTERNAL ERROR in restart callback: '
                    f'{type(exc).__name__}: {exc}; camera_node will NOT be restarted'
                ))]

        return [
            RegisterEventHandler(OnProcessExit(
                target_action=camera_node,
                on_exit=handle_camera_exit,
                handle_once=True,
            )),
            camera_node,
        ]

    camera_actions = make_supervised_camera_actions()
    auxiliary_condition = UnlessCondition(PythonExpression([
        "'", LaunchConfiguration('coordinator_only'), "'.lower() in ('true', '1') or '",
        LaunchConfiguration('pump_coordinator_only'), "'.lower() in ('true', '1')",
    ]))

    # CAD 02 v9 rack overhangs do not change these motion limits.
    shared_stage = {
        'stage_slot_count': 4,
        'stage_slot_pitch_mm': 64.0,
        'stage_left_work_x0_mm': 24.0,
        'stage_right_work_x0_mm': 216.0,
        'stage_soft_min_x0_mm': 24.0,
        'stage_soft_max_x0_mm': 216.0,
        'stage_mechanical_min_x0_mm': 0.0,
        'stage_mechanical_max_x0_mm': 240.0,
        'stage_endpoint_tolerance_mm': 0.5,
    }
    return LaunchDescription([
        DeclareLaunchArgument('coordinator_only', default_value='false', description='仅维护时替换已停止的协调器；保留现有相机和驱动进程，禁止与另一协调器同时启动'),
        DeclareLaunchArgument('pump_coordinator_only', default_value='false', description='维护时仅替换已停止的泵驱动和协调器；保留相机、滑台及网页进程，禁止重复启动'),
        DeclareLaunchArgument('mock_stage', default_value='false', description='false=使用树莓派GPIO驱动真实滑台；PC联调时显式设为true'),
        DeclareLaunchArgument('stage_direction_calibrated', default_value='false', description='当前装机滑台方向已按既有接线配置'),
        DeclareLaunchArgument('stage_direction_sign', default_value='-1', description='面向设备：左为X=0、右为X=240；正向朝照片右侧（当前装机相位=-1）'),
        DeclareLaunchArgument('allow_unreferenced_calibration_jog', default_value='false', description='仅首次方向标定时临时允许±1mm无参考点动'),
        DeclareLaunchArgument('alignment_calibration_config_path', default_value=str(config_dir / 'slot_teach_calibration_v7.json'), description='正面左右与1–4瓶号的四孔示教记录(schema 7)；旧坐标记录须重新示教'),
        DeclareLaunchArgument('titration_duty_percent', default_value='19.0', description='论文运行占空比；设备更换后重新标定，持久配置优先'),
        DeclareLaunchArgument('post_titrate_s', default_value='120.0', description='滴定停泵后默认静置秒数，网页可改，范围 10–600'),
        DeclareLaunchArgument('post_titrate_config_path', default_value=str(config_dir / 'post_titrate_s.json'), description='网页修改后的静置时间持久化文件'),
        DeclareLaunchArgument('camera_backend', default_value='v4l2', description='OV2720 USB2.0 UVC摄像头默认使用V4L2；CSI摄像头才使用picamera2'),
        DeclareLaunchArgument('camera_device', default_value='', description='默认空=自动发现唯一USB相机（任意口热插拔，优先by-id稳定路径）；需固定某台相机时才显式指定'),
        DeclareLaunchArgument('v4l2_capture_backend', default_value='opencv', description='当前装机已验证的生产路径；需要诊断GStreamer时再显式指定gstreamer或auto'),
        DeclareLaunchArgument('camera_width', default_value='1280'),
        DeclareLaunchArgument('camera_height', default_value='720'),
        DeclareLaunchArgument('camera_fps', default_value='30.0'),
        DeclareLaunchArgument('camera_strict_mode', default_value='true'),
        DeclareLaunchArgument('figure_export_enabled', default_value='false', description='启动时记录真实ROI/掩膜；运行中也可用 /vision/figure_export/enable 开关'),
        DeclareLaunchArgument('figure_export_directory', default_value=str(capture_dir), description='实际采集会话目录；每次启用新建会话，不覆盖历史数据'),
        DeclareLaunchArgument('figure_export_max_seconds', default_value='600.0'),
        DeclareLaunchArgument('figure_export_max_mb', default_value='512'),
        DeclareLaunchArgument('figure_export_max_frames', default_value='18000', description='单次采集帧数上限；长时记录须同时设置时长、容量及帧数上限'),
        DeclareLaunchArgument('camera_retry_initial_s', default_value='2.0'),
        DeclareLaunchArgument('camera_retry_max_s', default_value='10.0', description='重试封顶10s：掉线后最长黑屏间隔，配合稳定路径回退快速恢复'),
        DeclareLaunchArgument('pump_active_high', default_value='true', description='仅在断开泵电源并实测后设置'),
        DeclareLaunchArgument('pump_polarity_verified', default_value='false', description='当前装机已完成有效高/LOW停泵电气验证；更换驱动板或接线后必须改回false重新验证'),
        DeclareLaunchArgument('pump_hardware_bias_verified', default_value='false', description='当前装机已验证外部下拉及失控关闭硬件链路；硬件变更后必须改回false'),
        DeclareLaunchArgument('allow_pump_maintenance', default_value='false', description='当前装机允许协调器控制的有界正转送液/滴定流量维护泵送'),
        DeclareLaunchArgument('pump_forward_max_s', default_value='30.0'),
        DeclareLaunchArgument('pump_titrate_test_max_s', default_value='30.0', description='滴定流量出水（按滴定占空比）单次按住最长时长，用于称重法流量标定'),
        DeclareLaunchArgument('pump_maintenance_lease_timeout_s', default_value='1.0'),
        Node(
            package='ivts_core', executable='pump_driver', name='pump_driver', output='screen',
            condition=UnlessCondition(LaunchConfiguration('coordinator_only')),
            parameters=[{
                'pump_pin': 23,
                'pwm_frequency_hz': 100,
                # 滴定慢速滴加占空比（默认值）：直接决定滴定流量，用维护页“滴定流量
                # 出水+称重”标定。网页可在线修改并持久化到下方配置文件；
                # 持久化值在重启后优先于 launch 默认值；论文运行使用19%。
                'titration_duty_percent': ParameterValue(LaunchConfiguration('titration_duty_percent'), value_type=float),
                'pump_duty_config_path': str(config_dir / 'pump_titration.json'),
                # 正转送液（维护）速度，默认满速；网页可在线修改并持久化。
                # 时长由协调器限界(30s)，出口须接容器。
                'maintenance_duty_percent': 100.0,
                'active_high': ParameterValue(LaunchConfiguration('pump_active_high'), value_type=bool),
                'polarity_verified': ParameterValue(LaunchConfiguration('pump_polarity_verified'), value_type=bool),
                'hardware_bias_verified': ParameterValue(LaunchConfiguration('pump_hardware_bias_verified'), value_type=bool),
                'hold_inactive_on_exit': True,
            }]
        ),
        GroupAction(actions=camera_actions,
                    condition=auxiliary_condition),
        Node(
            package='ivts_core', executable='image_processor', name='image_processor', output='screen',
            condition=auxiliary_condition,
            parameters=[{
                'figure_export_enabled': ParameterValue(LaunchConfiguration('figure_export_enabled'), value_type=bool),
                'figure_export_directory': LaunchConfiguration('figure_export_directory'),
                'figure_export_max_seconds': ParameterValue(LaunchConfiguration('figure_export_max_seconds'), value_type=float),
                'figure_export_max_mb': ParameterValue(LaunchConfiguration('figure_export_max_mb'), value_type=int),
                'figure_export_max_frames': ParameterValue(LaunchConfiguration('figure_export_max_frames'), value_type=int),
                'enable_clear_sample_edge_fallback': False,
                'sample_min_clear_edge_pixels': 160,
                'sample_confirm_frames': 6,
                'roi_center_x_offset': -90,
                'roi_center_y_offset': 128,
                'sample_lost_frames': 16,
                'alignment_target_x_ratio': 0.5,
                'needle_target_x_px': -1.0,
                'alignment_record_id': '',
                'alignment_search_y1_ratio': 0.35,
                'alignment_search_y2_ratio': 0.95,
                'bottle_bottom_min_radius_px': 28,
                'bottle_bottom_max_radius_px': 90,
                'bottle_bottom_min_circularity': 0.68,
                'bottle_bottom_min_confidence': 0.58,
                'alignment_deadband_px': 8.0,
                'bottle_verify_min_confidence': 0.66,
                'bottle_verify_window_frames': 6,
                'bottle_verify_required_hits': 4,
                'bottle_scale_min_count': 2,
                'red_saturation_min': 25,
                'red_value_min': 20,
                'red_opponent_min': 15,
                'red_lab_a_min': 130,
                'red_lab_b_max': 185,
                'print_min_components': 3,
                'track_settle_frames': 4,
                'track_settle_jitter_px': 5.0,
                # I2/乙腈：持续淡黄为终点，深褐为过量；瞬时发黄靠持续窗口滤掉。
                'endpoint_iodine_hue_max': 40,
                'endpoint_iodine_hue_wrap_min': 170,
                'endpoint_iodine_sat_min': 16,
                'endpoint_iodine_val_min': 40,
                'endpoint_dark_value_max': 60,
                'endpoint_glare_value_min': 230,
                'endpoint_zscore_thresh': 2.5,
                'endpoint_min_kept_cells_fraction': 0.25,
                'endpoint_grid_rows': 6,
                'endpoint_grid_cols': 6,
                'endpoint_grid_min_cells_fraction': 0.45,
                'endpoint_consecutive_frames': 10,
                'endpoint_persist_seconds': 1.0,
            }]
        ),
        Node(
            package='ivts_core', executable='conveyor_driver', name='conveyor_driver', output='screen',
            condition=auxiliary_condition,
            parameters=[shared_stage, {
                'mock_stage': ParameterValue(LaunchConfiguration('mock_stage'), value_type=bool),
                'stage_direction_calibrated': ParameterValue(LaunchConfiguration('stage_direction_calibrated'), value_type=bool),
                'stage_direction_sign': ParameterValue(LaunchConfiguration('stage_direction_sign'), value_type=int),
                'stage_steps_per_rev': 2048,
                'stage_mm_per_rev': 80.0,
                'stage_step_mode': 'full',
                'stage_step_delay_s': 0.0035,
                'align_step_delay_s': 0.008,
                'align_max_jog_mm': 4.0,
                # 必须与 coordinator 的 needle_teach_max_offset_mm(15.0) 一致，
                # 否则端部孔按示教坐标定位会被驱动 soft_limit 拒绝。
                'stage_teach_margin_mm': 15.0,
                'stage_reverse_backlash_mm': 2.00,
                'stage_jog_hold_s': 8.0,
                'stage_gpio_pins': [17,27,22,10],
                'allow_unreferenced_calibration_jog': ParameterValue(LaunchConfiguration('allow_unreferenced_calibration_jog'), value_type=bool),
                'manual_speed_default_mm_s': 5.0,
                'manual_speed_min_mm_s': 0.5,
                'manual_speed_max_mm_s': 12.0,
                'manual_speed_step_mm_s': 0.5,
                'manual_command_timeout_s': 1.0,
                'manual_speed_config_path': str(config_dir / 'manual_stage.json'),
            }]
        ),
        Node(
            package='ivts_core', executable='coordinator', name='coordinator', output='screen',
            parameters=[shared_stage, {
                'alignment_calibration_config_path': ParameterValue(LaunchConfiguration('alignment_calibration_config_path'), value_type=str),
                'post_titrate_s': ParameterValue(LaunchConfiguration('post_titrate_s'), value_type=float),
                'post_titrate_config_path': ParameterValue(LaunchConfiguration('post_titrate_config_path'), value_type=str),
                'needle_teach_max_offset_mm': 15.0,
                'web_control_timeout_s': 3.0,
                'allow_pump_maintenance': ParameterValue(LaunchConfiguration('allow_pump_maintenance'), value_type=bool),
                'pump_forward_max_s': ParameterValue(LaunchConfiguration('pump_forward_max_s'), value_type=float),
                'pump_titrate_test_max_s': ParameterValue(LaunchConfiguration('pump_titrate_test_max_s'), value_type=float),
                'pump_maintenance_lease_timeout_s': ParameterValue(LaunchConfiguration('pump_maintenance_lease_timeout_s'), value_type=float),
            }]
        ),
        Node(package='rosbridge_server', executable='rosbridge_websocket', name='rosbridge_websocket', output='screen', condition=auxiliary_condition),
        Node(package='web_video_server', executable='web_video_server', name='web_video_server', output='screen', parameters=[{'port':8080}], condition=auxiliary_condition),
        ExecuteProcess(cmd=['python3','-m','http.server','8000','--directory',web_dir], output='screen', condition=auxiliary_condition)
    ])
