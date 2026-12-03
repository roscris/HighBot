"""Synthetic fixtures only; no experimental results or hardware commands."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import threading
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import cv2
import numpy as np

from figure_export import FigureEvidenceRecorder
import test_endpoint_color as endpoint_color
from test_endpoint_color import _hsv_patch


def fixture():
    r = np.arange(12 * 18 * 3, dtype=np.uint8).reshape(12, 18, 3)
    m = np.zeros((12, 18), np.uint8); m[:, 5:] = 255
    k = np.full((12, 18), 255, np.uint8); k[:2, :3] = 0
    cells = [[y, y+2, x, x+3] for y in range(0, 12, 2) for x in range(0, 18, 3)]
    images = dict(R=r, M=m, K=k, U=cv2.bitwise_and(m, k))
    metadata = dict(source_stamp_ns=1_000_000_000, processed_frame=1,
                    grid_cells_y1y2x1x2=cells, purpose='synthetic_test_fixture')
    return images, metadata


def session_metadata():
    return {'parameters': {'endpoint_grid_cell_fraction': 0.5},
            'source_paths': [], 'data_origin': 'synthetic_test_fixture'}


class RecorderTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

    def recorder(self, **kwargs):
        return FigureEvidenceRecorder(self.temp.name, min_free_bytes=0, **kwargs)

    def test_disabled_export_creates_no_files(self):
        recorder = self.recorder()
        images, metadata = fixture()
        self.assertFalse(recorder.submit_frame(images, metadata))
        self.assertTrue(recorder.close())
        self.assertEqual(list(Path(self.temp.name).iterdir()), [])

    def test_saved_pngs_are_lossless_copies_and_metadata_matches(self):
        recorder = self.recorder()
        recorder.start(session_metadata())
        first_session = recorder.status()['session']
        recorder.start(session_metadata())
        self.assertEqual(recorder.status()['session'], first_session)
        images, metadata = fixture()
        expected = {key: value.copy() for key, value in images.items()}
        recorder.submit_frame(images, metadata)
        for array in images.values():
            array[:] = 7  # The producer may immediately reuse/draw into its arrays.
        metadata['source_stamp_ns'] = 55
        recorder.submit_event({'event': 'test_event', 'value': False})
        self.assertTrue(recorder.close())
        session = Path(first_session)
        record = json.loads((session/'frames.jsonl').read_text().strip())
        self.assertEqual(record['source_stamp_ns'], 1_000_000_000)
        for key, original in expected.items():
            file = session / record['files'][key]
            decoded = cv2.imdecode(np.frombuffer(file.read_bytes(), np.uint8), cv2.IMREAD_UNCHANGED)
            np.testing.assert_array_equal(decoded, original)
            self.assertEqual(record['sha256'][key], hashlib.sha256(file.read_bytes()).hexdigest())
        self.assertFalse(record['cells'][0]['kept'])
        self.assertTrue(record['cells'][-1]['positive'])
        expected_mean = expected['R'][expected['K'] > 0].mean(axis=0)
        np.testing.assert_allclose(record['mean_bgr'], expected_mean)
        manifest = json.loads((session/'manifest.json').read_text())
        self.assertTrue(manifest['closed_cleanly'])
        self.assertTrue(manifest['all_submitted_records_saved'])
        self.assertEqual(manifest['recording']['saved_events'], 1)
        recorder.start(session_metadata())
        self.assertNotEqual(recorder.status()['session'], first_session)
        self.assertTrue(recorder.close())
        self.assertTrue((session/'frames.jsonl').exists())

    def test_slow_disk_never_blocks_submit_and_drops_are_explicit(self):
        recorder = self.recorder(queue_size=1)
        entered, release = threading.Event(), threading.Event()
        original = recorder._write_frame

        def held(*args):
            entered.set()
            if not release.wait(3):
                raise TimeoutError('test gate timed out')
            return original(*args)

        recorder._write_frame = held
        recorder.start(session_metadata())
        images, metadata = fixture()
        self.assertTrue(recorder.submit_frame(images, metadata))
        self.assertTrue(entered.wait(2))
        try:
            self.assertTrue(recorder.submit_frame(images, metadata))
            self.assertFalse(recorder.submit_frame(images, metadata))
            self.assertFalse(recorder.submit_event({'event': 'overflow'}))
        finally:
            release.set()
            self.assertTrue(recorder.close())
        manifest = json.loads((Path(recorder.status()['session'])/'manifest.json').read_text())
        self.assertEqual(manifest['recording']['saved_frames'], 2)
        self.assertEqual(manifest['recording']['dropped_frames'], 1)
        self.assertEqual(manifest['recording']['dropped_events'], 1)
        self.assertFalse(manifest['all_submitted_records_saved'])

    def test_byte_limit_stops_recording_without_success_claim(self):
        recorder = self.recorder(max_bytes=1)
        recorder.start(session_metadata())
        recorder.submit_frame(*fixture())
        self.assertTrue(recorder.close())
        self.assertEqual(recorder.status()['state'], 'LIMIT_REACHED')
        manifest = json.loads((Path(recorder.status()['session'])/'manifest.json').read_text())
        self.assertFalse(manifest['closed_cleanly'])
        self.assertFalse(manifest['all_submitted_records_saved'])
        self.assertEqual(manifest['recording']['saved_frames'], 0)

    def test_encoding_failure_is_reported_and_does_not_escape_to_producer(self):
        recorder = self.recorder()
        with patch('figure_export.cv2.imencode', side_effect=OSError('disk/encoder test failure')):
            recorder.start(session_metadata())
            self.assertTrue(recorder.submit_frame(*fixture()))
            self.assertTrue(recorder.close())
        self.assertEqual(recorder.status()['state'], 'ERROR')
        self.assertIn('test failure', recorder.status()['error'])
        self.assertEqual(recorder.status()['unsaved_frames'], 1)

    def test_source_time_gaps_are_recorded_instead_of_hidden(self):
        recorder = self.recorder()
        recorder.start(session_metadata())
        for stamp in (1_000_000_000, 1_033_000_000, 1_800_000_000, 1_800_000_000):
            images, metadata = fixture(); metadata['source_stamp_ns'] = stamp
            recorder.submit_frame(images, metadata)
        self.assertTrue(recorder.close())
        rows = [json.loads(line) for line in (Path(recorder.status()['session'])/'frames.jsonl').read_text().splitlines()]
        self.assertEqual([r['source_gap_over_250ms'] for r in rows], [False, False, True, False])
        self.assertTrue(rows[-1]['source_timestamp_nonincreasing'])

    def test_producer_error_survives_worker_drain(self):
        recorder = self.recorder()
        recorder.start(session_metadata())
        recorder.submit_frame(*fixture())
        recorder.fail('producer test failure')
        self.assertTrue(recorder.close())
        self.assertEqual(recorder.status()['state'], 'ERROR')
        manifest = json.loads((Path(recorder.status()['session'])/'manifest.json').read_text())
        self.assertEqual(manifest['recording']['saved_frames'], 1)
        self.assertFalse(manifest['all_submitted_records_saved'])


class MemoryRecorder:
    accepting = True

    def __init__(self):
        self.frames, self.events, self.errors = [], [], []

    def submit_frame(self, images, metadata, source=None):
        self.frames.append(({key: value.copy() for key, value in images.items()}, copy.deepcopy(metadata)))

    def submit_event(self, event):
        self.events.append(event)

    def stop(self, reason):
        self.errors.append(reason)

    fail = stop


class FakeTime:
    def __init__(self, seconds):
        self.nanoseconds = round(seconds * 1e9)

    def __sub__(self, other):
        return SimpleNamespace(nanoseconds=self.nanoseconds - other.nanoseconds)


class VisionIntegrationTests(unittest.TestCase):
    def processor(self):
        p = endpoint_color.EndpointColorContractTests()._processor()
        p.REACTION_ROI_Y1_RATIO, p.REACTION_ROI_Y2_RATIO = 0.58, 0.88
        p.REACTION_ROI_X_HALF_WIDTH = 90
        p.ROI_CENTER_X_OFFSET, p.ROI_CENTER_Y_OFFSET, p.ROI_RADIUS = -30, 128, 200
        p.system_active, p.pump_is_running, p.coordinator_state = False, False, 'IDLE'
        p._endpoint_hold_t = None
        p.get_clock = lambda: SimpleNamespace(now=lambda: FakeTime(10))
        return p

    def test_disabled_system_preview_uses_real_crop_without_control_side_effects(self):
        p = self.processor()
        p._figure_recorder = MemoryRecorder()
        image = np.zeros((720, 1280, 3), np.uint8)
        image[288:688, 410:810] = _hsv_patch(25, 20, 155, size=400)
        p.bridge = SimpleNamespace(imgmsg_to_cv2=lambda *_: image)
        msg = SimpleNamespace(header=SimpleNamespace(stamp=SimpleNamespace(sec=5, nanosec=4)))
        p.image_callback(msg)
        self.assertEqual(p._figure_recorder.errors, [])
        self.assertEqual(len(p._figure_recorder.frames), 1)
        images, metadata = p._figure_recorder.frames[0]
        self.assertEqual(images['R'].shape, (121, 181, 3))
        self.assertEqual(metadata['reaction_roi_xyxy'], [520, 519, 701, 640])
        self.assertEqual(metadata['purpose'], 'preview_only')
        self.assertIsNone(metadata['decision'])
        self.assertIsNone(metadata['processed_frame'])
        self.assertEqual(metadata['source_stamp_ns'], 5_000_000_004)
        self.assertFalse(p.pump_is_running)
        self.assertFalse(p.system_active)
        self.assertEqual(p._last_endpoint_grid_fraction, 0.0)
        self.assertFalse(p._last_consensus_is_iodine)
        np.testing.assert_array_equal(images['U'], cv2.bitwise_and(images['M'], images['K']))

    def test_export_does_not_change_endpoint_timing_or_mask_results(self):
        results = []
        for export in (False, True):
            p = self.processor()
            if export:
                p._figure_recorder = MemoryRecorder()
            p.coordinator_state = 'TITRATING'
            p.endpoint_latched = p.vision_error_latched = False
            p.baseline_pixel_count = p.success_frame_counter = 0
            p.ENDPOINT_MIN_TITRATION_SECONDS = 2.0
            p.ENDPOINT_RELATIVE_INCREASE_PIXELS = 8000
            p.ENDPOINT_RELATIVE_INCREASE_FRACTION = 0.08
            p.ENDPOINT_CONSECUTIVE_FRAMES = 10
            p.ENDPOINT_PERSIST_SECONDS = 1.0
            p.titration_start_time = FakeTime(0)
            p.frame_seq = 1
            events = []
            p.titrate_done_pub = SimpleNamespace(publish=lambda msg: events.append(msg.data))
            p.get_logger = lambda: SimpleNamespace(warn=lambda *_: None)
            outputs = []
            for i in range(10):
                p.get_clock = lambda i=i: SimpleNamespace(now=lambda: FakeTime(3 + i*0.15))
                p.frame_seq = i + 1
                outputs.append(p._update_endpoint_detection(_hsv_patch(25, 20, 155, size=400)))
                self.assertEqual(len(events), int(i == 9))
            results.append((outputs, events, p.success_frame_counter))
            if export:
                self.assertEqual(p._figure_decision['status'], 'FINISHED')
                self.assertEqual(p._figure_recorder.events[0]['event'], 'endpoint_published')
                r, m, k, u, _, _, _ = p._figure_evidence
                np.testing.assert_array_equal(u, cv2.bitwise_and(m, k))
                self.assertEqual(r.shape, (121, 181, 3))
        self.assertEqual(results[0], results[1])


if __name__ == '__main__':
    unittest.main()
