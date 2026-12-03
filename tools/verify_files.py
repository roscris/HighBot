"""Check packaged files against the release checksum manifest (no network)."""
from pathlib import Path
import csv
import hashlib

root = Path(__file__).resolve().parents[1]
count = 0
with (root / 'provenance/SHA256SUMS.csv').open(encoding='utf-8-sig', newline='') as f:
    for row in csv.DictReader(f):
        p = root / row['path']
        h = hashlib.sha256()
        with p.open('rb') as data:
            for part in iter(lambda: data.read(1024 * 1024), b''):
                h.update(part)
        if h.hexdigest() != row['sha256']:
            raise SystemExit(f'File differs: {row["path"]}')
        count += 1
print(f'Verified {count} packaged files.')
