"""Pure camera-mode validation, pipeline, and retry helpers."""
import errno
import os
import stat
import time


def normalize_fourcc(value):
    text = str(value or '').strip().upper()
    return 'MJPG' if text in ('MJPG', 'MJPEG') else text


def validate_capture_mode(requested, actual, frame_shape, fps_tolerance=1.0):
    requested_fourcc, requested_w, requested_h, requested_fps = requested
    actual_w, actual_h, actual_fps, actual_fourcc = actual
    issues = []
    if normalize_fourcc(actual_fourcc) != normalize_fourcc(requested_fourcc):
        issues.append(f'fourcc={actual_fourcc or "UNKNOWN"}')
    if (int(actual_w), int(actual_h)) != (int(requested_w), int(requested_h)):
        issues.append(f'resolution={actual_w}x{actual_h}')
    if float(actual_fps) <= 0 or abs(float(actual_fps) - float(requested_fps)) > float(fps_tolerance):
        issues.append(f'fps={actual_fps:.3f}')
    if frame_shape is None or len(frame_shape) < 2 or tuple(frame_shape[:2]) != (int(requested_h), int(requested_w)):
        issues.append(f'frame_shape={frame_shape}')
    return issues


def build_gstreamer_pipeline(device, width, height, fps):
    """Build a low-latency UVC MJPEG -> BGR OpenCV appsink pipeline."""
    fps_numerator = int(round(float(fps) * 1000.0))
    fps_denominator = 1000
    return (
        f'v4l2src device={device} io-mode=2 do-timestamp=true ! '
        f'image/jpeg,width={int(width)},height={int(height)},'
        f'framerate={fps_numerator}/{fps_denominator} ! '
        'queue max-size-buffers=1 max-size-bytes=0 max-size-time=0 leaky=downstream ! '
        'jpegdec ! videoconvert ! video/x-raw,format=BGR ! '
        'appsink drop=true max-buffers=1 sync=false wait-on-eos=false'
    )


def gstreamer_pipeline_elements():
    return ('v4l2src', 'queue', 'jpegdec', 'videoconvert', 'appsink')


def camera_retry_schedule(initial_s=2.0, maximum_s=30.0):
    initial = max(0.5, float(initial_s))
    maximum = max(initial, float(maximum_s))
    values = [initial, max(initial, 3.0), max(initial, 5.0), max(initial, 8.0), max(initial, 15.0), maximum]
    deduped = []
    for value in values:
        value = min(maximum, value)
        if not deduped or abs(value - deduped[-1]) > 1e-9:
            deduped.append(value)
    return tuple(deduped)


def classify_camera_failure(exc=None, *, device_exists=True):
    """Classify physical removal separately from ordinary read failures."""
    if not device_exists:
        return 'DEVICE_REMOVED'
    if exc is None:
        return 'READ_FAILED'
    error_number = getattr(exc, 'errno', None)
    text = f'{type(exc).__name__}: {exc}'.lower()
    if error_number == errno.ENODEV or 'errno=19' in text or 'no such device' in text:
        return 'DEVICE_REMOVED'
    if isinstance(exc, TimeoutError) or 'timeout' in text:
        return 'NATIVE_TIMEOUT'
    return 'READ_FAILED'


def stable_device_identity(path):
    """Return a stable character-device identity when the configured path is usable."""
    try:
        info = os.stat(path)
    except OSError:
        return None
    if not stat.S_ISCHR(info.st_mode) or not os.access(path, os.R_OK | os.W_OK):
        return None
    return os.path.realpath(path), int(info.st_rdev)


def select_stable_alias(target_realpath, alias_realpaths):
    """Pick the best stable /dev/v4l alias resolving to the same device node.

    /dev/videoN names shuffle on USB re-enumeration; by-id/by-path symlinks
    follow the physical camera. Preference: by-id *-video-index0, then any
    by-id, then usb by-path entries. Returns None when nothing matches.
    """
    matches = [
        alias for alias, real in sorted(alias_realpaths.items())
        if real == target_realpath
    ]
    if not matches:
        return None

    def rank(alias):
        normalized = str(alias).replace('\\', '/')
        by_id = '/by-id/' in normalized
        index0 = normalized.endswith('-video-index0')
        if by_id and index0:
            tier = 0
        elif by_id:
            tier = 1
        else:
            tier = 2
        return (tier, normalized)

    return min(matches, key=rank)
