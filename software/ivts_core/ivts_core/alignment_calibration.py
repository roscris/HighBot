"""Pure visual-to-stage calibration math and validation helpers."""
from dataclasses import dataclass
import math
import statistics
from typing import Iterable, Sequence


CALIBRATION_POSITIONING_MODES = frozenset(('AUTO', 'MANUAL_TEACH'))


def normalize_calibration_positioning_mode(value) -> str:
    mode = str(value or 'AUTO').strip().upper()
    if mode not in CALIBRATION_POSITIONING_MODES:
        raise ValueError(f'unsupported calibration positioning mode: {mode or "EMPTY"}')
    return mode


@dataclass(frozen=True)
class CalibrationPoint:
    point_id: str
    stage_x_mm: float
    image_x_px: float
    direction: int
    frame_count: int
    mad_px: float
    confidence: float


@dataclass(frozen=True)
class CalibrationThresholds:
    min_abs_slope: float = 0.5
    max_abs_slope: float = 500.0
    min_r_squared: float = 0.995
    max_rmse_px: float = 1.5
    max_abs_residual_px: float = 3.0
    max_repeatability_px: float = 1.5
    max_direction_slope_delta_fraction: float = 0.02
    max_point_mad_px: float = 1.25
    min_pixel_span_px: float = 30.0


def calibration_offsets() -> tuple[float, ...]:
    """Twenty-two samples: 11 forward, repeated turn point, 10 reverse."""
    return tuple(range(-5, 6)) + (5,) + tuple(range(4, -6, -1))


def median_and_mad(values: Sequence[float]) -> tuple[float, float]:
    if not values:
        raise ValueError('empty sample window')
    if not all(math.isfinite(float(v)) for v in values):
        raise ValueError('non-finite sample')
    center = float(statistics.median(values))
    mad = float(statistics.median(abs(float(v) - center) for v in values))
    return center, mad


def _linear_fit(points: Sequence[CalibrationPoint]) -> tuple[float, float, list[float]]:
    if len(points) < 3:
        raise ValueError('insufficient calibration points')
    xs = [float(p.stage_x_mm) for p in points]
    ys = [float(p.image_x_px) for p in points]
    if not all(math.isfinite(v) for v in xs + ys):
        raise ValueError('non-finite calibration point')
    x_mean = sum(xs) / len(xs)
    y_mean = sum(ys) / len(ys)
    sxx = sum((x - x_mean) ** 2 for x in xs)
    if sxx <= 1e-12:
        raise ValueError('insufficient stage span')
    slope = sum((x - x_mean) * (y - y_mean) for x, y in zip(xs, ys)) / sxx
    intercept = y_mean - slope * x_mean
    residuals = [y - (intercept + slope * x) for x, y in zip(xs, ys)]
    return slope, intercept, residuals


def needle_target_from_fit(
    image_dx_per_stage_mm: float,
    intercept_px: float,
    calibration_nominal_x0_mm: float,
    calibrated_width: int,
    edge_margin_px: float = 16.0,
) -> float:
    """Project the operator-confirmed needle-axis stage coordinate into image X."""
    needle_teach_stage_x0_mm = float(calibration_nominal_x0_mm)
    values = (
        float(image_dx_per_stage_mm),
        float(intercept_px),
        needle_teach_stage_x0_mm,
        float(calibrated_width),
        float(edge_margin_px),
    )
    if not all(math.isfinite(value) for value in values):
        raise ValueError('non-finite needle target input')
    if abs(values[0]) < 0.5:
        raise ValueError('invalid calibration slope for needle target')
    if calibrated_width <= 0 or edge_margin_px < 0 or 2 * edge_margin_px >= calibrated_width:
        raise ValueError('invalid calibrated image width or edge margin')
    target = intercept_px + image_dx_per_stage_mm * needle_teach_stage_x0_mm
    if not edge_margin_px <= target <= calibrated_width - edge_margin_px:
        raise ValueError(
            f'needle target {target:.3f}px outside calibrated image safety margin'
        )
    return float(target)


def evaluate_calibration(
    points: Iterable[CalibrationPoint],
    thresholds: CalibrationThresholds = CalibrationThresholds(),
) -> dict:
    pts = list(points)
    slope, intercept, residuals = _linear_fit(pts)
    ys = [p.image_x_px for p in pts]
    y_mean = sum(ys) / len(ys)
    sse = sum(r * r for r in residuals)
    sst = sum((y - y_mean) ** 2 for y in ys)
    r_squared = 1.0 - sse / sst if sst > 1e-12 else float('-inf')
    rmse = math.sqrt(sse / len(residuals))
    max_residual = max(abs(r) for r in residuals)
    pixel_span = max(ys) - min(ys)
    max_point_mad = max(p.mad_px for p in pts)

    forward = [p for p in pts if p.direction > 0]
    reverse = [p for p in pts if p.direction < 0]
    forward_slope, _, _ = _linear_fit(forward)
    reverse_slope, _, _ = _linear_fit(reverse)
    direction_delta = abs(forward_slope - reverse_slope) / max(abs(slope), 1e-12)

    repeated = {}
    for point in pts:
        key = round(point.stage_x_mm, 6)
        repeated.setdefault(key, []).append(point.image_x_px)
    repeatability = max(
        (max(values) - min(values) for values in repeated.values() if len(values) > 1),
        default=0.0,
    )

    checks = {
        'slope_range': thresholds.min_abs_slope <= abs(slope) <= thresholds.max_abs_slope,
        'pixel_span': pixel_span >= thresholds.min_pixel_span_px,
        'r_squared': r_squared >= thresholds.min_r_squared,
        'rmse': rmse <= thresholds.max_rmse_px,
        'max_residual': max_residual <= thresholds.max_abs_residual_px,
        'repeatability': repeatability <= thresholds.max_repeatability_px,
        'direction_agreement': direction_delta <= thresholds.max_direction_slope_delta_fraction,
        'direction_sign': forward_slope * slope > 0 and reverse_slope * slope > 0,
        'point_stability': max_point_mad <= thresholds.max_point_mad_px,
    }
    return {
        'passed': all(checks.values()),
        'image_dx_per_stage_mm': slope,
        'intercept_px': intercept,
        'r_squared': r_squared,
        'rmse_px': rmse,
        'max_abs_residual_px': max_residual,
        'pixel_span_px': pixel_span,
        'repeatability_px': repeatability,
        'forward_slope': forward_slope,
        'reverse_slope': reverse_slope,
        'direction_slope_delta_fraction': direction_delta,
        'max_point_mad_px': max_point_mad,
        'checks': checks,
        'residuals_px': residuals,
    }
