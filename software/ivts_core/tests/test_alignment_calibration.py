import tempfile
import unittest
from pathlib import Path

from alignment_calibration import (
    CalibrationPoint, calibration_offsets, evaluate_calibration,
    needle_target_from_fit,
)
from calibration_store import atomic_write_json, load_record


class AlignmentCalibrationTests(unittest.TestCase):
    def _points(self, slope=-12.5):
        points = []
        nominal = 152.0
        for index, offset in enumerate(calibration_offsets()):
            direction = 1 if index <= 10 else -1
            x = nominal + offset
            repeated_noise = 0.12 if index % 2 else -0.12
            points.append(CalibrationPoint(
                point_id=f'P{index + 1:02d}', stage_x_mm=x,
                image_x_px=640.0 + slope * offset + repeated_noise,
                direction=direction, frame_count=15, mad_px=0.35, confidence=0.9,
            ))
        return points

    def test_trajectory_has_22_samples_and_safe_steps(self):
        offsets = calibration_offsets()
        self.assertEqual(len(offsets), 22)
        self.assertEqual(offsets[10:13], (5, 5, 4))
        self.assertTrue(all(abs(b - a) <= 1 for a, b in zip(offsets, offsets[1:])))

    def test_signed_negative_slope_is_preserved(self):
        result = evaluate_calibration(self._points(-12.5))
        self.assertTrue(result['passed'])
        self.assertLess(result['image_dx_per_stage_mm'], 0)
        self.assertAlmostEqual(result['image_dx_per_stage_mm'], -12.5, delta=0.1)

    def test_signed_positive_slope_is_preserved(self):
        result = evaluate_calibration(self._points(9.0))
        self.assertTrue(result['passed'])
        self.assertGreater(result['image_dx_per_stage_mm'], 0)

    def test_unstable_point_fails_quality_gate(self):
        points = self._points()
        points[3] = CalibrationPoint(**{**points[3].__dict__, 'mad_px': 2.5})
        result = evaluate_calibration(points)
        self.assertFalse(result['passed'])
        self.assertFalse(result['checks']['point_stability'])

    def test_needle_target_uses_fit_at_taught_stage_coordinate(self):
        result = evaluate_calibration(self._points(-12.5))
        target = needle_target_from_fit(
            result['image_dx_per_stage_mm'], result['intercept_px'], 152.0, 1280,
        )
        self.assertAlmostEqual(target, 640.0, delta=0.2)

    def test_needle_target_can_be_off_image_center(self):
        target = needle_target_from_fit(-10.0, 2100.0, 152.0, 1280)
        self.assertEqual(target, 580.0)

    def test_needle_target_outside_image_is_rejected(self):
        with self.assertRaises(ValueError):
            needle_target_from_fit(-10.0, 3000.0, 152.0, 1280)

def make_slot_teach_record(offset=0.35, **overrides):
    nominal = {'0': 216.0, '1': 152.0, '2': 88.0, '3': 24.0}
    # 端部孔名义位贴在软范围边界上；示教包络允许 ±15mm 内向任意方向修正，
    # 只是不得进入物理端 2mm 保护区。
    taught = {'0': 216.0 - offset, '1': 152.0 + offset, '2': 88.0 + offset, '3': 24.0 + offset}
    record = {
        'schema': 7, 'coordinate_frame': 'operator_front_v1',
        'kind': 'ivts_slot_teach_calibration',
        'record_id': 'test-record',
        'passed': True,
        'created_at_utc': '2026-08-13T00:00:00+00:00',
        'reference_side': 'LEFT',
        'slot_count': 4,
        'slot_pitch_mm': 64.0,
        'slot_nominal_x0_mm': nominal,
        'slot_taught_x0_mm': taught,
        'slot_teach_offset_mm': {key: taught[key] - nominal[key] for key in taught},
        'datum_source': 'operator_taught_slot_positions',
    }
    record.update(overrides)
    return record


class SlotTeachRecordStoreTests(unittest.TestCase):
    def test_record_round_trip(self):
        record = make_slot_teach_record(offset=0.35)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'slot_teach.json'
            saved = atomic_write_json(str(path), record)
            loaded = load_record(str(path))
            self.assertEqual(saved['record_id'], 'test-record')
            self.assertEqual(saved, loaded)
            self.assertEqual(loaded['slot_taught_x0_mm']['3'], 24.35)

    def test_legacy_vision_record_requires_reteach(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'legacy.json'
            with self.assertRaisesRegex(ValueError, 'reteach'):
                atomic_write_json(str(path), {'schema': 5, 'kind': 'ivts_alignment_calibration'})

    def test_offset_over_teach_limit_is_rejected(self):
        record = make_slot_teach_record()
        record['slot_taught_x0_mm']['1'] = 152.0 + 15.5
        record['slot_teach_offset_mm']['1'] = 15.5
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'bad_offset.json'
            with self.assertRaisesRegex(ValueError, 'teach range'):
                atomic_write_json(str(path), record)

    def test_end_slots_may_be_taught_outside_soft_envelope(self):
        # 回归：端部孔(4号24mm/1号216mm)名义位贴在 24..216 软范围边界上，
        # 针头实际位置可能在软范围之外；示教包络允许向外修正 ±15mm。
        record = make_slot_teach_record()
        record['slot_taught_x0_mm']['3'] = 23.2
        record['slot_teach_offset_mm']['3'] = -0.8
        record['slot_taught_x0_mm']['0'] = 216.45
        record['slot_teach_offset_mm']['0'] = 0.45
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'outward_teach.json'
            loaded = atomic_write_json(str(path), record)
        self.assertEqual(loaded['slot_taught_x0_mm']['0'], 216.45)
        self.assertEqual(loaded['slot_taught_x0_mm']['3'], 23.2)

    def test_taught_position_inside_mechanical_guard_is_rejected(self):
        record = make_slot_teach_record()
        # 物理端 0/240 各留 2mm 保护区；±15mm 偏移检查在保护区检查之后仍然生效，
        # 这里用越限偏移直接构造进入保护区附近的坐标。
        record['slot_taught_x0_mm']['0'] = 239.0
        record['slot_teach_offset_mm']['0'] = 23.0
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'bad_envelope.json'
            with self.assertRaisesRegex(ValueError, 'guard zone'):
                atomic_write_json(str(path), record)

    def test_missing_slot_is_rejected(self):
        record = make_slot_teach_record()
        del record['slot_taught_x0_mm']['2']
        del record['slot_teach_offset_mm']['2']
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'missing_slot.json'
            with self.assertRaisesRegex(ValueError, 'all four slots'):
                atomic_write_json(str(path), record)


if __name__ == '__main__':
    unittest.main()
