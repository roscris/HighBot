"""Render an offline R/M/K/U replay from saved, hash-checked capture PNGs.

No ROS connection or actuator commands. Every captured frame is retained in a
variable-frame-rate MP4. Source timestamps are rounded to microseconds without
cumulative rounding drift. A final repeated frame holds the last view for 0.1 s.
The MP4 is a viewing derivative; the PNG masks remain the pixel-exact evidence.
"""
import argparse
import bisect
import hashlib
import json
from pathlib import Path
import re
import subprocess
import time

import cv2
import numpy as np


def load_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def source_times_us(rows):
    if not rows:
        raise ValueError('Capture contains no frames')
    first = rows[0]['source_stamp_ns']
    stamps = [r['source_stamp_ns'] for r in rows]
    if any(b <= a for a, b in zip(stamps, stamps[1:])):
        raise ValueError('Source timestamps are not strictly increasing')
    times = [(stamp - first + 500) // 1000 for stamp in stamps]
    if any(b <= a for a, b in zip(times, times[1:])):
        raise ValueError('Distinct frames collapsed at microsecond precision')
    return times


def write_concat(path, times):
    lines = ['ffconcat version 1.0']
    # The last file is repeated only to encode its 0.1-second final display hold.
    extended = times + [times[-1] + 100000]
    for i, stamp in enumerate(extended):
        source = min(i, len(times) - 1)
        lines += [f"file 'frame_{source:08d}.png'", 'option framerate 1000000']
        if i + 1 < len(extended):
            lines.append(f'duration {(extended[i+1]-stamp)/1e6:.6f}')
    path.write_text('\n'.join(lines) + '\n', encoding='ascii')
    return extended


def encode(ffmpeg, concat, output, log):
    command = [str(ffmpeg), '-hide_banner', '-loglevel', 'warning', '-n',
               '-safe', '0', '-f', 'concat', '-i', str(concat), '-an',
               '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18',
               '-bf', '0', '-x264-params', 'fps=60/1:force-cfr=0',
               '-pix_fmt', 'yuv420p', '-fps_mode', 'passthrough',
               '-enc_time_base', '1:1000000', '-video_track_timescale', '1000000',
               '-movflags', '+faststart', str(output)]
    with log.open('wb') as stream:
        result = subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError(f'Encoder failed with {result.returncode}; see {log}')


def verify_video(video, expected_us, ffmpeg):
    capture = cv2.VideoCapture(str(video))
    decoded = 0
    max_error_us = 0.0
    first_dimensions = None
    while True:
        ok, frame = capture.read()
        if not ok:
            break
        if decoded >= len(expected_us):
            raise ValueError('Video contains unexpected extra frames')
        observed_us = capture.get(cv2.CAP_PROP_POS_MSEC) * 1000
        error_us = abs(observed_us - expected_us[decoded])
        if error_us > 2:
            raise ValueError(f'Video timestamp mismatch at frame {decoded}: {error_us} us')
        max_error_us = max(max_error_us, error_us)
        if first_dimensions is None:
            first_dimensions = [frame.shape[1], frame.shape[0]]
        decoded += 1
    capture.release()
    if decoded != len(expected_us):
        raise ValueError(f'Video frame count {decoded} differs from {len(expected_us)}')
    info = subprocess.run([str(ffmpeg), '-hide_banner', '-i', str(video)],
                          capture_output=True, text=True, errors='replace')
    match = re.search(r'Duration: (\d+):(\d+):([0-9.]+)', info.stderr)
    duration = None
    if match:
        duration = int(match[1])*3600 + int(match[2])*60 + float(match[3])
        if abs(duration - expected_us[-1]/1e6) > 0.02:
            raise ValueError('Container duration differs from replay timeline')
    else:
        raise ValueError('Cannot verify container duration')
    with video.open('rb') as source:
        checksum = hashlib.file_digest(source, 'sha256').hexdigest()
    return dict(decoded_frames=decoded, dimensions=first_dimensions,
                max_output_timestamp_error_us=max_error_us,
                container_duration_s=duration, sha256=checksum)


def coordinator_lookup(path):
    observed = []
    for line in path.open(encoding='utf-8'):
        item = json.loads(line)
        if item['kind'] == 'coordinator':
            observed.append((item['unix'], item['value']))
    times = [item[0] for item in observed]
    if any(b < a for a, b in zip(times, times[1:])):
        raise ValueError('Coordinator clock moved backwards')
    def lookup(stamp_ns):
        i = bisect.bisect_right(times, stamp_ns/1e9) - 1
        return observed[i][1] if i >= 0 else {}
    return lookup


POSITIONS = {'R': (22, 160), 'M': (480, 160), 'K': (22, 456), 'U': (480, 456)}


def render(row, capture, elapsed_s, context, identifiers, endpoint_number, last_endpoint_s):
    canvas = np.full((800, 864, 3), 246, dtype=np.uint8)
    ink = (42, 44, 46)
    def text(value, x, y, size=.56, color=ink):
        if cv2.getTextSize(value, cv2.FONT_HERSHEY_SIMPLEX, size, 1)[0][0] > 842-x:
            raise ValueError('Replay text exceeds canvas: ' + value)
        cv2.putText(canvas, value, (x, y), cv2.FONT_HERSHEY_SIMPLEX, size,
                    color, 1, cv2.LINE_AA)
    slot = context.get('active_slot')
    bottle = slot+1 if slot is not None else None
    label = ' / '.join(identifiers.get(bottle, [])) if bottle else '--'
    text('HighBot | Actual algorithm mask replay', 22, 31, .76)
    text(f't={elapsed_s:.3f} s  |  record={row["record_index"]}  |  B{bottle or "--"}: {label}', 22, 60)
    pump = 'ON' if row['pump_command_running'] else 'OFF'
    text(f'{row["coordinator_state"]}  |  round={context.get("titration_round", "--")}  |  pump command={pump}', 22, 86)
    decision = row.get('decision') or {}
    delta = decision.get('delta_f')
    dtext = '--' if delta is None else f'{delta:.4f}'
    text(f'f={row["f"]:.4f}   df={dtext}   q={row["q"]:.4f}   C={str(row["C"]).upper()}', 22, 113, .64)
    titles = {'R': 'R | Original reaction ROI', 'M': 'M | Colour candidate mask',
              'K': 'K | Retained grid mask', 'U': 'U | M AND K'}
    for name, (x, y) in POSITIONS.items():
        path = (capture/row['files'][name]).resolve()
        if not path.is_relative_to(capture.resolve()):
            raise ValueError('Capture image path escaped session')
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != row['sha256'][name]:
            raise ValueError('Source PNG checksum mismatch: ' + str(path))
        frame = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_UNCHANGED)
        if frame is None or frame.shape[:2] != (121, 181):
            raise ValueError('Unexpected ROI shape')
        if name != 'R':
            if frame.ndim != 2 or not np.all((frame == 0) | (frame == 255)):
                raise ValueError('Mask is not binary')
            frame = cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR)
        enlarged = cv2.resize(frame, (362, 242), interpolation=cv2.INTER_NEAREST)
        canvas[y:y+242, x:x+362] = enlarged
        cv2.rectangle(canvas, (x-1, y-1), (x+362, y+242), (180, 180, 180), 1)
        text(titles[name], x, y-14, .59)
    baseline = row.get('baseline_f0')
    f0 = '--' if baseline is None else f'{baseline:.4f}'
    hold = decision.get('hold_s')
    hold_text = '--' if hold is None else f'{hold:.3f}s'
    text(f'f0={f0}  P={row["P"]}  hold={hold_text}  consecutive={decision.get("consecutive_qualifying_frames", "--")}', 22, 722)
    if row.get('endpoint_emitted_this_frame'):
        text(f'NATURAL ENDPOINT #{endpoint_number} EMITTED', 22, 747, .64, (30, 110, 0))
    elif not decision.get('evaluated'):
        text(f'Preview only - no endpoint evaluation | endpoints so far: {endpoint_number}', 22, 747, .52)
    else:
        event = '--' if last_endpoint_s is None else f'{last_endpoint_s:.3f}s'
        text(f'Decision: {decision.get("status", "--")} | last endpoint #{endpoint_number}: {event}', 22, 747, .52)
    text('Source-time replay | white = selected | original PNGs are the exact mask data', 22, 778, .50)
    return canvas, bottle


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--run-journal', type=Path, required=True)
    parser.add_argument('--conditions', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--work-dir', type=Path, required=True)
    parser.add_argument('--ffmpeg', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Existing replay is preserved; choose or clear only a rebuildable output explicitly')
    if args.work_dir.exists() and any(args.work_dir.iterdir()):
        parser.error('Work directory must be empty')
    manifest = load_json(args.capture/'manifest.json')
    if not manifest.get('closed_cleanly') or not manifest.get('all_submitted_records_saved'):
        parser.error('Capture is not closed and complete')
    rows = [json.loads(line) for line in (args.capture/'frames.jsonl').open(encoding='utf-8')]
    if len(rows) != manifest['recording']['saved_frames']:
        parser.error('Manifest frame count mismatch')
    times = source_times_us(rows)
    lookup = coordinator_lookup(args.run_journal)
    conditions = load_json(args.conditions)
    identifiers = {b['bottle_number']: b.get('operator_identifiers', [b['sample_id']]) for b in conditions['bottles']}
    args.work_dir.mkdir(parents=True, exist_ok=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    work_root = args.work_dir.resolve()
    endpoint_number = 0
    last_endpoint_s = None
    endpoints = []
    generated = []
    preview_path = args.output.with_suffix('.preview.png')
    progress = time.monotonic()
    index_path = args.output.with_suffix('.frames.jsonl')
    with index_path.open('w', encoding='utf-8') as index:
        for i, (row, stamp) in enumerate(zip(rows, times)):
            if row.get('endpoint_emitted_this_frame'):
                endpoint_number += 1
                last_endpoint_s = stamp/1e6
            frame, bottle = render(row, args.capture, stamp/1e6,
                                   lookup(row['processed_ros_time_ns']), identifiers,
                                   endpoint_number, last_endpoint_s)
            path = args.work_dir/f'frame_{i:08d}.png'
            ok, encoded = cv2.imencode('.png', frame, [cv2.IMWRITE_PNG_COMPRESSION, 3])
            if not ok:
                raise RuntimeError('Composite PNG encode failed')
            path.write_bytes(encoded.tobytes())
            generated.append(path)
            if row.get('endpoint_emitted_this_frame'):
                endpoints.append(dict(bottle_number=bottle, record_index=row['record_index'],
                                      replay_time_s=stamp/1e6, event_sequence=endpoint_number))
                if endpoint_number == 1:
                    preview_path.write_bytes(encoded.tobytes())
            index.write(json.dumps(dict(video_frame=i, record_index=row['record_index'],
                                        source_stamp_ns=row['source_stamp_ns'], replay_time_us=stamp,
                                        bottle_number=bottle, endpoint_emitted=bool(row.get('endpoint_emitted_this_frame'))))+'\n')
            if time.monotonic() - progress > 20:
                print(json.dumps({'stage': 'rendering', 'frames': i+1, 'total': len(rows)}), flush=True)
                progress = time.monotonic()
    concat = args.work_dir/'input.ffconcat'
    expected = write_concat(concat, times)
    generated.append(concat)
    print(json.dumps({'stage': 'encoding', 'unique_source_frames': len(rows)}), flush=True)
    log = args.output.with_suffix('.ffmpeg.log')
    encode(args.ffmpeg, concat, args.output, log)
    print(json.dumps({'stage': 'verifying_all_frames_and_timestamps'}), flush=True)
    verification = verify_video(args.output, expected, args.ffmpeg)
    report = dict(schema=1, run_id=conditions['run_id'], capture=str(args.capture),
                  video=str(args.output), unique_source_frames=len(rows),
                  source_span_s=(rows[-1]['source_stamp_ns']-rows[0]['source_stamp_ns'])/1e9,
                  output_frames=len(expected), final_repeated_hold_s=.1,
                  timeline='Original source timestamps, relative to first raw capture; rounded to microseconds. No accelerated waiting periods or interpolated masks.',
                  all_source_frames_retained=True, all_endpoint_frames_retained=True,
                  endpoints=endpoints, verification=verification,
                  layout='R original ROI; M colour candidates; K retained grid; U=M AND K. 2x nearest-neighbour enlargement.',
                  source_png_hashes_checked=len(rows)*4, conditions=str(args.conditions),
                  limitations=['Offline derivative of actual saved PNGs, not a separately acquired video.',
                               'H264 replay is for viewing; original PNGs remain pixel-exact.',
                               'Times are raw capture source times, not calibrated exposure, motor or final-drop times.',
                               'The missing final ten-second ROI tail cannot be reconstructed.'],
                  raw_data_modified=False, actuator_commands_sent=False)
    args.output.with_suffix('.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    # Remove only files this run generated inside the explicitly supplied work dir.
    for path in generated:
        if path.resolve().parent != work_root or path.is_symlink():
            raise RuntimeError('Refusing unsafe temporary-file cleanup')
        path.unlink()
    print(json.dumps(report, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
