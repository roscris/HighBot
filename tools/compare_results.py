"""Compare generated numerical outputs with the archived paper tables."""
from pathlib import Path
import argparse
import hashlib
import json

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output', type=Path, default=root / 'results')
args = parser.parse_args()
checked = []
for source in sorted((root / 'data/expected_results').iterdir()):
    dest = args.output / source.name
    if not dest.exists():
        raise SystemExit(f'Missing result: {source.name}; run analysis/analyze_highbot.py first')
    if dest.read_bytes() != source.read_bytes():
        raise SystemExit(f'Result differs: {source.name}')
    checked.append(source.name)
print(json.dumps({'byte_identical_results': len(checked), 'files': checked}, ensure_ascii=False, indent=2))
