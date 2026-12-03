"""Shared linear-stage geometry and validation helpers.

Operator frame: facing the apparatus from the front photograph, LEFT is photo-left,
RIGHT is photo-right, and bottles are numbered 1,2,3,4 from left to right.
This is the reverse of the pre-2026-10-16 software/CAD viewing direction.
Stage X is measured from the operator-left support/stop contact plane. The tray's left
face is X=0 at the left physical end and X=240 at the right physical end.
Automatic motion stays inside the inward work envelope 24..216 mm.

CAD sync (02 tray v9 / 09 end-block v6 / 11 preview v14): the tray body is
still 232 mm, but the integral rack overhangs 14 mm past each end (260 mm
total) so the pinion at CAD X=226 keeps 3~4 teeth meshed at both mechanical
stops. Those overhangs do not move the stop contact planes; software 0/240
and 24/216 stay exactly as below.
"""
OPERATOR_COORDINATE_FRAME = 'operator_front_v1'
OPERATOR_DIRECTION_SIGN = -1
TEACH_SPEED_MIN_MM_S = 0.5
TEACH_SPEED_MAX_MM_S = 5.0

from dataclasses import dataclass
import math

# Teaching may leave the automatic soft envelope (the end slots sit exactly on
# its edge), but a taught coordinate must never come closer than this to the
# open-loop mechanical stops.
TEACH_MECHANICAL_GUARD_MM = 2.0
TEACH_MAX_OFFSET_MM = 15.0

# CAD-only reference. Not ROS parameters and not motion limits.
CAD_TRAY_BODY_LEN_MM = 232.0
CAD_RACK_OVERHANG_MM = 14.0
CAD_RACK_LEN_MM = CAD_TRAY_BODY_LEN_MM + 2.0 * CAD_RACK_OVERHANG_MM  # 260
CAD_PINION_X_MM = 226.0
CAD_RACK_MESH_HALF_WINDOW_MM = 7.0

# 28BYJ-48 gearbox + printed rack/pinion slack when the motor reverses.
# Extra steps run on reverse but must not change estimated_x0.
DEFAULT_REVERSE_BACKLASH_MM = 2.00


def reverse_backlash_steps(last_direction, logical_direction, backlash_mm, steps_per_mm) -> int:
    """Motor-only steps that close reverse slack before the tray itself moves."""
    try:
        last_d = int(last_direction) if last_direction is not None else None
        logical = int(logical_direction)
        backlash = float(backlash_mm)
        spm = float(steps_per_mm)
    except (TypeError, ValueError):
        return 0
    if last_d not in (-1, 1) or logical not in (-1, 1) or logical == last_d:
        return 0
    if not math.isfinite(backlash) or not math.isfinite(spm) or backlash <= 0 or spm <= 0:
        return 0
    return max(0, int(round(backlash * spm)))


@dataclass(frozen=True)
class StageGeometry:
    slot_count: int = 4
    slot_pitch_mm: float = 64.0
    left_work_x0_mm: float = 24.0
    right_work_x0_mm: float = 216.0
    soft_min_x0_mm: float = 24.0
    soft_max_x0_mm: float = 216.0
    mechanical_min_x0_mm: float = 0.0
    mechanical_max_x0_mm: float = 240.0
    endpoint_tolerance_mm: float = 0.5

    def validate(self) -> None:
        values = (
            self.slot_pitch_mm,
            self.left_work_x0_mm,
            self.right_work_x0_mm,
            self.soft_min_x0_mm,
            self.soft_max_x0_mm,
            self.mechanical_min_x0_mm,
            self.mechanical_max_x0_mm,
            self.endpoint_tolerance_mm,
        )
        if self.slot_count < 2 or not all(math.isfinite(v) for v in values):
            raise ValueError('invalid stage geometry values')
        if self.slot_pitch_mm <= 0 or self.endpoint_tolerance_mm <= 0:
            raise ValueError('stage pitch and tolerance must be positive')
        expected_span = (self.slot_count - 1) * self.slot_pitch_mm
        actual_span = self.right_work_x0_mm - self.left_work_x0_mm
        if abs(actual_span - expected_span) > 1e-6:
            raise ValueError('work-end span must equal (slot_count-1)*slot_pitch')
        if not (self.mechanical_min_x0_mm < self.soft_min_x0_mm <= self.left_work_x0_mm):
            raise ValueError('left work position must be inside the mechanical range')
        if not (self.right_work_x0_mm <= self.soft_max_x0_mm < self.mechanical_max_x0_mm):
            raise ValueError('right work position must be inside the mechanical range')

    def slot_target_x0(self, slot_idx: int) -> float:
        idx = int(slot_idx)
        if idx < 0 or idx >= self.slot_count:
            raise IndexError(f'stage slot out of range: {idx}')
        return self.right_work_x0_mm - idx * self.slot_pitch_mm

    def work_endpoint_x0(self, side: str) -> float:
        normalized = str(side).strip().upper()
        if normalized == 'LEFT':
            return self.left_work_x0_mm
        if normalized == 'RIGHT':
            return self.right_work_x0_mm
        raise ValueError(f'invalid stage side: {side}')

    def mechanical_endpoint_x0(self, side: str) -> float:
        normalized = str(side).strip().upper()
        if normalized == 'LEFT':
            return self.mechanical_min_x0_mm
        if normalized == 'RIGHT':
            return self.mechanical_max_x0_mm
        raise ValueError(f'invalid stage side: {side}')

    def endpoint_x0(self, side: str) -> float:
        """Backward-compatible alias for the automatic work endpoint."""
        return self.work_endpoint_x0(side)

    def inside_soft_limits(self, x0_mm: float, tolerance: float = 1e-6) -> bool:
        return self.soft_min_x0_mm - tolerance <= x0_mm <= self.soft_max_x0_mm + tolerance

    def teach_envelope(self, nominal_x0_mm: float, max_offset_mm: float) -> tuple:
        """Allowed taught-coordinate interval around a nominal slot position.

        The end slots (24/216 mm) sit exactly on the soft-envelope edge, so the
        needle may physically stand slightly outside it. Teaching therefore
        allows nominal±max_offset, clamped away from the mechanical stops.
        """
        low = max(float(nominal_x0_mm) - float(max_offset_mm),
                  self.mechanical_min_x0_mm + TEACH_MECHANICAL_GUARD_MM)
        high = min(float(nominal_x0_mm) + float(max_offset_mm),
                   self.mechanical_max_x0_mm - TEACH_MECHANICAL_GUARD_MM)
        return low, high

    def inside_teach_envelope(self, x0_mm: float, nominal_x0_mm: float,
                              max_offset_mm: float, tolerance: float = 1e-6) -> bool:
        low, high = self.teach_envelope(nominal_x0_mm, max_offset_mm)
        return low - tolerance <= float(x0_mm) <= high + tolerance


DEFAULT_STAGE_GEOMETRY = StageGeometry()
DEFAULT_STAGE_GEOMETRY.validate()
