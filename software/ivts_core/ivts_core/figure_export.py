"""Bounded, asynchronous recording of real vision evidence. No ROS/hardware writes."""
import copy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import queue
import shutil
import threading
import time
import uuid

import cv2
import numpy as np


def default_capture_directory():
    if os.name == 'nt':
        return str(Path.home() / 'highbot-figure-capture')
    return str(Path.home() / '.local/share/ivts/figure_capture')


class CaptureLimit(Exception):
    pass


class FigureEvidenceRecorder:
    """Copies only accepted frames; all encoding and filesystem I/O is in one worker.

    A session is never overwritten. PNG masks retain their original uint8 values.
    A closed manifest confirms flushing, not continuous sampling or an endpoint.
    """

    def __init__(self, directory, queue_size=32, max_frames=18000,
                 max_bytes=512 * 1024 * 1024, max_seconds=600,
                 min_free_bytes=512 * 1024 * 1024):
        if not str(directory).strip():
            raise ValueError('figure export directory must not be empty')
        if min(queue_size, max_frames, max_bytes, max_seconds) <= 0 or min_free_bytes < 0:
            raise ValueError('figure export limits must be positive')
        self.directory = str(Path(directory).expanduser())
        self.limits = dict(queue_size=int(queue_size), max_frames=int(max_frames),
                           max_bytes=int(max_bytes), max_seconds=float(max_seconds),
                           min_free_bytes=int(min_free_bytes))
        self._lock = threading.Lock()
        self._thread = None
        self._accepting = False
        self._state = {'state': 'OFF', 'session': None}

    @property
    def accepting(self):
        with self._lock:
            return self._accepting

    def status(self):
        with self._lock:
            return {**self._state, 'enabled': self._accepting}

    def start(self, metadata):
        with self._lock:
            if self._accepting:
                return True  # Duplicate enable messages cannot start duplicate sessions.
            if self._thread is not None and self._thread.is_alive():
                return False
            session_id = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S_%fZ_') + uuid.uuid4().hex[:8]
            self._session = Path(self.directory) / session_id
            self._queue = queue.Queue(maxsize=self.limits['queue_size'])
            self._stop = threading.Event()
            self._started = time.monotonic()
            self._metadata = copy.deepcopy(metadata)
            self._state = dict(state='STARTING', session=str(self._session),
                               accepted_frames=0, saved_frames=0, dropped_frames=0,
                               accepted_events=0, saved_events=0, dropped_events=0,
                               incomplete_frames=0, bytes_written=0, stop_reason='', error='')
            self._accepting = True
            self._thread = threading.Thread(target=self._run, name='figure-export', daemon=True)
            self._thread.start()
            return True

    def stop(self, reason='operator_stop'):
        with self._lock:
            if self._thread is None or not self._thread.is_alive():
                return
            self._accepting = False
            if not self._state['stop_reason']:
                self._state['stop_reason'] = str(reason)
            if self._state['state'] not in ('ERROR', 'LIMIT_REACHED'):
                self._state['state'] = 'STOPPING'
            self._stop.set()

    def close(self, timeout=5.0):
        self.stop('node_shutdown')
        thread = self._thread
        if thread is not None:
            thread.join(timeout)
        return thread is None or not thread.is_alive()

    def fail(self, reason):
        """Stop accepting new evidence after a producer error, then drain safely."""
        with self._lock:
            self._accepting = False
            self._state['state'] = 'ERROR'
            self._state['error'] = str(reason)
            self._state['stop_reason'] = str(reason)
            if self._thread is not None:
                self._stop.set()

    def _check_accept_limit(self):
        if (self._state['accepted_frames'] >= self.limits['max_frames'] or
                time.monotonic() - self._started >= self.limits['max_seconds']):
            self._accepting = False
            self._state['stop_reason'] = 'frame_or_time_limit'
            self._state['state'] = 'STOPPING'
            self._stop.set()
            return False
        return True

    def submit_frame(self, images, metadata, source_image=None):
        with self._lock:
            if not self._accepting or not self._check_accept_limit():
                return False
            if self._queue.full():
                self._state['dropped_frames'] += 1
                return False
            index = self._state['accepted_frames'] + 1
            item = {'kind': 'frame', 'index': index, 'metadata': copy.deepcopy(metadata),
                    'images': {name: array.copy() for name, array in images.items()}}
            # Full analysis images provide crop context at session start and endpoint.
            if source_image is not None and (index == 1 or metadata.get('endpoint_emitted_this_frame')):
                item['images']['source'] = source_image.copy()
            self._queue.put_nowait(item)
            self._state['accepted_frames'] = index
            return True

    def submit_event(self, event):
        with self._lock:
            if not self._accepting or not self._check_accept_limit():
                return False
            if self._queue.full():
                self._state['dropped_events'] += 1
                return False
            self._queue.put_nowait({'kind': 'event', 'event': copy.deepcopy(event)})
            self._state['accepted_events'] += 1
            return True

    def _reserve(self, byte_count):
        with self._lock:
            total = self._state['bytes_written']
        if total + byte_count > self.limits['max_bytes']:
            raise CaptureLimit('session_byte_limit')
        if shutil.disk_usage(self._session).free - byte_count < self.limits['min_free_bytes']:
            raise CaptureLimit('disk_free_space_limit')

    def _write_bytes(self, path, data):
        self._reserve(len(data))
        with path.open('xb') as stream:
            stream.write(data)
        with self._lock:
            self._state['bytes_written'] += len(data)

    def _write_line(self, stream, record):
        data = (json.dumps(record, ensure_ascii=False, allow_nan=False, separators=(',', ':')) + '\n').encode('utf-8')
        self._reserve(len(data))
        stream.write(data)
        stream.flush()
        with self._lock:
            self._state['bytes_written'] += len(data)

    def _write_frame(self, item, stream, previous):
        metadata, images = item['metadata'], item['images']
        record = {**metadata, 'record_index': item['index'], 'files': {}, 'sha256': {}}
        current_stamp = int(metadata['source_stamp_ns'])
        record['source_interval_ms'] = None if previous is None else (current_stamp - previous) / 1e6
        record['source_gap_over_250ms'] = bool(previous is not None and current_stamp - previous > 250_000_000)
        record['source_timestamp_nonincreasing'] = bool(previous is not None and current_stamp <= previous)
        pixels = images['R'][images['K'] > 0]
        if pixels.size:
            mean = pixels.reshape(-1, 3).mean(axis=0)
            mean_u8 = mean.astype(np.uint8)
            record['mean_bgr'] = mean.tolist()
            record['mean_bgr_uint8'] = mean_u8.tolist()
            record['mean_hsv_uint8'] = cv2.cvtColor(mean_u8.reshape(1, 1, 3), cv2.COLOR_BGR2HSV)[0, 0].tolist()
        else:
            record['mean_bgr'] = record['mean_bgr_uint8'] = record['mean_hsv_uint8'] = None
        positive_threshold = float(self._metadata['parameters']['endpoint_grid_cell_fraction'])
        record['cells'] = []
        for bounds in metadata['grid_cells_y1y2x1x2']:
            y1, y2, x1, x2 = bounds
            kept = bool(np.all(images['K'][y1:y2, x1:x2] == 255))
            fraction = cv2.countNonZero(images['M'][y1:y2, x1:x2]) / float(max(1, (y2-y1)*(x2-x1)))
            record['cells'].append({'bounds_y1y2x1x2': bounds, 'kept': kept,
                                    'm_fraction': fraction, 'positive': bool(kept and fraction >= positive_threshold)})
        for name, array in images.items():
            ok, encoded = cv2.imencode('.png', array, [cv2.IMWRITE_PNG_COMPRESSION, 1])
            if not ok:
                raise OSError('PNG encoding failed for ' + name)
            content = encoded.tobytes()
            relative = 'frames/{:08d}_{}.png'.format(item['index'], name)
            self._write_bytes(self._session / relative, content)
            record['files'][name] = relative
            record['sha256'][name] = hashlib.sha256(content).hexdigest()
        self._write_line(stream, record)
        with self._lock:
            self._state['saved_frames'] += 1
        return current_stamp

    def _write_manifest(self, manifest):
        path = self._session / 'manifest.json'
        temporary = self._session / 'manifest.json.tmp'
        temporary.write_text(json.dumps(manifest, ensure_ascii=False, allow_nan=False, indent=2) + '\n', encoding='utf-8')
        os.replace(temporary, path)

    def _run(self):
        manifest = None
        current = None
        try:
            self._session.mkdir(parents=True, exist_ok=False)
            (self._session / 'frames').mkdir()
            self._reserve(0)
            metadata = copy.deepcopy(self._metadata)
            paths = metadata.pop('source_paths', [])
            metadata['code_sha256'] = {str(p): hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in paths}
            manifest = {**metadata, 'schema': 1, 'session_id': self._session.name,
                        'created_utc': datetime.now(timezone.utc).isoformat(), 'closed_cleanly': False,
                        'limits': self.limits, 'opencv_version': cv2.__version__, 'numpy_version': np.__version__,
                        'image_encoding': 'R/source: BGR input to lossless PNG; M/K/U: uint8 0 or 255',
                        'scope': 'Actual observed frames and software decisions; preview_only frames are not endpoint evidence. No physical flow measurement.'}
            self._write_manifest(manifest)
            with self._lock:
                if self._accepting:
                    self._state['state'] = 'RECORDING'
            previous = None
            with (self._session / 'frames.jsonl').open('xb') as frames, (self._session / 'events.jsonl').open('xb') as events:
                while True:
                    if time.monotonic() - self._started >= self.limits['max_seconds']:
                        self.stop('time_limit')
                    if self._stop.is_set() and self._queue.empty():
                        break
                    try:
                        current = self._queue.get(timeout=0.1)
                    except queue.Empty:
                        continue
                    if current['kind'] == 'frame':
                        previous = self._write_frame(current, frames, previous)
                    else:
                        self._write_line(events, current['event'])
                        with self._lock:
                            self._state['saved_events'] += 1
                    current = None
                os.fsync(frames.fileno())
                os.fsync(events.fileno())
            with self._lock:
                if self._state['state'] != 'ERROR':
                    self._state['state'] = 'CLOSED'
            manifest['closed_cleanly'] = True
        except Exception as exc:
            with self._lock:
                self._accepting = False
                self._state['state'] = 'LIMIT_REACHED' if isinstance(exc, CaptureLimit) else 'ERROR'
                self._state['error'] = '{}: {}'.format(type(exc).__name__, exc)
                self._state['stop_reason'] = str(exc)
                if current is not None and current['kind'] == 'frame':
                    self._state['incomplete_frames'] += 1
        finally:
            with self._lock:
                self._accepting = False
                self._state['unsaved_frames'] = self._state['accepted_frames'] - self._state['saved_frames']
                self._state['unsaved_events'] = self._state['accepted_events'] - self._state['saved_events']
                snapshot = dict(self._state)
            # Release queued arrays even when disk/encoding failed.
            while not self._queue.empty():
                try:
                    self._queue.get_nowait()
                except queue.Empty:
                    break
            if manifest is not None:
                manifest['finished_utc'] = datetime.now(timezone.utc).isoformat()
                manifest['recording'] = snapshot
                manifest['all_submitted_records_saved'] = not snapshot.get('error') and not any(snapshot.get(k, 0) for k in
                    ('dropped_frames', 'dropped_events', 'unsaved_frames', 'unsaved_events', 'incomplete_frames'))
                try:
                    self._write_manifest(manifest)
                except Exception as exc:
                    with self._lock:
                        self._state['state'] = 'ERROR'
                        self._state['error'] = 'Final manifest write failed: ' + str(exc)
