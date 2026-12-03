import unittest

from stage_config import (
    CAD_PINION_X_MM,
    CAD_RACK_LEN_MM,
    CAD_RACK_MESH_HALF_WINDOW_MM,
    CAD_RACK_OVERHANG_MM,
    CAD_TRAY_BODY_LEN_MM,
    DEFAULT_REVERSE_BACKLASH_MM,
    DEFAULT_STAGE_GEOMETRY,
    StageGeometry,
    reverse_backlash_steps,
)


class StageGeometryTests(unittest.TestCase):
    def test_default_slot_targets_match_cad(self):
        self.assertEqual(
            [DEFAULT_STAGE_GEOMETRY.slot_target_x0(i) for i in range(4)],
            [216.0, 152.0, 88.0, 24.0],
        )

    def test_work_span_matches_three_pitches(self):
        self.assertEqual(
            DEFAULT_STAGE_GEOMETRY.right_work_x0_mm - DEFAULT_STAGE_GEOMETRY.left_work_x0_mm,
            3 * DEFAULT_STAGE_GEOMETRY.slot_pitch_mm,
        )

    def test_mechanical_stops_are_outside_soft_envelope(self):
        self.assertLess(DEFAULT_STAGE_GEOMETRY.mechanical_min_x0_mm, DEFAULT_STAGE_GEOMETRY.soft_min_x0_mm)
        self.assertGreater(DEFAULT_STAGE_GEOMETRY.mechanical_max_x0_mm, DEFAULT_STAGE_GEOMETRY.soft_max_x0_mm)
        self.assertFalse(DEFAULT_STAGE_GEOMETRY.inside_soft_limits(0.0))
        self.assertFalse(DEFAULT_STAGE_GEOMETRY.inside_soft_limits(240.0))

    def test_physical_endpoints_use_left_contact_plane_as_zero(self):
        self.assertEqual(DEFAULT_STAGE_GEOMETRY.mechanical_endpoint_x0('LEFT'), 0.0)
        self.assertEqual(DEFAULT_STAGE_GEOMETRY.mechanical_endpoint_x0('RIGHT'), 240.0)
        self.assertEqual(DEFAULT_STAGE_GEOMETRY.work_endpoint_x0('LEFT'), 24.0)
        self.assertEqual(DEFAULT_STAGE_GEOMETRY.work_endpoint_x0('RIGHT'), 216.0)
        self.assertEqual(
            DEFAULT_STAGE_GEOMETRY.left_work_x0_mm
            - DEFAULT_STAGE_GEOMETRY.mechanical_min_x0_mm,
            24.0,
        )
        self.assertEqual(
            DEFAULT_STAGE_GEOMETRY.mechanical_max_x0_mm
            - DEFAULT_STAGE_GEOMETRY.right_work_x0_mm,
            24.0,
        )

    def test_bottle_numbering_matches_physical_order(self):
        # 现场按托盘物理左到右1..4编号：slot=N-1，针下X0=216-(N-1)*64。
        for bottle_number, expected_x in ((1, 216.0), (2, 152.0), (3, 88.0), (4, 24.0)):
            self.assertEqual(
                DEFAULT_STAGE_GEOMETRY.slot_target_x0(bottle_number - 1), expected_x,
            )
        # 扫描滴定/示教顺序的相邻目标均为整数个孔距，可被整步量化命中。
        self.assertEqual(
            DEFAULT_STAGE_GEOMETRY.slot_target_x0(1)
            - DEFAULT_STAGE_GEOMETRY.work_endpoint_x0('LEFT'),
            2 * DEFAULT_STAGE_GEOMETRY.slot_pitch_mm,
        )
        self.assertEqual(
            DEFAULT_STAGE_GEOMETRY.work_endpoint_x0('RIGHT')
            - DEFAULT_STAGE_GEOMETRY.slot_target_x0(2),
            2 * DEFAULT_STAGE_GEOMETRY.slot_pitch_mm,
        )

    def test_teach_envelope_extends_past_soft_edge_at_end_slots(self):
        # 端部孔名义位(24/216)贴在软范围边界上，示教包络必须允许向外修正，
        # 否则针头略在软范围外时端部孔无法示教（实机已出现）。
        geometry = DEFAULT_STAGE_GEOMETRY
        self.assertEqual(geometry.teach_envelope(216.0, 10.0), (206.0, 226.0))
        self.assertEqual(geometry.teach_envelope(24.0, 10.0), (14.0, 34.0))
        self.assertTrue(geometry.inside_teach_envelope(216.5, 216.0, 10.0))
        self.assertTrue(geometry.inside_teach_envelope(23.2, 24.0, 10.0))
        self.assertFalse(geometry.inside_teach_envelope(226.5, 216.0, 10.0))
        self.assertFalse(geometry.inside_teach_envelope(13.5, 24.0, 10.0))
        # 极端配置下包络被物理端保护区(2mm)截断。
        low, high = geometry.teach_envelope(216.0, 100.0)
        self.assertEqual((low, high), (116.0, 238.0))

    def test_cad_rack_covers_mechanical_stops(self):
        # 02号v9: 齿条260 = 托盘232 + 两端各14。行程240 + 啮合窗口14要求齿条≥254。
        travel = (
            DEFAULT_STAGE_GEOMETRY.mechanical_max_x0_mm
            - DEFAULT_STAGE_GEOMETRY.mechanical_min_x0_mm
        )
        self.assertEqual(CAD_TRAY_BODY_LEN_MM, 232.0)
        self.assertEqual(CAD_RACK_OVERHANG_MM, 14.0)
        self.assertEqual(CAD_RACK_LEN_MM, 260.0)
        self.assertEqual(CAD_PINION_X_MM, 226.0)
        self.assertGreaterEqual(
            CAD_RACK_LEN_MM,
            travel + 2.0 * CAD_RACK_MESH_HALF_WINDOW_MM,
        )
        self.assertEqual(travel, 240.0)

    def test_reverse_backlash_steps_only_on_direction_change(self):
        steps_per_mm = 2048.0 / 80.0
        self.assertEqual(DEFAULT_REVERSE_BACKLASH_MM, 2.00)
        self.assertEqual(reverse_backlash_steps(None, 1, 2.00, steps_per_mm), 0)
        self.assertEqual(reverse_backlash_steps(1, 1, 2.00, steps_per_mm), 0)
        self.assertEqual(reverse_backlash_steps(-1, -1, 2.00, steps_per_mm), 0)
        self.assertEqual(reverse_backlash_steps(1, -1, 0.0, steps_per_mm), 0)
        self.assertEqual(
            reverse_backlash_steps(1, -1, 2.00, steps_per_mm),
            round(2.00 * steps_per_mm),
        )
        self.assertEqual(
            reverse_backlash_steps(-1, 1, 2.00, steps_per_mm),
            reverse_backlash_steps(1, -1, 2.00, steps_per_mm),
        )

    def test_invalid_span_is_rejected(self):
        bad = StageGeometry(right_work_x0_mm=215.0)
        with self.assertRaises(ValueError):
            bad.validate()

    def test_invalid_slot_is_rejected(self):
        with self.assertRaises(IndexError):
            DEFAULT_STAGE_GEOMETRY.slot_target_x0(4)


if __name__ == '__main__':
    unittest.main()
