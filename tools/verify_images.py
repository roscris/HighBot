"""Verify every saved PNG against its original per-frame SHA-256 record."""
from pathlib import Path
import argparse
import hashlib
import json
import zipfile

root = Path(__file__).resolve().parents[1]
capture = root / 'data/raw/capture'
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--archive', type=Path, help='Verify the image ZIP directly, without extracting 50,600 PNG files')
args = parser.parse_args()
archive = zipfile.ZipFile(args.archive) if args.archive else None
checked = set()
records = 0
with (capture / 'frames.jsonl').open(encoding='utf-8-sig') as f:
    for line in f:
        if not line.strip():
            continue
        row = json.loads(line)
        records += 1
        for key, rel in row['files'].items():
            if rel is None:
                continue
            path = (capture / rel).resolve()
            if not path.is_relative_to(capture.resolve()):
                raise SystemExit('Image path escapes capture directory')
            expected = row['sha256'][key]
            data = archive.read('capture/' + rel.replace('\\', '/')) if archive else path.read_bytes()
            if hashlib.sha256(data).hexdigest() != expected:
                raise SystemExit(f'Image missing or changed: {rel}')
            checked.add(rel)
if archive:
    archive.close()
print(json.dumps({'frame_records': records, 'verified_pngs': len(checked)}, indent=2))
