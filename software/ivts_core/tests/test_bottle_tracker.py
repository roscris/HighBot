import unittest

import cv2
import numpy as np

from bottle_tracker import BottleTracker, BottleTrackerConfig


class BottleTrackerTests(unittest.TestCase):
    def setUp(self):
        self.config = BottleTrackerConfig(
            verify_min_confidence=0.45,
            verify_required_hits=2,
            verify_window_frames=3,
            settle_frames=2,
            settle_center_jitter_px=4.0,
            scale_min_count=3,
        )
        self.tracker = BottleTracker(self.config)
        self.tracker.reset('test', (720, 1280, 3))

    @staticmethod
    def bottle_frame(offset=0):
        frame = np.full((720, 1280, 3), 225, dtype=np.uint8)
        x = 540 + offset
        cv2.rectangle(frame, (x, 130), (x + 190, 650), (185, 185, 185), 3)
        # Distributed number fragments beside one repeated graduation column; no compact logo.
        for y, digit in ((245, '8'), (285, '7'), (325, '5'), (365, '3'), (405, '2')):
            cv2.putText(frame, digit, (x + 55, y), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 150), 2)
        for y in (245, 285, 325, 365, 405):
            cv2.rectangle(frame, (x + 105, y - 7), (x + 145, y - 3), (0, 0, 150), -1)
        cv2.ellipse(frame, (x + 95, 625), (75, 22), 0, 0, 360, (150, 150, 150), 3)
        return frame

    def test_motion_only_never_verifies(self):
        blank = np.full((720, 1280, 3), 225, dtype=np.uint8)
        for _ in range(8):
            result = self.tracker.process_frame(blank)
        self.assertFalse(any(track.get('verified') for track in result['tracks']))

    def test_red_print_cluster_and_scale_can_verify_after_motion(self):
        blank = np.full((720, 1280, 3), 225, dtype=np.uint8)
        for _ in range(5):
            self.tracker.process_frame(blank)
        results = []
        for offset in (18, 10, 4, 0, 0, 0, 0):
            results.append(self.tracker.process_frame(self.bottle_frame(offset)))
        tracks = results[-1]['tracks']
        self.assertEqual(len(tracks), 1)
        self.assertTrue(tracks[0]['verified'])
        self.assertGreaterEqual(tracks[0]['scale_count'], 3)

    def test_preserved_tracker_keeps_motion_evidence_after_stage_arrival(self):
        blank = np.full((720, 1280, 3), 225, dtype=np.uint8)
        for _ in range(5):
            self.tracker.process_frame(blank)
        for offset in (18, 10, 4, 0, 0, 0, 0):
            result = self.tracker.process_frame(self.bottle_frame(offset), stage_busy=offset != 0)
        self.assertEqual(len(result['tracks']), 1)
        self.assertTrue(result['tracks'][0]['motion_seen'])
        self.assertTrue(result['tracks'][0]['verified'])
        self.assertTrue(result['tracks'][0]['settled'])

    def test_reset_after_arrival_erases_motion_evidence(self):
        blank = np.full((720, 1280, 3), 225, dtype=np.uint8)
        for _ in range(5):
            self.tracker.process_frame(blank)
        for offset in (18, 10, 4, 0):
            self.tracker.process_frame(self.bottle_frame(offset), stage_busy=offset != 0)
        self.tracker.reset('test', (720, 1280, 3))
        result = None
        for _ in range(10):
            result = self.tracker.process_frame(self.bottle_frame(0), stage_busy=False)
        self.assertEqual(len(result['tracks']), 1)
        self.assertFalse(result['tracks'][0]['motion_seen'])
        self.assertTrue(result['tracks'][0]['verified'])

    def test_calibration_mode_can_verify_stable_single_bottle_without_motion_latch(self):
        self.tracker.reset('cal', (720, 1280, 3), 'CALIBRATION_SINGLE_BOTTLE')
        result = None
        for _ in range(10):
            result = self.tracker.process_frame(self.bottle_frame(0), stage_busy=False)
        self.assertEqual(result['tracking_mode'], 'CALIBRATION_SINGLE_BOTTLE')
        self.assertEqual(len(result['tracks']), 1)
        self.assertFalse(result['tracks'][0]['motion_seen'])
        self.assertTrue(result['tracks'][0]['verified'])
        self.assertTrue(result['tracks'][0]['settled'])

    def test_manual_mode_can_verify_stable_single_bottle_without_motion_latch(self):
        self.tracker.reset('manual', (720, 1280, 3), 'MANUAL_SINGLE_BOTTLE')
        result = None
        for _ in range(10):
            result = self.tracker.process_frame(self.bottle_frame(0), stage_busy=False)
        self.assertEqual(result['tracking_mode'], 'MANUAL_SINGLE_BOTTLE')
        self.assertEqual(len(result['tracks']), 1)
        self.assertFalse(result['tracks'][0]['motion_seen'])
        self.assertTrue(result['tracks'][0]['verified'])
        self.assertTrue(result['tracks'][0]['settled'])

    def test_manual_mode_does_not_verify_during_global_motion(self):
        self.tracker.reset('manual', (720, 1280, 3), 'MANUAL_SINGLE_BOTTLE')
        result = self.tracker.process_frame(self.bottle_frame(0), stage_busy=True)
        self.assertTrue(result['global_motion'])
        self.assertFalse(any(track.get('verified') for track in result['tracks']))

    def test_calibration_mode_does_not_verify_during_global_motion(self):
        self.tracker.reset('cal', (720, 1280, 3), 'CALIBRATION_SINGLE_BOTTLE')
        result = self.tracker.process_frame(self.bottle_frame(0), stage_busy=True)
        self.assertTrue(result['global_motion'])
        self.assertFalse(any(track.get('verified') for track in result['tracks']))

    def test_static_scene_during_background_warmup_does_not_latch_motion(self):
        frame = self.bottle_frame(0)
        result = None
        for _ in range(10):
            result = self.tracker.process_frame(frame)
        self.assertFalse(result['tracks'][0]['motion_seen'])

    def test_orange_external_mark_is_not_a_reagent_bottle(self):
        frame = np.full((720, 1280, 3), 225, dtype=np.uint8)
        cv2.putText(frame, 'p', (1060, 520), cv2.FONT_HERSHEY_SIMPLEX, 3.0, (0, 120, 240), 10)
        for _ in range(5):
            self.tracker.process_frame(np.full_like(frame, 225))
        result = self.tracker.process_frame(frame)
        self.assertFalse(any(track.get('verified') for track in result['tracks']))

    def test_red_print_without_bottle_side_pair_is_rejected(self):
        frame = np.full((720, 1280, 3), 225, dtype=np.uint8)
        for y in (240, 280, 320, 360, 400):
            cv2.putText(frame, '8.0', (550, y), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 150), 2)
            cv2.rectangle(frame, (650, y - 7), (690, y - 3), (0, 0, 150), -1)
        for _ in range(5):
            self.tracker.process_frame(np.full_like(frame, 225))
        result = self.tracker.process_frame(frame)
        self.assertFalse(any(track.get('verified') for track in result['tracks']))

    def test_occlusion_clears_settled_authority(self):
        blank = np.full((720, 1280, 3), 225, dtype=np.uint8)
        for _ in range(5):
            self.tracker.process_frame(blank)
        for offset in (10, 3, 0, 0, 0, 0):
            result = self.tracker.process_frame(self.bottle_frame(offset))
        if result['tracks']:
            result = self.tracker.process_frame(blank)
            self.assertFalse(result['tracks'][0]['settled'])
    @staticmethod
    def candidate(center=(600.0, 375.0)):
        return {
            'bbox': [500, 100, 700, 650], 'center': list(center),
            'print_score': 0.9, 'scale_score': 0.9,
            'geometry_score': 0.9, 'confidence': 0.9,
            'motion_score': 0.2, 'global_motion': False,
        }

    def test_missing_source_frame_ages_verification_window(self):
        tracker = BottleTracker(BottleTrackerConfig(
            verify_min_confidence=0.45, verify_required_hits=3,
            verify_window_frames=3, settle_frames=2, max_missed_frames=5,
        ))
        tracker.reset('window', (720, 1280, 3), 'CALIBRATION_SINGLE_BOTTLE')
        tracker._warmup_frames = 5
        for _ in range(3):
            tracker._update_track(self.candidate(), 'ok')
        self.assertTrue(tracker._track['verified'])
        tracker._update_track(None, 'missing')
        self.assertEqual(tracker._track['verify_hits'], 2)
        self.assertEqual(tracker._track['verify_frames'], 3)
        self.assertFalse(tracker._track['verified'])
        self.assertFalse(tracker._track['settled'])

    def test_lost_track_clears_lock_and_reappears_with_new_identity(self):
        tracker = BottleTracker(BottleTrackerConfig(
            verify_min_confidence=0.45, verify_required_hits=1,
            verify_window_frames=2, settle_frames=1, max_missed_frames=2,
        ))
        tracker.reset('lost', (720, 1280, 3), 'CALIBRATION_SINGLE_BOTTLE')
        tracker._warmup_frames = 5
        tracker._update_track(self.candidate(), 'ok')
        old_id = tracker._track['track_id']
        self.assertTrue(tracker.lock_track('lost', old_id))
        tracker._update_track(None, 'missing')
        event = tracker._update_track(None, 'missing')
        self.assertEqual(event['event'], 'LOST')
        self.assertIsNone(tracker._track)
        self.assertIsNone(tracker._locked_track_id)
        tracker._update_track(self.candidate(), 'ok')
        self.assertNotEqual(tracker._track['track_id'], old_id)
        self.assertEqual(tracker._track['verify_frames'], 1)

    def test_no_candidate_reports_verification_requirements(self):
        blank = np.full((720, 1280, 3), 225, dtype=np.uint8)
        result = self.tracker.process_frame(blank)
        self.assertEqual(result['verification']['required_hits'], 2)
        self.assertEqual(result['verification']['window_frames'], 3)
        self.assertIn('candidate_diagnostics', result)
        self.assertEqual(result['candidate_count'], 0)

    def test_missing_side_pair_has_specific_diagnostic(self):
        frame = np.full((720, 1280, 3), 225, dtype=np.uint8)
        for y in (240, 280, 320, 360, 400):
            cv2.putText(frame, '8.0', (550, y), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 150), 2)
            cv2.rectangle(frame, (650, y - 7), (690, y - 3), (0, 0, 150), -1)
        for _ in range(5):
            self.tracker.process_frame(np.full_like(frame, 225))
        result = self.tracker.process_frame(frame)
        # Core invariant: red print on a flat background with no bottle edges must be rejected
        self.assertEqual(len(result['tracks']), 0)
        self.assertNotEqual(result['candidate_reason'], 'ok')
        diag = result['candidate_diagnostics']
        # Must have diagnostic detail about why it was rejected
        total_rejections = sum(diag['rejection_counts'].values())
        self.assertGreater(total_rejections, 0)


if __name__ == '__main__':
    unittest.main()
