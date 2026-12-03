# 摄像头代码 (camera_node.py)
import glob
import json
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import threading
import time
from collections import deque

# Keep OpenCV's internal V4L2 select() below the 12 s process watchdog, but
# give USB-hub-attached UVC cameras (e.g. OV2720) enough time for first-frame
# MJPG encoder startup.  The previous 5 s value was too short behind a hub.
os.environ.setdefault('OPENCV_VIDEOIO_V4L_SELECT_TIMEOUT', '2')

import cv2
import rclpy
from cv_bridge import CvBridge
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, HistoryPolicy, QoSProfile, ReliabilityPolicy
from rclpy.executors import ExternalShutdownException
from rclpy.signals import SignalHandlerOptions
from sensor_msgs.msg import Image
from std_msgs.msg import Bool, String

try:
    from .camera_mode import (
        build_gstreamer_pipeline,
        camera_retry_schedule,
        classify_camera_failure,
        select_stable_alias,
        stable_device_identity,
        validate_capture_mode,
    )
except ImportError:
    from camera_mode import (
        build_gstreamer_pipeline,
        camera_retry_schedule,
        classify_camera_failure,
        select_stable_alias,
        stable_device_identity,
        validate_capture_mode,
    )

TARGET_WIDTH = 1280
TARGET_HEIGHT = 720
TARGET_FPS = 30.0
ANALYSIS_WIDTH = 1280
ANALYSIS_HEIGHT = 720
CAMERA_PIPELINE_ID = 'uvc-mjpg-720p30-analysis-720p-v2'

EXIT_GSTREAMER_OPEN_TIMEOUT = 75
EXIT_GSTREAMER_READ_TIMEOUT = 76
EXIT_OPENCV_OPEN_TIMEOUT = 77
EXIT_OPENCV_READ_TIMEOUT = 78
EXIT_PICAMERA2_TIMEOUT = 79


def _fourcc_to_str(value):
    try:
        value = int(value)
        chars = [chr((value >> (8 * i)) & 0xFF) for i in range(4)]
        text = ''.join(chars)
        return text if text.strip() else 'UNKNOWN'
    except Exception:
        return 'UNKNOWN'


class CameraPublisher(Node):
    def __init__(self):
        super().__init__('camera_publisher')
        self.declare_parameter('camera_backend', 'auto')
        self.declare_parameter('camera_device', '')
        self.declare_parameter('v4l2_capture_backend', 'auto')
        self.declare_parameter('fallback_devices', [])
        self.declare_parameter('width', TARGET_WIDTH)
        self.declare_parameter('height', TARGET_HEIGHT)
        self.declare_parameter('fps', TARGET_FPS)
        self.declare_parameter('analysis_width', ANALYSIS_WIDTH)
        self.declare_parameter('analysis_height', ANALYSIS_HEIGHT)
        self.declare_parameter('preview_width', 640)
        self.declare_parameter('preview_height', 360)
        self.declare_parameter('preview_fps', 0.0)
        self.declare_parameter('publish_full_resolution_raw', False)
        self.declare_parameter('frame_stale_timeout_s', 1.5)
        self.declare_parameter('pipeline_id', CAMERA_PIPELINE_ID)
        self.declare_parameter('strict_mode', True)
        self.declare_parameter('fps_tolerance', 1.0)
        self.declare_parameter('minimum_measured_fps', 20.0)
        self.declare_parameter('fps_measure_window', 30)
        self.declare_parameter('start_active', False)
        self.declare_parameter('keep_active_when_system_off', False)
        self.declare_parameter('retry_interval_s', 2.0)
        self.declare_parameter('retry_max_s', 30.0)
        self.declare_parameter('probe_warmup_frames', 3)
        self.declare_parameter('allow_mode_fallback', True)
        self.declare_parameter('probe_platform_devices', False)
        self.declare_parameter('enable_picamera2_fallback', True)
        self.declare_parameter('picamera2_camera_index', 0)
        self.declare_parameter('failure_log_interval_s', 30.0)
        self.declare_parameter('pin_v4l2_mode', True)
        self.declare_parameter('stream_failure_threshold', 3)
        self.declare_parameter('device_stable_checks', 4)
        self.declare_parameter('device_stable_interval_s', 0.5)
        self.declare_parameter('native_open_timeout_s', 15.0)
        self.declare_parameter('native_read_timeout_s', 6.0)
        self.declare_parameter('native_watchdog_poll_s', 0.25)
        # USB self-recovery ladder: device-level USBDEVFS_RESET, then (when the
        # camera has vanished from the bus entirely) a VBUS power cycle of the
        # Pi 4 USB hub. Replaces the manual replug a latched UVC camera needs.
        self.declare_parameter('usb_recovery_enabled', True)
        self.declare_parameter('usb_recovery_after_failures', 3)
        self.declare_parameter('usb_recovery_min_interval_s', 60.0)
        # Legacy parameter retained for launch-file compatibility. Shared USB
        # power is never switched automatically from the capture process.
        self.declare_parameter('usb_power_cycle_enabled', False)
        self.declare_parameter('usb_power_cycle_hub', '1-1')

        # Snapshot configuration before starting the worker. After Ctrl-C the node
        # may be destroyed while a native camera call is still unwinding; the worker
        # must not access ROS parameters, publishers, or logging in that state.
        self.config = {
            'camera_backend': str(self.get_parameter('camera_backend').value).strip().lower(),
            'camera_device': str(self.get_parameter('camera_device').value).strip(),
            'v4l2_capture_backend': str(self.get_parameter('v4l2_capture_backend').value).strip().lower(),
            'fallback_devices': tuple(str(v).strip() for v in self.get_parameter('fallback_devices').value),
            'width': int(self.get_parameter('width').value),
            'height': int(self.get_parameter('height').value),
            'fps': float(self.get_parameter('fps').value),
            'analysis_width': int(self.get_parameter('analysis_width').value),
            'analysis_height': int(self.get_parameter('analysis_height').value),
            'preview_width': int(self.get_parameter('preview_width').value),
            'preview_height': int(self.get_parameter('preview_height').value),
            'preview_fps': float(self.get_parameter('preview_fps').value),
            'publish_full_resolution_raw': bool(self.get_parameter('publish_full_resolution_raw').value),
            'frame_stale_timeout_s': float(self.get_parameter('frame_stale_timeout_s').value),
            'pipeline_id': str(self.get_parameter('pipeline_id').value).strip(),
            'strict_mode': bool(self.get_parameter('strict_mode').value),
            'fps_tolerance': float(self.get_parameter('fps_tolerance').value),
            'minimum_measured_fps': float(self.get_parameter('minimum_measured_fps').value),
            'fps_measure_window': max(5, int(self.get_parameter('fps_measure_window').value)),
            'start_active': bool(self.get_parameter('start_active').value),
            'keep_active_when_system_off': bool(self.get_parameter('keep_active_when_system_off').value),
            'retry_interval_s': float(self.get_parameter('retry_interval_s').value),
            'retry_max_s': float(self.get_parameter('retry_max_s').value),
            'probe_warmup_frames': int(self.get_parameter('probe_warmup_frames').value),
            'allow_mode_fallback': bool(self.get_parameter('allow_mode_fallback').value),
            'probe_platform_devices': bool(self.get_parameter('probe_platform_devices').value),
            'enable_picamera2_fallback': bool(self.get_parameter('enable_picamera2_fallback').value),
            'picamera2_camera_index': int(self.get_parameter('picamera2_camera_index').value),
            'failure_log_interval_s': float(self.get_parameter('failure_log_interval_s').value),
            'pin_v4l2_mode': bool(self.get_parameter('pin_v4l2_mode').value),
            'stream_failure_threshold': max(1, int(self.get_parameter('stream_failure_threshold').value)),
            'device_stable_checks': max(1, int(self.get_parameter('device_stable_checks').value)),
            'device_stable_interval_s': max(0.1, float(self.get_parameter('device_stable_interval_s').value)),
            'native_open_timeout_s': float(self.get_parameter('native_open_timeout_s').value),
            'native_read_timeout_s': float(self.get_parameter('native_read_timeout_s').value),
            'native_watchdog_poll_s': float(self.get_parameter('native_watchdog_poll_s').value),
            'usb_recovery_enabled': bool(self.get_parameter('usb_recovery_enabled').value),
            'usb_recovery_after_failures': max(1, int(self.get_parameter('usb_recovery_after_failures').value)),
            'usb_recovery_min_interval_s': max(10.0, float(self.get_parameter('usb_recovery_min_interval_s').value)),
            'usb_power_cycle_enabled': bool(self.get_parameter('usb_power_cycle_enabled').value),
            'usb_power_cycle_hub': str(self.get_parameter('usb_power_cycle_hub').value).strip(),
        }

        if self.config['analysis_width'] <= 0 or self.config['analysis_height'] <= 0:
            raise ValueError('analysis dimensions must be positive')
        if self.config['preview_width'] <= 0 or self.config['preview_height'] <= 0:
            raise ValueError('preview dimensions must be positive')
        if self.config['preview_fps'] < 0:
            raise ValueError('preview fps must be zero (adaptive) or positive')
        if self.config['frame_stale_timeout_s'] <= 0:
            raise ValueError('frame_stale_timeout_s must be positive')
        if self.config['native_open_timeout_s'] <= 0:
            raise ValueError('native_open_timeout_s must be positive')
        if self.config['native_read_timeout_s'] <= 0:
            raise ValueError('native_read_timeout_s must be positive')
        if self.config['native_watchdog_poll_s'] <= 0:
            raise ValueError('native_watchdog_poll_s must be positive')
        if self.config['width'] * self.config['analysis_height'] != self.config['height'] * self.config['analysis_width']:
            raise ValueError('capture and analysis resolutions must have the same aspect ratio')
        sensor_qos = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            durability=DurabilityPolicy.VOLATILE,
            history=HistoryPolicy.KEEP_LAST,
            depth=1,
        )
        self.publisher_ = self.create_publisher(Image, '/camera/image_raw', sensor_qos)
        self.analysis_publisher = self.create_publisher(Image, '/camera/image_analysis', sensor_qos)
        self.preview_publisher = self.create_publisher(Image, '/camera/image_preview', sensor_qos)
        self.status_pub = self.create_publisher(String, '/camera/status', 10)
        self.heartbeat_pub = self.create_publisher(String, '/camera/heartbeat', 10)
        self.switch_sub = self.create_subscription(Bool, '/system/switch', self.switch_callback, 10)
        self.timer = self.create_timer(1.0 / self.config['fps'], self.timer_callback)
        self.event_timer = self.create_timer(0.2, self._drain_worker_events)
        self.heartbeat_timer = self.create_timer(1.0, self._publish_heartbeat)
        self.bridge = CvBridge()
        self.backend_mode = self.config['camera_backend']
        if self.backend_mode not in ('auto', 'v4l2', 'picamera2'):
            raise ValueError('camera_backend must be auto, v4l2, or picamera2')
        self.v4l2_capture_backend = self.config['v4l2_capture_backend']
        if self.v4l2_capture_backend not in ('auto', 'gstreamer', 'opencv'):
            raise ValueError('v4l2_capture_backend must be auto, gstreamer, or opencv')
        self.get_logger().info(
            '摄像头配置: '
            f'backend={self.backend_mode} capture_backend={self.v4l2_capture_backend} '
            f'device={self.config["camera_device"] or "<auto>"} '
            f'picamera2_fallback={self.config["enable_picamera2_fallback"]} '
            f'mode={self.config["width"]}x{self.config["height"]}@{self.config["fps"]:.1f} '
            f'python={sys.executable}'
        )
        configured_device = self.config['camera_device']
        if not configured_device:
            self.get_logger().info(
                '摄像头为自动发现模式：任意USB口热插拔均可，优先使用 /dev/v4l/by-id 稳定路径。'
            )
        elif configured_device.startswith('/dev/video'):
            self.get_logger().warn(
                f'摄像头显式配置为不稳定设备名 {configured_device}；'
                '将自动解析为 /dev/v4l/by-id 稳定别名，节点消失时回退自动发现。'
            )
        self.cap = None
        self.picam2 = None
        self.camera_backend = None
        self._destroying = False
        self._state_lock = threading.Lock()
        self._worker_stop = threading.Event()
        self._worker_wake = threading.Event()
        self._worker_exited = threading.Event()
        self._generation = 0
        self._latest_frame = None
        self._latest_frame_generation = -1
        self._latest_frame_seq = 0
        self._published_frame_seq = 0
        self._analysis_publish_times = deque(maxlen=30)
        self._analysis_publish_fps = 0.0
        self._analysis_skipped_frames = 0
        self.requested_active = False
        self.streaming = False
        self.active_device = None
        self.active_mode = ''
        self.last_open_attempt = 0.0
        self.last_failure_log = 0.0
        self._last_status = None
        self._last_status_semantic = None
        self._fps_degraded = False
        self._logged_skipped_devices = set()
        self._pending_logs = []
        self._pending_status = None
        self.frame_seq = 0
        self._stream_failures = 0
        self._last_good_v4l2_mode = None
        self._actual_capture = None
        self._active_capture_backend = None
        self._gstreamer_probe = None
        self._v4l2_ctl_probe = None
        self._measured_fps = 0.0
        self._frame_times = deque(maxlen=self.config['fps_measure_window'])
        self._open_attempt_count = 0
        self._device_removed_count = 0
        self._successful_recoveries = 0
        self._last_stable_device_identity = None
        self._had_stream_failure = False
        self._last_error = ''
        self._last_good_frame_t = None
        self._last_preview_publish_t = 0.0
        self._last_heartbeat_frame = 0
        self._native_call_seq = 0
        self._native_call_token = None
        self._native_call_stage = None
        self._native_call_started_t = None
        self._native_call_deadline_t = None
        self._native_call_device = None
        self._native_call_backend = None
        self._native_call_kind = None
        self._native_watchdog_firing = False
        # Worker-thread-only: stable /dev/v4l alias resolved from the configured
        # /dev/videoN node, so USB re-enumeration cannot strand the node on a
        # renamed or recycled device path.
        self._effective_primary = None
        # Worker-thread-only USB recovery state.
        self._open_fail_streak = 0
        self._last_usb_recovery_t = 0.0
        self._last_usable_candidates = []
        start_active = self.config['start_active']
        keep_active = self.config['keep_active_when_system_off']
        if start_active or keep_active:
            self.requested_active = True
        else:
            self.get_logger().info('摄像头待机: 等待 /system/switch=True')
            self._publish_status('IDLE waiting_for_system_switch')
        self.native_watchdog_timer = self.create_timer(
            self.config['native_watchdog_poll_s'],
            self._check_native_call_watchdog,
        )
        self._worker = threading.Thread(target=self._capture_worker, name='camera-capture', daemon=True)
        self._worker.start()

    def _queue_status(self, text, generation=None, requires_active=False):
        if self._destroying or self._worker_stop.is_set():
            return
        with self._state_lock:
            if generation is None:
                generation = self._generation
            self._pending_status = (str(text), int(generation), bool(requires_active))

    def _queue_log(self, level, text):
        if self._destroying or self._worker_stop.is_set():
            return
        with self._state_lock:
            self._pending_logs.append((str(level), str(text)))

    def _drain_worker_events(self):
        with self._state_lock:
            logs = self._pending_logs
            status = self._pending_status
            self._pending_logs = []
            self._pending_status = None
        if self._destroying or not rclpy.ok():
            return
        logger = self.get_logger()
        for level, text in logs:
            try:
                # Humble's RcutilsLogger fixes severity per call site. A
                # dynamic getattr call drops mixed-level worker messages.
                if level == 'debug':
                    logger.debug(text)
                elif level == 'info':
                    logger.info(text)
                elif level in ('warn', 'warning'):
                    logger.warning(text)
                elif level == 'error':
                    logger.error(text)
                elif level == 'fatal':
                    logger.fatal(text)
                else:
                    raise ValueError(f'Unknown camera log level: {level}')
            except Exception as exc:
                # Logging must not suppress later events or camera status.
                try:
                    print(
                        f'CAMERA_LOG_DELIVERY_FAILED level={level} '
                        f'reason={type(exc).__name__}: {exc} message={text}',
                        file=sys.stderr, flush=True,
                    )
                except Exception:
                    pass
        if status is not None:
            text, generation, requires_active = status
            with self._state_lock:
                valid = generation == self._generation and (not requires_active or self.requested_active)
            if valid:
                self._publish_status(text)

    def _status_payload(self, state, **extra):
        actual = self._actual_capture or (0, 0, 0.0, 'UNKNOWN')
        return {
            'schema': 2,
            'state': str(state),
            'ready': str(state) == 'OK',
            'pipeline_id': self.config['pipeline_id'],
            'backend': self.camera_backend or self.backend_mode,
            'capture_backend': self._active_capture_backend or self.v4l2_capture_backend,
            'gstreamer_runtime': self._gstreamer_probe,
            'v4l2_ctl_runtime': self._v4l2_ctl_probe,
            'device': self.active_device,
            'resolved_device': os.path.realpath(self.active_device) if self.active_device else None,
            'requested_fourcc': 'MJPG',
            'requested_width': self.config['width'],
            'requested_height': self.config['height'],
            'requested_fps': self.config['fps'],
            'actual_fourcc': actual[3],
            'actual_width': actual[0],
            'actual_height': actual[1],
            'negotiated_fps': actual[2],
            'measured_fps': self._measured_fps,
            'capture_decoded_fps': self._measured_fps,
            'analysis_publish_fps': self._analysis_publish_fps,
            'analysis_skipped_frames': self._analysis_skipped_frames,
            'fps_window_ready': len(self._frame_times) >= self.config['fps_measure_window'],
            'minimum_measured_fps': self.config['minimum_measured_fps'],
            'analysis_width': self.config['analysis_width'],
            'analysis_height': self.config['analysis_height'],
            'preview_width': self.config['preview_width'],
            'preview_height': self.config['preview_height'],
            'preview_fps': self.config['preview_fps'],
            'publish_full_resolution_raw': self.config['publish_full_resolution_raw'],
            'frame_age_s': (
                max(0.0, time.monotonic() - self._last_good_frame_t)
                if self._last_good_frame_t is not None else None
            ),
            'strict_mode': self.config['strict_mode'],
            'open_attempts': self._open_attempt_count,
            'device_removed_count': self._device_removed_count,
            'successful_recoveries': self._successful_recoveries,
            'stable_device_identity': self._last_stable_device_identity,
            'last_error': self._last_error,
            **extra,
        }

    def _publish_status(self, text, **extra):
        if self._destroying or not rclpy.ok():
            return
        state = str(text).split()[0]
        payload = self._status_payload(state, detail=str(text), **extra)
        # /camera/status is a semantic transition channel. Dynamic telemetry
        # belongs in the 1 Hz heartbeat; otherwise frame_age/FPS changes turn
        # this into a frame-rate JSON stream and amplify coordinator work.
        semantic = {
            key: value for key, value in payload.items()
            if key not in ('frame_age_s', 'measured_fps', 'capture_decoded_fps', 'analysis_publish_fps', 'analysis_skipped_frames', 'open_attempts')
        }
        semantic_encoded = json.dumps(semantic, ensure_ascii=False, separators=(',', ':'))
        if semantic_encoded == self._last_status_semantic:
            return
        self._last_status_semantic = semantic_encoded
        encoded = json.dumps(payload, ensure_ascii=False, separators=(',', ':'))
        self._last_status = encoded
        msg = String()
        msg.data = encoded
        try:
            self.status_pub.publish(msg)
        except Exception:
            pass

    def _publish_heartbeat(self):
        if self._destroying or not rclpy.ok():
            return
        age = (
            time.monotonic() - self._last_good_frame_t
            if self._last_good_frame_t is not None else float('inf')
        )
        progressing = self.frame_seq > self._last_heartbeat_frame
        ready = self.streaming and age <= self.config['frame_stale_timeout_s'] and progressing
        window_ready = len(self._frame_times) >= self.config['fps_measure_window']
        state = 'OK' if ready else ('STALE' if self.streaming else 'NOT_READY')
        self._last_heartbeat_frame = self.frame_seq
        msg = String()
        msg.data = json.dumps({
            **self._status_payload(state),
            'ready': ready,
            'stream_ready': ready,
            'production_ready': bool(
                ready and window_ready and not self._fps_degraded
                and self._measured_fps >= self.config['minimum_measured_fps']
            ),
            'warming_up': bool(ready and not window_ready),
            'frame': self.frame_seq,
            'frame_progressing': progressing,
        }, ensure_ascii=False, separators=(',', ':'))
        try:
            self.heartbeat_pub.publish(msg)
        except Exception:
            pass

    def _warn_device_once(self, key, text):
        if key in self._logged_skipped_devices:
            return
        self._logged_skipped_devices.add(key)
        self._queue_log('warn', text)

    def _log_open_failure(self, text):
        now = time.monotonic()
        interval = max(1.0, self.config['failure_log_interval_s'])
        if now - self.last_failure_log >= interval:
            self.last_failure_log = now
            self._queue_log('error', text)

    def _device_info(self, device):
        resolved = os.path.realpath(device)
        exists = os.path.exists(device)
        readable = os.access(device, os.R_OK)
        writable = os.access(device, os.W_OK)
        mode = ''
        if exists:
            try:
                st = os.stat(device)
                mode = stat.filemode(st.st_mode)
            except Exception:
                mode = 'unknown'
        return f'path={device} resolved={resolved} exists={exists} rw={readable}/{writable} mode={mode}'

    def _device_owners(self, device):
        """Return processes with an fd open on the same device node."""
        try:
            target_rdev = os.stat(device).st_rdev
        except OSError:
            return []
        owners = []
        for proc_dir in glob.glob('/proc/[0-9]*'):
            try:
                pid = int(os.path.basename(proc_dir))
            except ValueError:
                continue
            if pid == os.getpid():
                continue
            owns_device = False
            for fd_path in glob.glob(f'{proc_dir}/fd/*'):
                try:
                    if stat.S_ISCHR(os.stat(fd_path).st_mode) and os.stat(fd_path).st_rdev == target_rdev:
                        owns_device = True
                        break
                except OSError:
                    continue
            if not owns_device:
                continue
            try:
                with open(f'{proc_dir}/comm', 'r', encoding='utf-8', errors='replace') as f:
                    command = f.read().strip()
            except OSError:
                command = '<unreadable>'
            try:
                with open(f'{proc_dir}/cmdline', 'rb') as f:
                    cmdline = f.read(4096).replace(b'\0', b' ').decode('utf-8', errors='replace').strip()
            except OSError:
                cmdline = '<unreadable>'
            owners.append({'pid': pid, 'command': command, 'cmdline': cmdline})
        return sorted(owners, key=lambda item: item['pid'])

    def _log_device_ownership(self, device):
        owners = self._device_owners(device)
        if not owners:
            self._queue_log('info', f'V4L2_OWNERSHIP device={device} owners=none')
            return
        details = '; '.join(
            f'pid={owner["pid"]} command={owner["command"]} cmdline={owner["cmdline"]}'
            for owner in owners
        )
        self._queue_log(
            'warn',
            f'V4L2_OWNERSHIP_CONFLICT device={device} resolved={os.path.realpath(device)} owners=[{details}]. '
            'Stop the listed camera/ROS process or select a different stable /dev/v4l/by-id device; no process was terminated.',
        )

    def _video_name(self, device):
        resolved = os.path.realpath(device)
        base = os.path.basename(resolved)
        path = f'/sys/class/video4linux/{base}/name'
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return f.read().strip()
        except Exception:
            return ''

    def _is_platform_device(self, device):
        text = f'{device} {os.path.realpath(device)} {self._video_name(device)}'.lower()
        blocked = (
            'platform-bcm2835', 'bcm2835-codec', 'bcm2835-isp', 'rpi-hevc-dec',
            'rpivid', 'unicam', 'pispbe', 'pisp', 'v4l2-mem2mem', 'metadata',
            'codec', 'isp'
        )
        return any(token in text for token in blocked)

    def _has_usb_sysfs_ancestry(self, device):
        base = os.path.basename(os.path.realpath(device))
        current = os.path.realpath(f'/sys/class/video4linux/{base}/device')
        if not os.path.exists(current):
            return False
        while current and current != '/':
            if '/usb' in current.lower():
                return True
            parent = os.path.dirname(current)
            if parent == current:
                break
            current = parent
        return False

    def _is_usb_path(self, device):
        normalized = str(device).replace(chr(92), '/').lower()
        return '/dev/v4l/by-id/' in normalized or self._has_usb_sysfs_ancestry(device)

    def _discover_video_devices(self):
        devices = []
        patterns = ['/dev/v4l/by-id/*', '/dev/v4l/by-path/*usb*', '/dev/video*']
        if self.config['probe_platform_devices']:
            patterns.append('/dev/v4l/by-path/*')
        for pattern in patterns:
            for device in sorted(glob.glob(pattern)):
                if device not in devices:
                    devices.append(device)
        return devices

    def _stable_alias_for(self, device):
        normalized = str(device).replace(chr(92), '/')
        if '/dev/v4l/' in normalized:
            return device
        target = os.path.realpath(device)
        if not os.path.exists(target):
            return None
        alias_realpaths = {}
        for pattern in ('/dev/v4l/by-id/*', '/dev/v4l/by-path/*usb*'):
            for alias in glob.glob(pattern):
                alias_realpaths[alias] = os.path.realpath(alias)
        return select_stable_alias(target, alias_realpaths)

    def _effective_primary_device(self):
        """Resolve the configured device to a stable /dev/v4l alias when possible.

        A raw /dev/videoN name breaks after USB re-enumeration (the camera comes
        back as a different node). The by-id alias follows the physical camera,
        so recovery keeps working without operator intervention.
        """
        configured = self.config['camera_device']
        if not configured:
            return ''
        current = self._effective_primary
        if current and os.path.exists(current):
            return current
        alias = self._stable_alias_for(configured)
        if alias and alias != configured:
            if alias != current:
                self._queue_log(
                    'info',
                    f'V4L2_STABLE_ALIAS 采用稳定设备路径 {alias}（由 {configured} 解析）；'
                    'USB重新枚举后仍能自动跟随同一相机。',
                )
            self._effective_primary = alias
            return alias
        return current or configured

    def camera_candidates(self):
        primary = self._effective_primary_device()
        if primary:
            if os.path.exists(primary):
                # An explicitly configured capture node is exclusive. Do not append
                # by-id/by-path aliases or unrelated /dev/video* devices that resolve
                # to the same camera and would multiply recovery probes.
                return [primary]
            # The explicit node vanished (typically USB re-enumeration renamed
            # /dev/videoN). Fall back to discovery so the same camera is found
            # at its new node instead of retrying a dead path forever.
            self._warn_device_once(
                f'reenumerated:{primary}',
                f'显式摄像头节点 {primary} 已消失，回退自动发现以跟随重新枚举后的新节点。',
            )
            candidates = [primary]
            for device in self._discover_video_devices():
                if device not in candidates:
                    candidates.append(device)
            return candidates
        fallback = list(self.config['fallback_devices'])
        discovered = self._discover_video_devices()
        candidates = []
        seen_devices = set()
        for device in fallback + discovered:
            if not device:
                continue
            try:
                st = os.stat(device)
                identity = ('rdev', st.st_rdev)
            except OSError:
                identity = ('path', os.path.realpath(device))
            if identity not in seen_devices:
                seen_devices.add(identity)
                candidates.append(device)
        return candidates

    def _requested_modes(self):
        width = self.config['width']
        height = self.config['height']
        fps = self.config['fps']
        if self.config['pin_v4l2_mode']:
            return [('MJPG', width, height, fps)]
        modes = [
            ('MJPG', width, height, fps),
            ('MJPG', width, height, min(fps, 15.0)),
            ('MJPG', width, height, min(fps, 10.0)),
            ('YUYV', width, height, min(fps, 10.0)),
            ('', width, height, fps),
            ('', width, height, min(fps, 10.0)),
        ]
        if self.config['allow_mode_fallback']:
            for w, h, f in ((1280, 720, min(fps, 15.0)), (640, 480, min(fps, 30.0))):
                if (w, h) != (width, height):
                    modes.extend([('MJPG', w, h, f), ('YUYV', w, h, min(f, 10.0)), ('', w, h, f)])
        deduped = []
        for mode in modes:
            if mode not in deduped:
                deduped.append(mode)
        return deduped

    def _gstreamer_runtime_available(self):
        if self._gstreamer_probe is not None:
            return bool(self._gstreamer_probe.get('available'))
        build_info = cv2.getBuildInformation()
        build_info_support = bool(re.search(r'^\s*GStreamer:\s+YES', build_info, re.MULTILINE))
        registry_support = None
        try:
            registry_support = bool(
                cv2.videoio_registry.hasBackend(cv2.CAP_GSTREAMER)
            )
        except (AttributeError, TypeError):
            pass
        # Detection is advisory only. Plugin-style OpenCV builds and older
        # bindings can report incomplete build information; the real pipeline
        # open below remains the authoritative runtime test.
        available = registry_support if registry_support is not None else build_info_support
        self._gstreamer_probe = {
            'available': available,
            'opencv_support': build_info_support,
            'registry_support': registry_support,
            'probe': 'advisory_only',
        }
        if not available:
            self._queue_log(
                'warn',
                'OpenCV未报告GStreamer支持；仍将实际尝试显式MJPEG管线，失败后再回退严格OpenCV V4L2。',
            )
        return available

    def _query_v4l2_mode(self, device):
        tool = shutil.which('v4l2-ctl')
        if not tool:
            self._v4l2_ctl_probe = {'available': False, 'error': 'v4l2-ctl not found'}
            return None
        try:
            fmt = subprocess.run(
                [tool, '--device', device, '--get-fmt-video'], capture_output=True,
                text=True, timeout=3.0, check=False,
            )
            parm = subprocess.run(
                [tool, '--device', device, '--get-parm'], capture_output=True,
                text=True, timeout=3.0, check=False,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            self._v4l2_ctl_probe = {'available': True, 'error': f'{type(exc).__name__}: {exc}'}
            return None
        combined = fmt.stdout + '\n' + fmt.stderr
        width_match = re.search(r'Width/Height\s*:\s*(\d+)\s*/\s*(\d+)', combined)
        fourcc_match = re.search(r"Pixel Format\s*:\s*'([^']+)'", combined)
        fps_text = parm.stdout + '\n' + parm.stderr
        fps_match = re.search(r'Frames per second\s*:\s*([0-9.]+)', fps_text)
        if fmt.returncode != 0 or parm.returncode != 0 or not (width_match and fourcc_match and fps_match):
            self._v4l2_ctl_probe = {
                'available': True,
                'error': f'query/parse failed fmt_rc={fmt.returncode} parm_rc={parm.returncode}',
            }
            return None
        mode = (
            int(width_match.group(1)), int(width_match.group(2)),
            float(fps_match.group(1)), fourcc_match.group(1),
        )
        self._v4l2_ctl_probe = {'available': True, 'mode': mode}
        return mode

    def _reset_v4l2_device(self, device):
        """Best-effort USB device reset via sysfs after a failed V4L2 session.

        After cap.release() following a select() timeout, the UVC kernel driver
        may leave the device in a state where the next open() hangs.  Toggling
        the USB port's 'authorized' attribute forces a full re-enumeration.
        This requires write access to /sys (typically root or udev rule).
        """
        try:
            real = os.path.realpath(device)
            # /sys/class/video4linux/video0/device -> USB interface sysfs path
            sysfs_device = f'/sys/class/video4linux/{os.path.basename(real)}/device'
            if not os.path.isdir(sysfs_device):
                return
            # Walk up to the USB device level (parent of the interface)
            usb_interface = os.path.realpath(sysfs_device)
            usb_device = os.path.dirname(usb_interface)
            authorized = os.path.join(usb_device, 'authorized')
            if not os.path.isfile(authorized):
                return
            deauthorized = False
            try:
                with open(authorized, 'w') as f:
                    f.write('0')
                deauthorized = True
                time.sleep(0.3)
            finally:
                # A camera left at authorized=0 stays off the bus until replug
                # or reboot. Re-authorize unconditionally, with retries, so a
                # failed toggle can never strand the device.
                if deauthorized:
                    for attempt in range(3):
                        try:
                            with open(authorized, 'w') as f:
                                f.write('1')
                            break
                        except OSError:
                            if attempt == 2:
                                self._queue_log(
                                    'error',
                                    f'V4L2_USB_RESET_REAUTH_FAILED device={device} sysfs={usb_device}; '
                                    '相机可能停留在未授权状态，请拔插USB或重启恢复。',
                                )
                            else:
                                time.sleep(0.5)
            self._queue_log('info', f'V4L2_USB_RESET device={device} sysfs={usb_device}')
        except (OSError, PermissionError) as exc:
            self._queue_log(
                'warn',
                f'V4L2_USB_RESET_SKIPPED device={device} reason={type(exc).__name__}: {exc}',
            )

    def _capture_backends(self):
        if self.v4l2_capture_backend == 'gstreamer':
            return ('gstreamer',)
        if self.v4l2_capture_backend == 'opencv':
            return ('opencv',)
        return ('gstreamer', 'opencv')

    def configure_camera(self, cap, fourcc, width, height, fps):
        # NB: deliberately no buffer-size override here — forcing a REQBUFS
        # reallocation destabilises this UVC camera (see contract test).
        if fourcc:
            cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*fourcc))
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        cap.set(cv2.CAP_PROP_FPS, fps)

    def _actual_mode(self, cap):
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
        fourcc = _fourcc_to_str(cap.get(cv2.CAP_PROP_FOURCC) or 0)
        return width, height, fps, fourcc

    def _arm_native_call(self, stage, timeout_s, device=None, backend=None, call_kind=None):
        now = time.monotonic()
        with self._state_lock:
            self._native_call_seq += 1
            token = self._native_call_seq
            self._native_call_token = token
            self._native_call_stage = str(stage)
            self._native_call_started_t = now
            self._native_call_deadline_t = now + float(timeout_s)
            self._native_call_device = str(device) if device is not None else self.active_device
            self._native_call_backend = str(backend) if backend is not None else None
            self._native_call_kind = str(call_kind) if call_kind is not None else None
            return token

    def _disarm_native_call(self, token):
        with self._state_lock:
            if self._native_call_token != token or self._native_watchdog_firing:
                return
            self._native_call_token = None
            self._native_call_stage = None
            self._native_call_started_t = None
            self._native_call_deadline_t = None
            self._native_call_device = None
            self._native_call_backend = None
            self._native_call_kind = None

    @staticmethod
    def _native_timeout_exit_code(backend, call_kind):
        if backend == 'gstreamer':
            return EXIT_GSTREAMER_OPEN_TIMEOUT if call_kind == 'open' else EXIT_GSTREAMER_READ_TIMEOUT
        if backend == 'opencv':
            return EXIT_OPENCV_OPEN_TIMEOUT if call_kind == 'open' else EXIT_OPENCV_READ_TIMEOUT
        return EXIT_PICAMERA2_TIMEOUT

    def _check_native_call_watchdog(self):
        now = time.monotonic()
        with self._state_lock:
            if self._native_call_token is None:
                return
            if now < self._native_call_deadline_t:
                return
            self._native_watchdog_firing = True
            token = self._native_call_token
            stage = self._native_call_stage
            device = self._native_call_device
            backend = self._native_call_backend
            call_kind = self._native_call_kind
            started = self._native_call_started_t
            generation = self._generation

        elapsed = max(0.0, now - started)
        exit_code = self._native_timeout_exit_code(backend, call_kind)
        try:
            owners = self._device_owners(device) if device and backend in ('gstreamer', 'opencv') else []
        except Exception:
            owners = []
        owner_text = (
            ';'.join(
                f'pid={owner["pid"]},command={owner["command"]},cmdline={owner["cmdline"]}'
                for owner in owners
            ) or 'none'
        )
        text = (
            f'NATIVE_CAMERA_TIMEOUT stage={stage} backend={backend} kind={call_kind} device={device} '
            f'elapsed_s={elapsed:.3f} token={token} generation={generation} pid={os.getpid()} '
            f'owners=[{owner_text}] exit_code={exit_code}; exiting for supervised restart\n'
        )
        try:
            os.write(2, text.encode('utf-8', errors='replace'))
        finally:
            os._exit(exit_code)

    def _watched_native_call(
        self, stage, timeout_s, call, device=None, backend=None, call_kind=None,
    ):
        token = self._arm_native_call(
            stage, timeout_s, device=device, backend=backend, call_kind=call_kind,
        )
        try:
            return call()
        finally:
            self._disarm_native_call(token)

    def _watched_v4l2_read(self, cap, stage, device=None, backend=None):
        return self._watched_native_call(
            stage,
            self.config['native_read_timeout_s'],
            cap.read,
            device=device,
            backend=backend,
            call_kind='read',
        )

    def _probe_frame(self, cap, device=None, backend=None):
        required = max(1, self.config['probe_warmup_frames'])
        consecutive = 0
        last_frame = None
        attempts = required
        for _ in range(attempts):
            if self._worker_stop.is_set():
                break
            with self._state_lock:
                if not self.requested_active:
                    break
            ret, frame = self._watched_v4l2_read(
                cap, f'FIRST_FRAME_{str(backend).upper()}', device=device, backend=backend,
            )
            if ret and frame is not None and frame.size > 0:
                last_frame = frame
                consecutive += 1
                if consecutive >= required:
                    return True, last_frame
            else:
                consecutive = 0
                last_frame = None
        return False, None

    def _try_open_device(self, device):
        self._log_device_ownership(device)
        for capture_backend in self._capture_backends():
            if capture_backend == 'gstreamer':
                self._gstreamer_runtime_available()
            for fourcc, width, height, fps in self._requested_modes():
                if self._worker_stop.is_set():
                    return None, '', None
                with self._state_lock:
                    if not self.requested_active:
                        return None, '', None
                backend_name = 'GSTREAMER' if capture_backend == 'gstreamer' else 'OPENCV_V4L2'
                self._queue_log(
                    'info',
                    f'PROBING_V4L2 device={device} backend={backend_name} '
                    f'mode={fourcc or "driver"}/{width}x{height}@{fps:.1f}',
                )
                self._queue_status(f'OPENING_{backend_name}', requires_active=True)
                if capture_backend == 'gstreamer':
                    pipeline = build_gstreamer_pipeline(device, width, height, fps)
                    self._queue_log('info', f'GSTREAMER_PIPELINE {pipeline}')
                    open_call = lambda: cv2.VideoCapture(pipeline, cv2.CAP_GSTREAMER)
                else:
                    open_call = lambda: cv2.VideoCapture(device, cv2.CAP_V4L2)
                cap = self._watched_native_call(
                    f'OPENING_{backend_name}', self.config['native_open_timeout_s'],
                    open_call, device=device, backend=capture_backend, call_kind='open',
                )
                self._queue_log('info', f'OPENING_{backend_name}_END opened={cap.isOpened()}')
                if not cap.isOpened():
                    cap.release()
                    continue
                if capture_backend == 'opencv':
                    self.configure_camera(cap, fourcc, width, height, fps)
                self._queue_status('WAITING_FIRST_FRAME', requires_active=True)
                ok, frame = self._probe_frame(cap, device=device, backend=capture_backend)
                driver_mode = self._query_v4l2_mode(device)
                if capture_backend == 'gstreamer':
                    # Exact source caps make negotiation fail rather than silently
                    # selecting a lower UVC mode. v4l2-ctl, when installed, provides
                    # an independent kernel-side confirmation after STREAMON.
                    actual = driver_mode or (
                        frame.shape[1] if frame is not None else 0,
                        frame.shape[0] if frame is not None else 0,
                        fps,
                        'MJPG',
                    )
                else:
                    actual = driver_mode or self._actual_mode(cap)
                actual_w, actual_h, actual_fps, actual_fourcc = actual
                issues = validate_capture_mode(
                    (fourcc or 'MJPG', width, height, fps),
                    (actual_w, actual_h, actual_fps, actual_fourcc),
                    frame.shape if frame is not None else None,
                    self.config['fps_tolerance'],
                ) if self.config['strict_mode'] else []
                if ok and not issues:
                    mode = (
                        f'{backend_name}/{actual_fourcc} {actual_w}x{actual_h}@{actual_fps:.1f}fps '
                        f'requested={fourcc or "driver"} {width}x{height}@{fps:.1f}'
                    )
                    self._last_good_v4l2_mode = (fourcc, width, height, fps)
                    self._actual_capture = (actual_w, actual_h, actual_fps, actual_fourcc)
                    self._active_capture_backend = capture_backend
                    self._queue_log('info', f'MODE_VALIDATED {mode}')
                    return cap, mode, frame
                if issues:
                    self._last_error = 'MODE_REJECTED ' + ','.join(issues)
                    self._queue_status(
                        f'MODE_REJECTED requested={fourcc or "driver"}/{width}x{height}@{fps:.1f} '
                        f'actual={actual_fourcc}/{actual_w}x{actual_h}@{actual_fps:.1f} '
                        f'issues={";".join(issues)}',
                        requires_active=True,
                    )
                    self._queue_log('error', self._last_error)
                cap.release()
                # After releasing a V4L2 capture that experienced select()
                # timeout, the UVC kernel driver may need time to fully reset.
                # Without this cooldown the next cv2.VideoCapture() can hang
                # indefinitely in the V4L2 open/ioctl path.
                self._queue_log(
                    'info',
                    f'V4L2_COOLDOWN device={device} delay=1.5s'
                    f' (allowing UVC driver to reset after failed session)',
                )
                time.sleep(1.5)
                self._reset_v4l2_device(device)
        return None, '', None

    def _try_open_picamera2(self):
        if self.backend_mode == 'auto' and not self.config['enable_picamera2_fallback']:
            self._warn_device_once('picamera2_fallback_disabled', '自动模式已禁用Picamera2回退。')
            return False
        self._queue_log('info', 'PICAMERA2_IMPORTING')
        try:
            from picamera2 import Picamera2
        except Exception as exc:
            self._warn_device_once(
                'picamera2_import_failed',
                f'Picamera2导入失败: {type(exc).__name__}: {exc}; python={sys.executable}。'
                '请确认ROS节点使用的Python环境已安装python3-picamera2。',
            )
            self._queue_status('ERROR backend=picamera2 stage=IMPORT', requires_active=True)
            return False
        camera_index = self.config['picamera2_camera_index']
        width = self.config['width']
        height = self.config['height']
        fps = self.config['fps']
        picam2 = None
        try:
            self._queue_log('info', 'PICAMERA2_ENUMERATING')
            camera_info = Picamera2.global_camera_info()
            if not camera_info:
                self._log_open_failure('libcamera未检测到CSI传感器；请检查排线、接口和设备树配置')
                return False
            if camera_index < 0 or camera_index >= len(camera_info):
                self._log_open_failure(f'Picamera2索引{camera_index}无效；检测到{len(camera_info)}个摄像头')
                return False
            self._queue_log('info', f'PICAMERA2_CONSTRUCTING index={camera_index}')
            picam2 = self._watched_native_call(
                'OPENING_PICAMERA2',
                self.config['native_open_timeout_s'],
                lambda: Picamera2(camera_index),
                device=f'picamera2:{camera_index}',
                backend='picamera2',
                call_kind='open',
            )
            self._queue_log('info', f'PICAMERA2_CONFIGURING {width}x{height}@{fps:.1f}')
            config = picam2.create_video_configuration(
                main={'size': (width, height), 'format': 'RGB888'},
                controls={'FrameRate': fps},
                buffer_count=4,
            )
            picam2.configure(config)
            self._queue_log('info', 'PICAMERA2_STARTING')
            picam2.start()
            self._queue_log('info', 'PICAMERA2_WAITING_FIRST_FRAME')
            frame = self._watched_native_call(
                'FIRST_FRAME_PICAMERA2',
                self.config['native_read_timeout_s'],
                lambda: picam2.capture_array('main'),
                device=f'picamera2:{camera_index}',
                backend='picamera2',
                call_kind='read',
            )
            if frame is None or frame.size == 0:
                raise RuntimeError('Picamera2未返回图像')
            self.picam2 = picam2
            self.camera_backend = 'picamera2'
            self.active_device = f'picamera2:{camera_index}'
            self.active_mode = f'Picamera2/RGB888 {frame.shape[1]}x{frame.shape[0]}@{fps:.1f}fps'
            self.streaming = True
            self._queue_log('info', f'树莓派CSI摄像头已唤醒: {self.active_device} ({self.active_mode})')
            self._queue_status(f'OK device={self.active_device} {self.active_mode}', requires_active=True)
            return True
        except Exception as exc:
            if picam2 is not None:
                try:
                    picam2.stop()
                except Exception:
                    pass
                try:
                    picam2.close()
                except Exception:
                    pass
            self._log_open_failure(f'Picamera2打开失败: {exc}')
            return False

    def _capture_frame(self):
        if self.camera_backend == 'picamera2' and self.picam2 is not None:
            frame = self._watched_native_call(
                'STREAM_READ_PICAMERA2',
                self.config['native_read_timeout_s'],
                lambda: self.picam2.capture_array('main'),
                device=self.active_device,
                backend='picamera2',
                call_kind='read',
            )
            if frame is None or frame.size == 0:
                return False, frame
            return True, frame
        if self.camera_backend == 'v4l2' and self.cap is not None and self.cap.isOpened():
            backend = self._active_capture_backend or self.v4l2_capture_backend
            return self._watched_v4l2_read(
                self.cap, f'STREAM_READ_{str(backend).upper()}',
                device=self.active_device, backend=backend,
            )
        return False, None

    def _worker_state_changed(self, generation):
        with self._state_lock:
            return generation != self._generation or not self.requested_active

    def _wait_for_worker_state_change(self, timeout, generation):
        if self._worker_wake.wait(timeout):
            self._worker_wake.clear()
        return self._worker_stop.is_set() or self._worker_state_changed(generation)

    def _wait_for_stable_device(self, device, generation):
        # Consume any residual wake signal from a previous retry, switch_callback,
        # or initial activation so it does not falsely abort the first stability
        # interval.  The real cancellation criteria (_worker_stop, generation
        # change, requested_active going False) are checked explicitly below.
        self._worker_wake.clear()
        expected = None
        checks = self.config['device_stable_checks']
        interval = self.config['device_stable_interval_s']
        # 'checks' identity samples separated by 'checks - 1' intervals of
        # 'interval' seconds each.  Default: 4 samples, 3 × 0.5 s ≈ 1.5 s.
        for index in range(checks):
            if self._worker_stop.is_set() or self._worker_state_changed(generation):
                return None
            identity = stable_device_identity(device)
            if identity is None or (expected is not None and identity != expected):
                return None
            expected = identity
            if index + 1 < checks and self._wait_for_worker_state_change(interval, generation):
                return None
        self._last_stable_device_identity = f'{expected[0]}:{expected[1]}'
        return expected

    def open_camera(self, force=False, generation=None):
        if self.camera_backend == 'picamera2' and self.picam2 is not None:
            return True
        if self.camera_backend == 'v4l2' and self.cap is not None and self.cap.isOpened():
            return True
        now = time.monotonic()
        if generation is None:
            with self._state_lock:
                generation = self._generation
        if not force and now - self.last_open_attempt < self.config['retry_interval_s']:
            return False
        self.last_open_attempt = now
        self._open_attempt_count += 1

        # Explicit backends are exclusive. This avoids probing Raspberry Pi ISP/
        # codec nodes when the operator deliberately selected the CSI pipeline.
        if self.backend_mode == 'picamera2':
            if self._try_open_picamera2():
                return True
            return self._mark_camera_unavailable('Picamera2/CSI不可用；请查看上方具体启动阶段和错误。')

        primary = self._effective_primary_device()
        explicit_device = os.path.realpath(primary) if primary else ''
        candidates = self.camera_candidates()
        usable_candidates = []
        for device in candidates:
            if not os.path.exists(device):
                self._warn_device_once(f'missing:{device}', f'跳过不存在摄像头设备: {self._device_info(device)}')
                continue
            # An explicitly configured device is an operator assertion. Probe it
            # directly instead of rejecting it through best-effort USB/sysfs
            # heuristics, which can be incomplete in containers or overlays.
            if primary and os.path.realpath(device) == explicit_device:
                if self._wait_for_stable_device(device, generation) is None:
                    self._warn_device_once(
                        f'unstable:{device}',
                        f'显式V4L2设备尚未稳定或权限未就绪，继续等待: {self._device_info(device)}',
                    )
                    continue
                usable_candidates.append(device)
                self._queue_log('info', f'使用显式V4L2设备，不应用自动发现过滤: {self._device_info(device)}')
                continue
            if self._is_platform_device(device):
                self._warn_device_once(
                    f'platform:{device}',
                    f'跳过树莓派内部平台V4L2节点: {self._device_info(device)} name={self._video_name(device)}',
                )
                continue
            if self._is_usb_path(device) or self.config['probe_platform_devices']:
                usable_candidates.append(device)
            else:
                self._warn_device_once(
                    f'non_usb:{device}',
                    f'跳过非USB自动发现节点: {self._device_info(device)} name={self._video_name(device)}',
                )

        self._last_usable_candidates = list(usable_candidates)

        if self.backend_mode == 'auto' and not self.config['camera_device'] and self._try_open_picamera2():
            return True

        if now - self.last_failure_log >= max(1.0, self.config['failure_log_interval_s']):
            self._queue_log('info', f'可用USB V4L2摄像头候选设备: {usable_candidates}')
        for device in usable_candidates:
            info = self._device_info(device)
            cap, mode, probe_frame = self._try_open_device(device)
            if cap is not None:
                self.cap = cap
                self.camera_backend = 'v4l2'
                self.active_device = device
                self.active_mode = mode
                self.streaming = True
                self._stream_failures = 0
                self._last_error = ''
                self._fps_degraded = False
                self._frame_times.clear()
                self._analysis_publish_times.clear()
                self._analysis_publish_fps = 0.0
                self._measured_fps = 0.0
                if probe_frame is not None:
                    with self._state_lock:
                        if self.requested_active:
                            self._latest_frame = probe_frame
                            self._latest_frame_generation = self._generation
                            self._latest_frame_seq += 1
                            now = time.monotonic()
                            self._last_good_frame_t = now
                            self._frame_times.append(now)
                if self._had_stream_failure:
                    self._successful_recoveries += 1
                    self._had_stream_failure = False
                self._disable_usb_autosuspend(device)
                self._queue_log('info', f'摄像头已唤醒: {device} ({mode})')
                self._queue_status(f'OK device={device} {mode}', requires_active=True)
                return True
            self._warn_device_once(f'v4l2_failed:{device}', f'V4L2设备无法读取图像: {info}')

        if self.backend_mode == 'auto' and self.config['camera_device'] and self._try_open_picamera2():
            return True

        detail = ('USB V4L2摄像头不可用。' if self.backend_mode == 'v4l2'
                  else 'USB V4L2与Picamera2/CSI均不可用。')
        return self._mark_camera_unavailable(detail)

    def _usb_sysfs_device_dir(self, device):
        """Walk from a /dev/videoN node up to its USB device sysfs directory."""
        try:
            base = os.path.basename(os.path.realpath(device))
            current = os.path.realpath(f'/sys/class/video4linux/{base}/device')
            for _ in range(6):
                if os.path.isfile(os.path.join(current, 'idVendor')):
                    return current
                parent = os.path.dirname(current)
                if parent == current:
                    return None
                current = parent
        except OSError:
            return None
        return None

    def _disable_usb_autosuspend(self, device):
        """Confirm autosuspend is disabled; otherwise best-effort pin to 'on'.

        UVC can change control back to 'auto'. A negative autosuspend delay
        still disables autosuspend, even when this unprivileged process
        cannot write to sysfs. Honour either effective udev policy.
        """
        try:
            current = self._usb_sysfs_device_dir(device)
            if not current:
                return
            control = os.path.join(current, 'power', 'control')
            if not os.path.isfile(control):
                return
            with open(control, 'r', encoding='ascii') as handle:
                if handle.read().strip() == 'on':
                    return
            delay_path = os.path.join(current, 'power', 'autosuspend_delay_ms')
            try:
                with open(delay_path, 'r', encoding='ascii') as handle:
                    delay_ms = int(handle.read().strip())
            except (OSError, ValueError):
                delay_ms = None
            if delay_ms is not None and delay_ms < 0:
                self._queue_log(
                    'info', f'USB_AUTOSUSPEND_ALREADY_DISABLED device={device} '
                    f'autosuspend_delay_ms={delay_ms} sysfs={current}',
                )
                return
            with open(control, 'w', encoding='ascii') as handle:
                handle.write('on')
            self._queue_log('info', f'USB_AUTOSUSPEND_DISABLED device={device} sysfs={current}')
        except (OSError, PermissionError) as exc:
            self._warn_device_once(
                f'autosuspend:{device}',
                f'USB_AUTOSUSPEND_SKIPPED device={device} reason={type(exc).__name__}: {exc}'
                '（请检查相机专用udev规则中的 power/control=on 或 autosuspend_delay_ms=-1 设置）',
            )

    def _usbdevfs_reset(self, device):
        """Request a protocol-level reset; this does not cut VBUS or prove
        capture recovery. Needs write access to
        /dev/bus/usb/BBB/DDD (udev rule or root)."""
        try:
            usb_dir = self._usb_sysfs_device_dir(device)
            if not usb_dir:
                return False
            with open(os.path.join(usb_dir, 'busnum'), 'r', encoding='ascii') as handle:
                bus = int(handle.read().strip())
            with open(os.path.join(usb_dir, 'devnum'), 'r', encoding='ascii') as handle:
                dev = int(handle.read().strip())
            node = f'/dev/bus/usb/{bus:03d}/{dev:03d}'
            import fcntl
            USBDEVFS_RESET = 21780  # _IO('U', 20)
            fd = os.open(node, os.O_WRONLY)
            try:
                fcntl.ioctl(fd, USBDEVFS_RESET, 0)
            finally:
                os.close(fd)
            self._queue_log('info', f'USBDEVFS_RESET_OK device={device} node={node}')
            return True
        except (OSError, PermissionError, ValueError, ImportError) as exc:
            self._queue_log(
                'warn',
                f'USBDEVFS_RESET_SKIPPED device={device} reason={type(exc).__name__}: {exc}',
            )
            return False

    def _power_cycle_usb_ports(self):
        """Refuse the legacy shared-power recovery path, even when requested.

        Pi 4 USB-A power is shared with other peripherals. A capture worker
        cannot establish an actuator maintenance lock, and a successful hub
        command does not establish that the camera recovered.
        """
        self._warn_device_once(
            'shared-usb-power-disabled',
            'USB_SHARED_POWER_RECOVERY_DISABLED：采集节点不自动切断共享USB供电；'
            '相机重新枚举后会继续尝试采集。',
        )
        return False

    def _maybe_recover_usb(self):
        """Rate-limited, device-only reset after repeated capture failures.

        A missing device must re-enumerate before it can be reset or opened.
        Shared hub power and the PCI controller are not changed here.
        """
        if not self.config['usb_recovery_enabled']:
            return
        if self._open_fail_streak < self.config['usb_recovery_after_failures']:
            return
        now = time.monotonic()
        if now - self._last_usb_recovery_t < self.config['usb_recovery_min_interval_s']:
            return
        self._last_usb_recovery_t = now
        candidates = [
            device for device in self._last_usable_candidates
            if os.path.exists(device)
        ]
        if candidates:
            self._queue_log(
                'warn',
                f'USB_RECOVERY stage=device_reset streak={self._open_fail_streak} devices={candidates}',
            )
            for device in candidates:
                self._usbdevfs_reset(device)
            return
        self._last_error = 'USB_DEVICE_NOT_ENUMERATED'
        self._warn_device_once(
            'usb-device-not-enumerated',
            'USB_DEVICE_NOT_ENUMERATED：当前没有可打开的USB相机节点；'
            '继续等待设备识别，不执行共享USB断电。',
        )

    def _mark_camera_unavailable(self, detail):
        self.cap = None
        self.picam2 = None
        self.camera_backend = None
        self.active_device = None
        self.active_mode = ''
        self._actual_capture = None
        self._active_capture_backend = None
        self._measured_fps = 0.0
        self._frame_times.clear()
        self._fps_degraded = False
        self._analysis_publish_times.clear()
        self._analysis_publish_fps = 0.0
        if self._last_error == 'LOW_MEASURED_FPS':
            self._last_error = ''
        self.streaming = False
        self._log_open_failure(detail)
        return False

    def close_camera(self, publish_status=True):
        had_camera = self.camera_backend is not None or self.cap is not None or self.picam2 is not None
        if self.cap is not None:
            try:
                self.cap.release()
            except Exception:
                pass
        self.cap = None
        if self.picam2 is not None:
            try:
                self.picam2.stop()
            except Exception:
                pass
            try:
                self.picam2.close()
            except Exception:
                pass
        self.picam2 = None
        self.camera_backend = None
        self.streaming = False
        self._stream_failures = 0
        self.active_device = None
        self.active_mode = ''
        self._actual_capture = None
        self._active_capture_backend = None
        self._measured_fps = 0.0
        self._frame_times.clear()
        if had_camera:
            self._queue_log('info', '摄像头已释放')
        if publish_status:
            self._queue_status('IDLE camera_released')

    def switch_callback(self, msg):
        desired = bool(msg.data)
        if self.config['keep_active_when_system_off']:
            desired = True
        with self._state_lock:
            if desired == self.requested_active:
                return
            self.requested_active = desired
            self._generation += 1
            self._latest_frame = None
            self._latest_frame_generation = -1
            if not desired:
                self._pending_status = None
        self._worker_wake.set()
        if not desired:
            self._publish_status('IDLE system_off')

    def _capture_worker(self):
        schedule = camera_retry_schedule(self.config['retry_interval_s'], self.config['retry_max_s'])
        retry_index = 0
        try:
            while not self._worker_stop.is_set():
                with self._state_lock:
                    active = self.requested_active
                    generation = self._generation
                if not active:
                    self.close_camera(publish_status=False)
                    self._worker_wake.wait(0.5)
                    self._worker_wake.clear()
                    retry_index = 0
                    continue
                if self.camera_backend is None:
                    # Clear residual wake before entering open_camera so the
                    # stable gate inside it is not falsely cancelled by a
                    # leftover signal from a previous retry or switch_callback.
                    self._worker_wake.clear()
                    if not self.open_camera(force=True, generation=generation):
                        self._open_fail_streak += 1
                        self._maybe_recover_usb()
                        delay = schedule[min(retry_index, len(schedule) - 1)]
                        self._queue_status(
                            f'WAITING_FOR_CAMERA retry_in={delay:.2f}s',
                            generation=generation,
                            requires_active=True,
                        )
                        self._worker_wake.wait(delay)
                        self._worker_wake.clear()
                        retry_index = min(retry_index + 1, len(schedule) - 1)
                        continue
                    self._open_fail_streak = 0
                    with self._state_lock:
                        cancelled = generation != self._generation or not self.requested_active
                    if cancelled:
                        self.close_camera(publish_status=False)
                        continue
                try:
                    ret, frame = self._capture_frame()
                except Exception as exc:
                    ret, frame = False, None
                    failure_class = classify_camera_failure(
                        exc, device_exists=bool(self.active_device and os.path.exists(self.active_device))
                    )
                    self._last_error = f'{failure_class} {type(exc).__name__}: {exc}'
                    if failure_class == 'DEVICE_REMOVED':
                        self._device_removed_count += 1
                    self._queue_log('error', self._last_error)
                with self._state_lock:
                    cancelled = generation != self._generation or not self.requested_active
                    if ret and frame is not None and frame.size > 0 and not cancelled:
                        self._stream_failures = 0
                        retry_index = 0
                        now = time.monotonic()
                        self._last_good_frame_t = now
                        self._frame_times.append(now)
                        if len(self._frame_times) >= 2:
                            elapsed = self._frame_times[-1] - self._frame_times[0]
                            if elapsed > 0:
                                self._measured_fps = (len(self._frame_times) - 1) / elapsed
                        self._latest_frame = frame
                        self._latest_frame_generation = generation
                        self._latest_frame_seq += 1
                if cancelled:
                    self.close_camera(publish_status=False)
                elif not ret or frame is None or frame.size == 0:
                    device_exists = bool(self.active_device and os.path.exists(self.active_device))
                    failure_class = classify_camera_failure(None, device_exists=device_exists)
                    if failure_class == 'DEVICE_REMOVED':
                        self._device_removed_count += 1
                        self._stream_failures = self.config['stream_failure_threshold']
                    else:
                        self._stream_failures += 1
                    if self._stream_failures < self.config['stream_failure_threshold']:
                        continue
                    self._stream_failures = 0
                    with self._state_lock:
                        self._latest_frame = None
                        self._latest_frame_generation = -1
                    self._had_stream_failure = True
                    self._queue_status(
                        f'{failure_class} retry_required', generation=generation, requires_active=True
                    )
                    reason = ('摄像头读取失败，将重新打开已配置设备'
                              if self.config['camera_device'] else
                              '摄像头读取失败，将重新发现设备')
                    self._log_open_failure(reason)
                    self.close_camera(publish_status=False)
                    delay = schedule[min(retry_index, len(schedule) - 1)]
                    retry_index = min(retry_index + 1, len(schedule) - 1)
                    self._queue_status(
                        f'WAITING_FOR_CAMERA retry_in={delay:.2f}s',
                        generation=generation,
                        requires_active=True,
                    )
                    self._worker_wake.wait(delay)
                    self._worker_wake.clear()
        finally:
            self.close_camera(publish_status=False)
            self._worker_exited.set()

    def timer_callback(self):
        if self._destroying or not rclpy.ok():
            return
        self._drain_worker_events()
        with self._state_lock:
            if (not self.requested_active or self._latest_frame is None or
                    self._latest_frame_generation != self._generation or
                    self._latest_frame_seq == self._published_frame_seq):
                return
            frame = self._latest_frame
            generation = self._generation
            sequence = self._latest_frame_seq
            previous_sequence = self._published_frame_seq
        stamp = self.get_clock().now().to_msg()
        if (
            frame.shape[1] == self.config['analysis_width']
            and frame.shape[0] == self.config['analysis_height']
        ):
            analysis = frame
        else:
            analysis = cv2.resize(
                frame,
                (self.config['analysis_width'], self.config['analysis_height']),
                interpolation=cv2.INTER_LINEAR,
            )
        analysis_msg = self.bridge.cv2_to_imgmsg(analysis, encoding='bgr8')
        analysis_msg.header.stamp = stamp
        analysis_msg.header.frame_id = self.config['pipeline_id']
        raw_msg = None
        if self.config['publish_full_resolution_raw'] and self.publisher_.get_subscription_count() > 0:
            raw_msg = self.bridge.cv2_to_imgmsg(frame, encoding='bgr8')
            raw_msg.header.stamp = stamp
            raw_msg.header.frame_id = 'camera_capture'
        preview_msg = None
        now = time.monotonic()
        preview_interval = (
            0.0
            if self.config['preview_fps'] == 0.0
            else 1.0 / self.config['preview_fps']
        )
        if (
            self.preview_publisher.get_subscription_count() > 0
            and now - self._last_preview_publish_t >= preview_interval
        ):
            if (
                analysis.shape[1] == self.config['preview_width']
                and analysis.shape[0] == self.config['preview_height']
            ):
                preview = analysis
            else:
                preview = cv2.resize(
                    analysis,
                    (self.config['preview_width'], self.config['preview_height']),
                    interpolation=cv2.INTER_LINEAR,
                )
            preview_msg = self.bridge.cv2_to_imgmsg(preview, encoding='bgr8')
            preview_msg.header.stamp = stamp
            preview_msg.header.frame_id = self.config['pipeline_id'] + ':preview'
            self._last_preview_publish_t = now
        with self._state_lock:
            if self._destroying or not self.requested_active or generation != self._generation:
                return
            self._published_frame_seq = sequence
            self._analysis_skipped_frames += max(0, sequence - previous_sequence - 1)
        if not rclpy.ok():
            return
        try:
            if raw_msg is not None:
                self.publisher_.publish(raw_msg)
            self.analysis_publisher.publish(analysis_msg)
            if preview_msg is not None:
                self.preview_publisher.publish(preview_msg)
        except Exception:
            return
        self.frame_seq = sequence
        publish_now = time.monotonic()
        self._analysis_publish_times.append(publish_now)
        if len(self._analysis_publish_times) >= 2:
            publish_elapsed = self._analysis_publish_times[-1] - self._analysis_publish_times[0]
            if publish_elapsed > 0:
                self._analysis_publish_fps = (len(self._analysis_publish_times) - 1) / publish_elapsed
        window_ready = len(self._frame_times) >= self.config['fps_measure_window']
        degrade_at = self.config['minimum_measured_fps']
        recover_at = degrade_at + 1.0
        if window_ready and self._measured_fps < degrade_at:
            if not self._fps_degraded:
                self._fps_degraded = True
                self._last_error = 'LOW_MEASURED_FPS'
                self._publish_status('DEGRADED_FPS')
        elif self._fps_degraded and self._measured_fps >= recover_at:
            self._fps_degraded = False
            if self._last_error == 'LOW_MEASURED_FPS':
                self._last_error = ''
            self._publish_status('OK')
        elif not self._fps_degraded:
            self._publish_status('OK')

    def destroy_node(self):
        try:
            self.get_logger().info('CAMERA_SHUTDOWN requested; waiting for capture worker release')
        except Exception:
            pass
        with self._state_lock:
            self._destroying = True
            self.requested_active = False
            self._generation += 1
            self._latest_frame = None
            self._latest_frame_generation = -1
        try:
            self.timer.cancel()
        except Exception:
            pass
        try:
            self.event_timer.cancel()
        except Exception:
            pass
        try:
            self.heartbeat_timer.cancel()
        except Exception:
            pass
        # Keep native_watchdog_timer armed until the capture worker has returned.
        # It is the only safe way to terminate a process stuck inside OpenCV/V4L2
        # without racing cap.release() against an in-flight native call.
        self._worker_stop.set()
        self._worker_wake.set()
        shutdown_timeout = (
            max(self.config['native_open_timeout_s'], self.config['native_read_timeout_s'])
            + self.config['native_watchdog_poll_s'] + 1.0
        )
        if self._worker.is_alive():
            self._worker_exited.wait(timeout=shutdown_timeout)
        worker_alive = self._worker.is_alive()
        if not worker_alive:
            self._worker.join(timeout=0.2)
            try:
                self.get_logger().info('CAMERA_SHUTDOWN capture worker exited; backend released')
            except Exception:
                pass
        else:
            # Normally an armed native watchdog exits the process before this path.
            # If there is no active guarded call, fail closed rather than returning
            # a live daemon process that may still own the V4L2 descriptor.
            with self._state_lock:
                native_active = self._native_call_token is not None
                stage = self._native_call_stage
            try:
                self.get_logger().error(
                    f'CAMERA_SHUTDOWN timeout after {shutdown_timeout:.2f}s '
                    f'worker_alive=true native_active={native_active} stage={stage}'
                )
            except Exception:
                pass
            if not native_active:
                os._exit(EXIT_OPENCV_READ_TIMEOUT)
        try:
            self.native_watchdog_timer.cancel()
        except Exception:
            pass
        with self._state_lock:
            self._pending_logs = []
            self._pending_status = None
        super().destroy_node()

    def __del__(self):
        # The capture worker exclusively owns native camera teardown. If it is
        # still blocked, releasing here would race the in-flight native call.
        worker = getattr(self, '_worker', None)
        if worker is not None and worker.is_alive():
            return
        cap = getattr(self, 'cap', None)
        if cap is not None:
            try:
                cap.release()
            except Exception:
                pass
        picam2 = getattr(self, 'picam2', None)
        if picam2 is not None:
            try:
                picam2.stop()
            except Exception:
                pass
            try:
                picam2.close()
            except Exception:
                pass


def main(args=None):
    node = None
    stop_requested = threading.Event()

    def request_stop(_signum, _frame):
        stop_requested.set()

    previous_sigint = signal.signal(signal.SIGINT, request_stop)
    previous_sigterm = signal.signal(signal.SIGTERM, request_stop)
    rclpy.init(args=args, signal_handler_options=SignalHandlerOptions.NO)
    try:
        node = CameraPublisher()
        while rclpy.ok() and not stop_requested.is_set():
            rclpy.spin_once(node, timeout_sec=0.2)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        if node is not None:
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
        signal.signal(signal.SIGINT, previous_sigint)
        signal.signal(signal.SIGTERM, previous_sigterm)


if __name__ == '__main__':
    main()
