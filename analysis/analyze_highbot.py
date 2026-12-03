"""Recompute manuscript and Supporting Information tables from archived observations.

Usage:
    python analysis/analyze_highbot.py --root /path/to/HighBot --output /path/to/results

Requires only the Python 3.10+ standard library (no ROS 2 or hardware dependencies).
"""
from pathlib import Path
import argparse
import collections
import csv
import hashlib
import json
import re
import statistics

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
ap.add_argument('--output', type=Path)
args = ap.parse_args()

root = args.root.resolve()
out = args.output.resolve() if args.output else root / 'results'
out.mkdir(parents=True, exist_ok=True)

read = lambda p: json.loads(p.read_text(encoding='utf-8-sig'))
lines = lambda p: [json.loads(s) for s in p.read_text(encoding='utf-8-sig').splitlines() if s]


def save(name, rows):
    if not rows:
        return
    with (out / name).open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def jwrite(name, obj):
    (out / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


cap = root / 'data/raw/capture'
base = root / 'data/raw/run'
frames = lines(cap / 'frames.jsonl')
events = lines(cap / 'events.jsonl')
checks = read(base / 'verification.json')

ep = [r for r in frames if r.get('endpoint_emitted_this_frame')]
assert len(ep) == 7

natural = checks['natural_endpoints']
counter = collections.Counter()
rounds = []
replays = []
shorts = []
rechecks = []
inspect_details = []
trans = [e for e in events if e['event'] == 'coordinator_state_observed']

for ordinal, (f, e) in enumerate(zip(ep, natural), 1):
    assert f['record_index'] == e['record_index']
    bottle = e['bottle_number']
    counter[bottle] += 1
    rn = counter[bottle]
    b = next(v for v in checks['bottles'] if v['bottle_number'] == bottle)
    pump = b['pump_intervals'][rn - 1]
    wait = b['post_wait_intervals'][rn - 1]
    post = next(x for x in trans if x.get('next') == 'POST_WAIT' and x['observed_ros_time_ns'] > f['source_stamp_ns'])
    idx = trans.index(post)
    ins = trans[idx + 1]
    nxt = trans[idx + 2]
    assert ins['next'] == 'INSPECT_SAMPLE'

    # Match coordinator's observed stir-hold interval and processing clock (Table 1 & Table S8)
    waitframes = [
        v for v in frames
        if wait['start_observed_unix'] <= v['processed_ros_time_ns'] / 1e9 <= wait['end_observed_unix']
    ]
    start = next(x for x in reversed(trans[:idx]) if x['next'] == 'TITRATING')
    segment = [
        v for v in frames
        if start['observed_ros_time_ns'] <= v['processed_ros_time_ns'] <= f['processed_ros_time_ns']
        and (v.get('decision') or {}).get('evaluated')
        and v['coordinator_state'] == 'TITRATING'
    ]

    chunks = []
    chunk = []
    count = 0
    start_t = None
    pred = None
    first = None
    for v in segment:
        d = v['decision']
        t = d['titration_elapsed_s']
        condition = (
            t >= 2
            and (max(0, v['P'] - v['baseline_P0']) >= 8000 or max(0, v['f'] - v['baseline_f0']) >= 0.08)
            and v['q'] >= 0.45
            and v['C']
        )
        assert condition == d['condition_met'], v['record_index']
        if condition:
            if first is None:
                first = v
            if count == 0:
                start_t = t
            count += 1
            chunk.append(v)
            if count >= 10 and t - start_t >= 1 and pred is None:
                pred = v
        else:
            if chunk:
                chunks.append(chunk)
                chunk = []
            count = 0
            start_t = None
    if chunk:
        chunks.append(chunk)
    assert pred and pred['record_index'] == f['record_index'], (bottle, rn, pred and pred['record_index'])

    for ck in chunks:
        if not ck[-1]['endpoint_emitted_this_frame']:
            shorts.append({
                'bottle': bottle,
                'round': rn,
                'start_record': ck[0]['record_index'],
                'end_record': ck[-1]['record_index'],
                'frames': len(ck),
                'start_elapsed_s': ck[0]['decision']['titration_elapsed_s'],
                'end_elapsed_s': ck[-1]['decision']['titration_elapsed_s'],
            })

    recheck_outcome = 'Re-dose' if nxt['next'] == 'TITRATING' else 'Complete'
    rd = {
        'event': ordinal,
        'bottle': bottle,
        'round': rn,
        'endpoint_record': f['record_index'],
        'pump_s': pump['duration_s'],
        'baseline_f0': f['baseline_f0'],
        'endpoint_f': f['f'],
        'delta_f': f['decision']['delta_f'],
        'q': f['q'],
        'C': f['C'],
        'consecutive_frames': f['decision']['consecutive_qualifying_frames'],
        'hold_s': f['decision']['hold_s'],
        'wait_s': wait['duration_s'],
        'wait_last30_median_f': statistics.median(v['f'] for v in waitframes[-30:]),
        'recheck_result': recheck_outcome,
        'publication_to_stop_received_s': e['publication_to_stop_receipt_in_vision_s'],
    }
    rounds.append(rd)
    replays.append({
        'event': ordinal,
        'bottle': bottle,
        'round': rn,
        'first_single_frame_record': first['record_index'],
        'full_rule_record': pred['record_index'],
        'original_endpoint_record': f['record_index'],
        'advance_without_persistence_s': f['decision']['titration_elapsed_s'] - first['decision']['titration_elapsed_s'],
        'short_transient_first': any(
            first['record_index'] == c['start_record'] for c in shorts if c['bottle'] == bottle and c['round'] == rn
        ),
    })

    active = [
        v for v in frames
        if v['coordinator_state'] == 'INSPECT_SAMPLE'
        and ins['observed_ros_time_ns'] <= v['processed_ros_time_ns'] < nxt['observed_ros_time_ns']
        and v['purpose'] == 'live_processing'
    ]
    pos = 0
    pre = []
    branch = None
    decisive = None
    for v in active:
        absolute = (v['P'] >= 8000 or v['f'] >= 0.14) and v['q'] >= 0.45 and v['C']
        if absolute:
            pos += 1
        else:
            pos = 0
        if branch is None:
            if pos >= 3:
                branch = 'standard_absolute'
                decisive = v
            else:
                if len(pre) < 3:
                    pre.append(v['P'])
                if len(pre) >= 3 and (
                    statistics.median(pre) > 18000 or statistics.median(pre) / v['reaction_area'] > 0.35
                ):
                    branch = 'high_background_baseline'
                    decisive = v
        inspect_details.append({
            'event': ordinal,
            'bottle': bottle,
            'round': rn,
            'record_index': v['record_index'],
            'inspection_age_s': (v['processed_ros_time_ns'] - ins['observed_ros_time_ns']) / 1e9,
            'P': v['P'],
            'f': v['f'],
            'q': v['q'],
            'C': v['C'],
            'absolute_rule': absolute,
            'consecutive_absolute': pos,
            'pre_baseline_samples': ';'.join(map(str, v['pre_baseline_samples'])),
            'pre_baseline_ready': v['pre_baseline_ready'],
            'branch_at_frame': branch or '',
        })
    if branch is None:
        branch = 'low_color_redose_after_baseline_lock'
        decisive = next((v for v in active if v.get('pre_baseline_ready')), active[-1])
    assert (branch == 'low_color_redose_after_baseline_lock') == (nxt['next'] == 'TITRATING')
    rechecks.append({
        'event': ordinal,
        'bottle': bottle,
        'round': rn,
        'first_live_record': active[0]['record_index'],
        'decision_record': decisive['record_index'],
        'last_live_record': active[-1]['record_index'],
        'decision_f': decisive['f'],
        'decision_q': decisive['q'],
        'decision_C': decisive['C'],
        'pre_baseline_median_f': statistics.median(pre) / decisive['reaction_area'] if len(pre) >= 3 else None,
        'branch': branch,
        'observed_next_state': nxt['next'],
        'result': recheck_outcome,
    })

save('table1_s8_dosing_rounds_summary.csv', rounds)
save('table_s9_recheck_branches.csv', rechecks)
save('table_s9_recheck_frame_audit.csv', inspect_details)
save('table_s10_offline_persistence_replay.csv', replays)
save('table_s11_transient_color_spikes.csv', shorts)
save(
    'fig8_colorimetric_trajectory_frames.csv',
    [
        {
            'record_index': f['record_index'],
            'source_stamp_ns': f['source_stamp_ns'],
            'processed_ros_time_ns': f['processed_ros_time_ns'],
            'time_from_first_frame_s': (f['source_stamp_ns'] - frames[0]['source_stamp_ns']) / 1e9,
            'state': f['coordinator_state'],
            'purpose': f['purpose'],
            'f': f['f'],
            'P': f['P'],
            'q': f['q'],
            'C': f['C'],
            'endpoint': f['endpoint_emitted_this_frame'],
        }
        for f in frames
    ],
)

flow = read(root / 'data/raw/flow/summary.json')
rates = [x['delivered_ml'] * 60 / x['duration_s'] for x in flow['trials']]
mean = statistics.mean(rates)
flow_rows = [
    {
        **x,
        'after_stop_dripping': (
            'No residual dripping after pump stop (visual check)'
            if not str(x.get('after_stop_dripping', '')).isascii()
            else x.get('after_stop_dripping', '')
        ),
    }
    for x in flow['trials']
]
save('table_s6_iodine_flow_calibration.csv', flow_rows)

formulas = [
    ('Sample 1', 'K24HD/HT-1', 'CYIQNCPLG', 'C43H66N12O12S2', 1007.4437, 1, 4.783, 100.00),
    ('Sample 2', 'K4HD', 'IFCNKSMLMECWRI', 'C78H123N21O18S4', 590.9461, 3, 9.699, 96.65),
    ('Sample 3', 'K5HD', 'ATCIFDRRGRCFYI', 'C76H116N24O18S2', 573.2834, 3, 9.677, 97.64),
    ('Sample 4', 'K6HD', 'GFCQRSIPPICFPN', 'C71H106N20O17S2', 788.3798, 2, 9.707, 96.41),
    ('Sample 5', 'K17HD', 'CVLRFWKMGPAEFVRC', 'C89H135N25O18S3', 646.9915, 3, 9.701, 87.80),
    ('Sample 6', 'K23HD', 'CKNFSQSDSPC', 'C48H73N15O18S2', 606.7409, 2, 3.104, 93.21),
]
atomic = {
    'C': 12.0,
    'H': 1.00782503223,
    'N': 14.00307400443,
    'O': 15.99491461957,
    'S': 31.9720711744,
}
proton = 1.007276466621
mass = []
for sample, raw, seq, formula, mz, z, rt, area in formulas:
    m = sum(atomic[a] * int(n or 1) for a, n in re.findall(r'([A-Z][a-z]?)(\d*)', formula))
    obs = z * mz - z * proton
    mass.append({
        'sample': sample,
        'source_id': raw,
        'sequence_C_terminal_amide': seq + '\u2013NH2',
        'formula': formula,
        'calculated_mass_Da': m,
        'measured_mz': mz,
        'charge': z,
        'observed_neutral_mass_Da': obs,
        'error_ppm': (obs - m) / m * 1e6,
        'rt_min': rt,
        'reported_TIC_area_percent': area,
    })
save('table2_s12_lcms_mass_assignments.csv', mass)

dose = []
precursor = {
    1: mass[0]['calculated_mass_Da'] + 2 * atomic['H'],
    2: 1769.82378091 + 2 * atomic['H'],
    3: 1716.83408535 + 2 * atomic['H'],
    4: 1574.74862439 + 2 * atomic['H'],
}
for b in checks['bottles']:
    bn = b['bottle_number']
    t = sum(p['duration_s'] for p in b['pump_intervals'])
    v = mean * t / 60
    firstv = mean * b['pump_intervals'][0]['duration_s'] / 60
    peptide_umol = 5000 / precursor[bn]
    dose.append({
        'bottle': bn,
        'precursor_mass_Da': precursor[bn],
        'peptide_umol_from_5mg': peptide_umol,
        'pump_total_s': t,
        'dispensed_total_uL': 1000 * v,
        'dispensed_I2_umol': 100 * v,
        'first_equivalents': 100 * firstv / peptide_umol,
        'total_equivalents': 100 * v / peptide_umol,
    })
save('table_s7_dosing_stoichiometry.csv', dose)

result = {
    'frames': len(frames),
    'events': len(events),
    'endpoint_count': len(ep),
    'recheck_count': len(rechecks),
    'supplement_rounds': sum(r['result'] == 'Re-dose' for r in rechecks),
    'full_rule_exact_record_matches': len(replays),
    'short_transients': len(shorts),
    'short_transient_lengths': [r['frames'] for r in shorts],
    'advance_s_range': [
        min(r['advance_without_persistence_s'] for r in replays),
        max(r['advance_without_persistence_s'] for r in replays),
    ],
    'pump_total_s': sum(r['pump_s'] for r in rounds),
    'dispensed_total_uL': sum(r['dispensed_total_uL'] for r in dose),
    'mean_iodine_flow_ml_min': mean,
    'sample_sd_iodine_flow': statistics.stdev(rates),
    'inspection_branch_counts': dict(collections.Counter(r['branch'] for r in rechecks)),
    'source_hashes': {
        p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in [
            cap / 'frames.jsonl',
            cap / 'events.jsonl',
            base / 'verification.json',
            root / 'software/ivts_core/ivts_core/image_processor.py',
            root / 'data/lcms/method.json',
        ]
    },
    'scope': 'Offline numerical verification and persistence-rule replay from archived logs; dispensed volumes computed from triplicate iodine volumetric flow calibrations.',
}
jwrite('summary_metrics.json', result)
jwrite(
    'tables.json',
    {
        'rounds': rounds,
        'rechecks': rechecks,
        'replays': replays,
        'shorts': shorts,
        'mass': mass,
        'dose': dose,
    },
)
print(json.dumps(result, ensure_ascii=False, indent=2))
