import pathlib
import sys
import types
import unittest

import cv2
import numpy as np


ROOT = pathlib.Path(__file__).resolve().parent.parent / 'ivts_core'
VISION = (ROOT / 'image_processor.py').read_text(encoding='utf-8')
LAUNCH = (ROOT / 'ivts_launch.py').read_text(encoding='utf-8')
COORD = (ROOT / 'coordinator.py').read_text(encoding='utf-8')

if 'rclpy' not in sys.modules:
    rclpy = types.ModuleType('rclpy')
    rclpy_node = types.ModuleType('rclpy.node')
    rclpy_node.Node = object
    sys.modules.update({'rclpy': rclpy, 'rclpy.node': rclpy_node})
if 'rclpy.qos' not in sys.modules:
    rclpy_qos = types.ModuleType('rclpy.qos')

    class QoSProfile:
        def __init__(self, **kwargs):
            pass

    class Policy:
        VOLATILE = BEST_EFFORT = KEEP_LAST = None

    rclpy_qos.QoSProfile = QoSProfile
    rclpy_qos.DurabilityPolicy = Policy
    rclpy_qos.HistoryPolicy = Policy
    rclpy_qos.ReliabilityPolicy = Policy
    sys.modules['rclpy.qos'] = rclpy_qos

for module_name, class_name in (('sensor_msgs.msg', 'Image'), ('std_msgs.msg', 'Bool')):
    if module_name not in sys.modules:
        package_name = module_name.split('.')[0]
        package = sys.modules.setdefault(package_name, types.ModuleType(package_name))
        module = types.ModuleType(module_name)
        setattr(module, class_name, type(class_name, (), {}))
        if module_name == 'std_msgs.msg':
            module.String = type('String', (), {})
        setattr(package, 'msg', module)
        sys.modules[module_name] = module

if 'cv_bridge' not in sys.modules:
    cv_bridge = types.ModuleType('cv_bridge')
    cv_bridge.CvBridge = object
    sys.modules['cv_bridge'] = cv_bridge

from image_processor import ImageProcessor


def _hsv_patch(h, s, v, size=72):
    hsv = np.zeros((size, size, 3), dtype=np.uint8)
    hsv[:, :] = (int(h), int(s), int(v))
    return cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)


def _mask_fraction(processor, bgr):
    mask = processor._endpoint_mask(bgr)
    return cv2.countNonZero(mask) / float(mask.size)


class EndpointColorContractTests(unittest.TestCase):
    def test_defaults_match_camera_pale_yellow(self):
        """机器相机下持续淡黄 S≈16–30；旧 sat_min=25 会漏检。"""
        self.assertIn("declare_parameter('endpoint_iodine_sat_min', 16)", VISION)
        self.assertIn("declare_parameter('endpoint_iodine_hue_max', 40)", VISION)
        self.assertIn("declare_parameter('endpoint_persist_seconds', 1.0)", VISION)
        self.assertIn("declare_parameter('endpoint_zscore_thresh', 2.5)", VISION)
        self.assertIn("'endpoint_iodine_sat_min': 16", LAUNCH)
        self.assertIn("'endpoint_persist_seconds': 1.0", LAUNCH)
        self.assertNotIn("declare_parameter('endpoint_iodine_sat_min', 25)", VISION)
        self.assertNotIn("declare_parameter('endpoint_iodine_sat_min', 60)", VISION)

    def test_colored_pre_baseline_skips_instead_of_fault(self):
        """预检底色已是碘色必须标成已到终点，不得发 vision_error 把整机打进 ERROR。"""
        sample = VISION[VISION.index('def _sample_pre_titration_baseline'):VISION.index('def _reset_titration_tracking')]
        self.assertIn('PRE_BASELINE_ALREADY_COLORED', sample)
        self.assertIn('self._publish_bottle_complete(True)', sample)
        self.assertNotIn('_publish_vision_error', sample)
        self.assertIn("str(reason).startswith('pre_baseline_too_dark')", COORD)

    def test_paper_a2_zscore_is_used(self):
        self.assertIn('def _zscore_keep', VISION)
        self.assertIn('def _kept_cell_mask', VISION)
        self.assertIn('0.2126 * red + 0.7152 * green + 0.0722 * blue', VISION)
        self.assertIn('and self._last_consensus_is_iodine', VISION)
        self.assertIn('hold_s >= self.ENDPOINT_PERSIST_SECONDS', VISION)

    def _processor(self, sat_min=16, hue_max=40):
        processor = object.__new__(ImageProcessor)
        processor.ENDPOINT_IODINE_SAT_MIN = sat_min
        processor.ENDPOINT_IODINE_VAL_MIN = 40
        processor.ENDPOINT_IODINE_HUE_MAX = hue_max
        processor.ENDPOINT_IODINE_HUE_WRAP_MIN = 170
        processor.ENDPOINT_DARK_VALUE_MAX = 60
        processor.ENDPOINT_GLARE_VALUE_MIN = 230
        processor.ENDPOINT_ZSCORE_THRESH = 2.5
        processor.ENDPOINT_MIN_KEPT_CELLS_FRACTION = 0.25
        processor.ENDPOINT_GRID_ROWS = 6
        processor.ENDPOINT_GRID_COLS = 6
        processor.ENDPOINT_GRID_CELL_FRACTION = 0.5
        processor.ENDPOINT_GRID_MIN_CELLS_FRACTION = 0.45
        processor.lower_color = np.array([0, 0, 0])
        processor.upper_color = np.array([180, 255, 60])
        processor._last_endpoint_grid_fraction = 0.0
        processor._last_consensus_is_iodine = False
        return processor

    def test_stage_colors_from_camera(self):
        # 2026-08-17 网页监视截图：无色透明 / 持续淡黄 / 过量深褐
        processor = self._processor()
        clear = _hsv_patch(103, 12, 162)
        pale = _hsv_patch(25, 20, 155)
        dark = _hsv_patch(12, 62, 131)
        glare = _hsv_patch(20, 8, 240)
        self.assertLess(_mask_fraction(processor, clear), 0.05)
        self.assertGreater(_mask_fraction(processor, pale), 0.9)
        self.assertGreater(_mask_fraction(processor, dark), 0.9)
        self.assertLess(_mask_fraction(processor, glare), 0.05)

    def test_old_saturation_gate_misses_camera_pale_yellow(self):
        old = self._processor(sat_min=25, hue_max=40)
        pale = _hsv_patch(25, 20, 155)
        self.assertLess(_mask_fraction(old, pale), 0.1)

    def test_zscore_drops_glare_cell_and_keeps_pale_consensus(self):
        processor = self._processor()
        pale = _hsv_patch(25, 20, 155, size=72)
        pale[0:12, 0:12] = (255, 255, 255)
        kept_mask, kept_boxes = processor._kept_cell_mask(pale)
        self.assertGreater(len(kept_boxes), 0)
        self.assertLess(len(kept_boxes), processor.ENDPOINT_GRID_ROWS * processor.ENDPOINT_GRID_COLS)
        self.assertTrue(processor._consensus_is_iodine(pale, kept_mask))

    def test_local_yellow_flash_fails_grid_fraction(self):
        processor = self._processor()
        clear = _hsv_patch(103, 12, 162, size=72)
        yellow = _hsv_patch(25, 22, 155, size=12)
        clear[30:42, 30:42] = yellow
        color_mask = processor._endpoint_mask(clear)
        _, kept_boxes = processor._kept_cell_mask(clear)
        fraction = processor._grid_positive_fraction(color_mask, kept_boxes)
        self.assertLess(fraction, processor.ENDPOINT_GRID_MIN_CELLS_FRACTION)


if __name__ == '__main__':
    unittest.main()
