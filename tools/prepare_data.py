"""Verify and extract local data archives without a ROS or hardware connection."""
from pathlib import Path
import argparse
import hashlib
import json
import zipfile


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def extract_verified(archive, root, expected):
    if digest(archive) != expected:
        raise ValueError(f'Archive SHA-256 mismatch: {archive.name}')
    target = (root / 'data/raw').resolve()
    with zipfile.ZipFile(archive) as z:
        for info in z.infolist():
            output = (target / info.filename).resolve()
            if not output.is_relative_to(target):
                raise ValueError('Archive member escapes data/raw')
            if info.is_dir():
                output.mkdir(parents=True, exist_ok=True)
                continue
            data = z.read(info)
            if output.exists():
                if hashlib.sha256(data).hexdigest() != digest(output):
                    raise ValueError(f'Existing file differs; preserve and inspect it: {output}')
            else:
                output.parent.mkdir(parents=True, exist_ok=True)
                output.write_bytes(data)
        print(f'{archive.name}: verified and extracted {len(z.infolist())} files')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--images', type=Path, help='Downloaded HighBot_raw_images.zip')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    entries = json.loads((root / 'data/assets.json').read_text(encoding='utf-8'))['files']
    hashes = {entry['name']: entry['sha256'] for entry in entries}
    extract_verified(root / 'data/HighBot_logs.zip', root, hashes['HighBot_logs.zip'])
    if args.images:
        extract_verified(args.images.resolve(), root, hashes['HighBot_raw_images.zip'])


if __name__ == '__main__':
    main()
