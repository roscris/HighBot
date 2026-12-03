from dataclasses import dataclass
import cv2
import numpy as np


@dataclass
class BottleTrackerConfig:
    motion_min_area_fraction: float = 0.001
    motion_max_area_fraction: float = 0.45
    motion_global_fraction: float = 0.35
    red_saturation_min: int = 10
    red_value_min: int = 14
    red_opponent_min: int = 3
    red_lab_a_min: int = 124
    red_lab_b_max: int = 200
    print_min_components: int = 2
    print_min_area_fraction: float = 0.00005
    print_max_area_fraction: float = 0.045
    scale_min_count: int = 2
    scale_tick_min_aspect: float = 0.8
    scale_tick_max_aspect: float = 14.0
    verify_min_confidence: float = 0.45
    verify_required_hits: int = 3
    verify_window_frames: int = 5
    settle_frames: int = 3
    settle_center_jitter_px: float = 5.0
    max_missed_frames: int = 20
    ambiguity_margin: float = 0.08


class BottleTracker:
    """Full-frame proposal and bottle-identity tracker.

    Motion is only a proposal/latch. A track is verified only when a distributed
    dark-red number/scale cluster and transparent-bottle geometry agree over time.
    """

    def __init__(self, config=None):
        self.config = config or BottleTrackerConfig()
        self._subtractor = cv2.createBackgroundSubtractorMOG2(
            history=90, varThreshold=22, detectShadows=False
        )
        self.reset('', None)

    def reset(self, acquisition_id, frame_shape, mode='NORMAL'):
        self.acquisition_id = str(acquisition_id or '')
        self.mode = str(mode or 'NORMAL').upper()
        if self.mode not in ('NORMAL', 'CALIBRATION_SINGLE_BOTTLE', 'MANUAL_SINGLE_BOTTLE'):
            self.mode = 'NORMAL'
        self.frame_shape = tuple(frame_shape) if frame_shape is not None else None
        self._subtractor = cv2.createBackgroundSubtractorMOG2(
            history=90, varThreshold=22, detectShadows=False
        )
        self._warmup_frames = 0
        self._next_track_id = 1
        self._track = None
        self._locked_track_id = None

    def lock_track(self, acquisition_id, track_id):
        if str(acquisition_id) != self.acquisition_id:
            return False
        if self._track is None or int(track_id) != self._track['track_id']:
            return False
        self._locked_track_id = int(track_id)
        return True

    def release_track(self):
        self._locked_track_id = None

    @staticmethod
    def _clip_box(box, width, height):
        x1, y1, x2, y2 = [int(round(v)) for v in box]
        x1 = max(0, min(width - 1, x1)); y1 = max(0, min(height - 1, y1))
        x2 = max(x1 + 1, min(width, x2)); y2 = max(y1 + 1, min(height, y2))
        return [x1, y1, x2, y2]

    def _motion_mask(self, frame, stage_busy):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(gray, (7, 7), 0)
        learning_rate = 0.001 if stage_busy else 0.0
        mask = self._subtractor.apply(gray, learningRate=learning_rate)
        kernel3 = np.ones((3, 3), np.uint8)
        kernel9 = np.ones((9, 9), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel3)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel9)
        fraction = cv2.countNonZero(mask) / float(max(1, mask.size))
        self._warmup_frames += 1
        global_motion = fraction >= self.config.motion_global_fraction or self._warmup_frames <= 4
        return mask, fraction, global_motion

    def _red_mask(self, frame):
        """Detect red/pink ink on glass bottles — supports both deep-red and pale-red print."""
        blurred = cv2.GaussianBlur(frame, (3, 3), 0)
        b, g, r = cv2.split(blurred)
        ri, gi, bi = r.astype(np.int16), g.astype(np.int16), b.astype(np.int16)
        hsv = cv2.cvtColor(blurred, cv2.COLOR_BGR2HSV)
        lab = cv2.cvtColor(blurred, cv2.COLOR_BGR2LAB)
        red_hue = (hsv[:, :, 0] <= 14) | (hsv[:, :, 0] >= 166)
        opponent = ri - np.maximum(gi, bi)
        chromatic = ((opponent >= self.config.red_opponent_min)
            & (ri >= self.config.red_value_min)
            & (ri * 100 >= gi * 104) & (ri * 100 >= bi * 102)
            & (lab[:, :, 1] >= self.config.red_lab_a_min)
            & (lab[:, :, 2] <= self.config.red_lab_b_max)
            & (hsv[:, :, 1] >= self.config.red_saturation_min))
        mask = np.where(red_hue & chromatic, 255, 0).astype(np.uint8)
        return cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))

    @staticmethod
    def _components(mask):
        count, _, stats, centroids = cv2.connectedComponentsWithStats(mask, 8)
        result = []
        for idx in range(1, count):
            x, y, w, h, area = [int(v) for v in stats[idx]]
            if area <= 0 or w <= 1 or h <= 1:
                continue
            result.append({
                'bbox': [x, y, x + w, y + h], 'x': x, 'y': y, 'w': w, 'h': h,
                'area': area, 'cx': float(centroids[idx][0]), 'cy': float(centroids[idx][1]),
                'aspect': w / float(h), 'fill': area / float(w * h),
            })
        return result

    @staticmethod
    def _new_candidate_diagnostics(component_count):
        return {
            'red_component_count': int(component_count),
            'proposal_count': 0,
            'accepted_count': 0,
            'selected': False,
            'gate_counts': {
                'component_count_pass': 0, 'print_area_pass': 0,
                'print_shape_pass': 0, 'scale_pass': 0,
                'side_pair_pass': 0, 'containment_pass': 0,
                'bottle_geometry_pass': 0,
            },
            'rejection_counts': {},
            'best_rejected': None,
        }

    @staticmethod
    def _reject_candidate(diagnostics, reason, depth, **details):
        counts = diagnostics['rejection_counts']
        counts[reason] = int(counts.get(reason, 0)) + 1
        rejected = {'reason': str(reason), 'depth': int(depth)}
        rejected.update({key: value for key, value in details.items() if value is not None})
        current = diagnostics.get('best_rejected')
        if current is None or int(rejected['depth']) > int(current.get('depth', -1)):
            diagnostics['best_rejected'] = rejected

    def _candidate_from_red(self, frame, red_mask, motion_mask, global_motion):
        h, w = frame.shape[:2]
        frame_area = float(w * h)
        parts = [p for p in self._components(red_mask) if p['area'] >= 4]
        diagnostics = self._new_candidate_diagnostics(len(parts))
        # Fast 2x downsampled component linking for high FPS
        small_red = cv2.resize(red_mask, (w // 2, h // 2), interpolation=cv2.INTER_NEAREST)
        kx = cv2.getStructuringElement(cv2.MORPH_RECT, (21, 1))
        ky = cv2.getStructuringElement(cv2.MORPH_RECT, (1, 15))
        small_linked = cv2.dilate(cv2.dilate(small_red, kx), ky)
        count, _, stats, _ = cv2.connectedComponentsWithStats(small_linked, 8)
        diagnostics['proposal_count'] = max(0, int(count) - 1)
        candidates = []
        for idx in range(1, count):
            lx, ly, lw, lh = [int(v * 2) for v in stats[idx][:4]]
            members = [p for p in parts if lx <= p['cx'] < lx + lw and ly <= p['cy'] < ly + lh]
            if len(members) < self.config.print_min_components:
                self._reject_candidate(
                    diagnostics, 'insufficient_components', 1,
                    observed=int(len(members)), required=int(self.config.print_min_components),
                )
                continue
            diagnostics['gate_counts']['component_count_pass'] += 1
            mx1 = min(p['bbox'][0] for p in members); my1 = min(p['bbox'][1] for p in members)
            mx2 = max(p['bbox'][2] for p in members); my2 = max(p['bbox'][3] for p in members)
            mark_w, mark_h = max(8, mx2-mx1), max(20, my2-my1)
            area_fraction = sum(p['area'] for p in members) / frame_area
            if area_fraction < self.config.print_min_area_fraction:
                self._reject_candidate(
                    diagnostics, 'print_area_too_small', 2,
                    observed=float(area_fraction), required=float(self.config.print_min_area_fraction),
                )
                continue
            if area_fraction > self.config.print_max_area_fraction:
                self._reject_candidate(
                    diagnostics, 'print_area_too_large', 2,
                    observed=float(area_fraction), required=float(self.config.print_max_area_fraction),
                )
                continue
            diagnostics['gate_counts']['print_area_pass'] += 1
            if mark_h < 0.05*h:
                self._reject_candidate(
                    diagnostics, 'print_height_too_small', 3,
                    observed=int(mark_h), required=float(0.05*h),
                )
                continue
            if mark_h <= 0.80*mark_w:
                self._reject_candidate(
                    diagnostics, 'print_aspect_invalid', 3,
                    observed=float(mark_h / float(max(1, mark_w))), required=0.80,
                )
                continue
            diagnostics['gate_counts']['print_shape_pass'] += 1

            roi = red_mask[max(0, my1-3):min(h, my2+3), max(0, mx1-3):min(w, mx2+3)]
            line_mask = cv2.morphologyEx(roi, cv2.MORPH_OPEN,
                cv2.getStructuringElement(cv2.MORPH_RECT, (max(3, int(0.06*mark_w)), 1)))
            ticks = [p for p in self._components(line_mask) if p['area'] >= 3
                     and p['w'] >= max(4, int(0.08*mark_w))
                     and self.config.scale_tick_min_aspect <= p['aspect'] <= self.config.scale_tick_max_aspect]
            best_column = []
            for seed in ticks:
                column = [t for t in ticks if abs(t['cx']-seed['cx']) <= max(12.0, 0.22*mark_w)]
                if len(column) > len(best_column): best_column = column
            required_ticks = self.config.scale_min_count
            if self.mode in ('CALIBRATION_SINGLE_BOTTLE', 'MANUAL_SINGLE_BOTTLE') or len(members) >= 3:
                required_ticks = min(required_ticks, 2)
            if len(best_column) < required_ticks:
                self._reject_candidate(
                    diagnostics, 'insufficient_scale_ticks', 4,
                    observed=int(len(best_column)), required=int(required_ticks),
                )
                continue
            if len(members) < len(best_column)+2:
                self._reject_candidate(
                    diagnostics, 'insufficient_non_tick_print_components', 4,
                    observed=int(len(members) - len(best_column)), required=2,
                )
                continue
            diagnostics['gate_counts']['scale_pass'] += 1
            best_column.sort(key=lambda p: p['cy'])
            gaps = np.diff(np.array([p['cy'] for p in best_column], dtype=np.float32))
            gaps = gaps[gaps > 3.0]
            spacing_score = 0.35
            if len(gaps) >= 2:
                pitch = float(np.median(gaps))
                spacing_score = float(np.mean(np.abs(gaps-pitch) <= max(3.0, 0.45*pitch)))
            scale_score = min(1.0, 0.65*min(1.0, len(best_column)/float(self.config.scale_min_count+2)) + 0.35*spacing_score)

            search_box = self._clip_box([mx1-2.2*mark_w, my1-1.2*mark_h,
                                         mx2+2.2*mark_w, my2+2.0*mark_h], w, h)
            sx1, sy1, sx2, sy2 = search_box
            gray = cv2.cvtColor(frame[sy1:sy2, sx1:sx2], cv2.COLOR_BGR2GRAY)
            edges = cv2.Canny(cv2.GaussianBlur(gray, (5, 5), 0), 35, 115)
            lines = cv2.HoughLinesP(edges, 1, np.pi/180.0, 24,
                minLineLength=max(35, int(0.22*(sy2-sy1))), maxLineGap=20)
            center_local = 0.5*(mx1+mx2)-sx1
            vertical = []
            if lines is not None:
                for xa, ya, xb, yb in np.asarray(lines).reshape(-1, 4):
                    dy, dx = abs(int(yb)-int(ya)), abs(int(xb)-int(xa))
                    if dy >= 2.5*max(1, dx):
                        vertical.append((0.5*(xa+xb), min(ya,yb), max(ya,yb), dy))
            left = [v for v in vertical if v[0] < center_local-0.35*mark_w]
            right = [v for v in vertical if v[0] > center_local+0.35*mark_w]
            pair = None
            for ll in left:
                for rr in right:
                    sep = rr[0]-ll[0]
                    overlap = max(0.0, min(ll[2],rr[2])-max(ll[1],rr[1]))
                    if 1.2*mark_w <= sep <= 8.0*mark_w and overlap >= max(35.0, 0.35*mark_h):
                        score = overlap/max(1.0, sy2-sy1)
                        if pair is None or score > pair[0]: pair = (score, ll, rr)
            if pair is None:
                # Printed markings alone do not establish a bottle boundary.
                # The fixed-ROI titration path does not depend on this tracker.
                self._reject_candidate(diagnostics, 'missing_bottle_side_pair', 5,
                                       observed=len(vertical), required=2)
                continue
            diagnostics['gate_counts']['side_pair_pass'] += 1
            pair_score, ll, rr = pair
            raw_x1 = min(sx1 + ll[0], mx1 - 4)
            raw_y1 = min(sy1 + min(ll[1], rr[1]) - 0.20 * mark_h, my1 - 4)
            raw_x2 = max(sx1 + rr[0], mx2 + 4)
            raw_y2 = max(sy1 + max(ll[2], rr[2]) + 0.35 * mark_h, my2 + 4)
            box = self._clip_box([raw_x1, raw_y1, raw_x2, raw_y2], w, h)
            x1, y1, x2, y2 = box
            diagnostics['gate_counts']['containment_pass'] += 1
            bottle_width = x2-x1
            bottle_aspect = (y2-y1)/float(max(1, bottle_width))
            if bottle_width < 35:
                self._reject_candidate(
                    diagnostics, 'bottle_width_too_small', 7,
                    observed=int(bottle_width), required=35,
                )
                continue
            if bottle_aspect < 1.35:
                self._reject_candidate(
                    diagnostics, 'bottle_aspect_invalid', 7,
                    observed=float(bottle_aspect), required=1.35,
                )
                continue
            diagnostics['gate_counts']['bottle_geometry_pass'] += 1
            side_score = min(1.0, pair_score/0.55)
            upper = edges[:max(1, int(0.38*edges.shape[0])), :]
            neck_half = max(2, int(0.22*(rr[0]-ll[0])))
            nx1 = max(0, int(center_local-neck_half)); nx2 = min(edges.shape[1], int(center_local+neck_half))
            neck_density = cv2.countNonZero(upper[:, nx1:nx2])/float(max(1,upper[:, nx1:nx2].size))
            neck_score = min(1.0, neck_density/0.035)
            geometry_score = 0.82*side_score + 0.18*neck_score
            print_score = min(1.0, 0.50*min(1.0,len(members)/9.0)
                + 0.30*min(1.0,mark_h/(0.22*h)) + 0.20*min(1.0,area_fraction/0.0012))
            motion_roi = motion_mask[y1:y2, x1:x2]
            motion_score = min(1.0, cv2.countNonZero(motion_roi)/float(max(1,motion_roi.size))/0.12)
            confidence = 0.36*print_score + 0.30*scale_score + 0.29*geometry_score + 0.05*motion_score
            candidates.append({'bbox':box, 'center':[0.5*(x1+x2),0.5*(y1+y2)],
                'print_bbox':[mx1,my1,mx2,my2], 'scale_bbox':[mx1,my1,mx2,my2],
                'print_score':print_score, 'print_count':len(members),
                'scale_score':scale_score, 'scale_count':len(best_column),
                'geometry_score':geometry_score, 'side_score':side_score,
                'neck_score':neck_score, 'motion_score':motion_score,
                'confidence':confidence, 'global_motion':bool(global_motion)})
        candidates.sort(key=lambda item:item['confidence'], reverse=True)
        diagnostics['accepted_count'] = int(len(candidates))
        if len(candidates)>1 and candidates[0]['confidence']-candidates[1]['confidence'] < self.config.ambiguity_margin:
            return None, 'ambiguous_print_clusters', diagnostics
        if candidates:
            diagnostics['selected'] = True
            return candidates[0], 'ok', diagnostics
        best = diagnostics.get('best_rejected') or {}
        return None, str(best.get('reason', 'no_red_print_clusters')), diagnostics

    def _record_verification_frame(self, hit):
        history = self._track['verify_history']
        history.append(bool(hit))
        del history[:-self.config.verify_window_frames]
        hits = sum(1 for value in history if value)
        self._track['verify_hits'] = int(hits)
        self._track['verify_frames'] = int(len(history))
        self._track['verify_required_hits'] = int(self.config.verify_required_hits)
        self._track['verify_window'] = int(self.config.verify_window_frames)
        self._track['verified'] = bool(hits >= self.config.verify_required_hits)

    def _start_track(self, candidate_motion):
        track = {
            'track_id': self._next_track_id, 'history': [], 'verify_history': [],
            'motion_seen': bool(candidate_motion), 'missed_frames': 0,
            'stable_frames': 0, 'verified': False, 'settled': False,
            'verify_hits': 0, 'verify_frames': 0,
            'verify_required_hits': int(self.config.verify_required_hits),
            'verify_window': int(self.config.verify_window_frames),
        }
        self._next_track_id += 1
        return track

    def _update_track(self, candidate, reason):
        cfg = self.config
        lost_event = None
        if candidate is None:
            if self._track is None:
                return None
            self._record_verification_frame(False)
            self._track['missed_frames'] += 1
            self._track['stable_frames'] = 0
            self._track['settled'] = False
            if self._track['missed_frames'] >= cfg.max_missed_frames:
                self._track['history'].clear()
                lost_event = {
                    'event': 'LOST', 'track_id': int(self._track['track_id']),
                    'reason': str(reason), 'missed_frames': int(self._track['missed_frames']),
                }
                if self._locked_track_id == self._track['track_id']:
                    self._locked_track_id = None
                self._track = None
            else:
                self._track['status'] = 'OCCLUDED'
                self._track['reason'] = reason
            return lost_event
        center = candidate['center']
        candidate_motion = candidate['motion_score'] > 0.08 and not candidate['global_motion'] and self._warmup_frames > 4
        if self._track is None:
            self._track = self._start_track(candidate_motion)
        old_center = self._track.get('center', center)
        distance = float(np.hypot(center[0] - old_center[0], center[1] - old_center[1]))
        if distance > max(100.0, 0.7 * (candidate['bbox'][2] - candidate['bbox'][0])):
            if self._locked_track_id == self._track['track_id']:
                self._locked_track_id = None
            self._track = self._start_track(candidate_motion)
            old_center = center
        self._track.update(candidate)
        self._track['motion_seen'] = bool(self._track.get('motion_seen') or candidate_motion)
        self._track['missed_frames'] = 0
        self._track['velocity_px'] = [center[0] - old_center[0], center[1] - old_center[1]]
        identity_ok = bool(
            not candidate['global_motion']
            and candidate['print_score'] >= 0.40
            and candidate['scale_score'] >= 0.40
            and candidate['geometry_score'] >= 0.35
            and candidate['confidence'] >= cfg.verify_min_confidence
        )
        static_authority = bool(
            self._warmup_frames > 4
            and not candidate['global_motion']
        )
        hit = bool(identity_ok and (self._track['motion_seen'] or static_authority))
        self._record_verification_frame(hit)
        self._track['history'].append(center)
        del self._track['history'][:-cfg.settle_frames]
        stable = False
        if self._track['verified'] and len(self._track['history']) >= cfg.settle_frames:
            xs = [p[0] for p in self._track['history']]
            ys = [p[1] for p in self._track['history']]
            stable = max(max(xs) - min(xs), max(ys) - min(ys)) <= cfg.settle_center_jitter_px
        self._track['stable_frames'] = cfg.settle_frames if stable else 0
        self._track['settled'] = bool(stable)
        self._track['status'] = 'STABLE' if stable else ('VERIFIED' if self._track['verified'] else 'VERIFYING')
        self._track['reason'] = 'verified_stable' if stable else f'verification_{self._track["verify_hits"]}_of_{cfg.verify_required_hits}'
        return None

    def process_frame(self, frame, stamp_ns=0, stage_busy=False):
        if self.frame_shape != tuple(frame.shape):
            self.reset(self.acquisition_id, frame.shape, self.mode)
        motion_mask, foreground_fraction, global_motion = self._motion_mask(frame, stage_busy)
        red_mask = self._red_mask(frame)
        candidate, reason, diagnostics = self._candidate_from_red(frame, red_mask, motion_mask, global_motion)
        lost_event = self._update_track(candidate, reason)
        tracks = []
        if self._track is not None:
            public = {key: value for key, value in self._track.items() if key not in ('history', 'verify_history')}
            public['locked'] = public['track_id'] == self._locked_track_id
            tracks.append(public)
        return {
            'acquisition_id': self.acquisition_id,
            'tracking_mode': self.mode,
            'background_ready': self._warmup_frames > 4,
            'warmup_frames': self._warmup_frames,
            'stage_busy': bool(stage_busy),
            'candidate_reason': reason,
            'candidate_count': int(diagnostics.get('accepted_count', 0)),
            'candidate_unique': int(diagnostics.get('accepted_count', 0)) == 1,
            'candidate_diagnostics': diagnostics,
            'verification': {
                'required_hits': int(self.config.verify_required_hits),
                'window_frames': int(self.config.verify_window_frames),
            },
            'global_motion': bool(global_motion),
            'foreground_fraction': float(foreground_fraction),
            'active_track_id': self._locked_track_id,
            'track_events': [lost_event] if lost_event else [],
            'tracks': tracks,
        }
