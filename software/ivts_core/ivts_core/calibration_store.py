"""Power-loss-conscious JSON storage for alignment calibration records."""
import hashlib
import json
import math
import os
from pathlib import Path
from typing import Any

try:
    from .stage_config import OPERATOR_COORDINATE_FRAME, TEACH_MAX_OFFSET_MM
except ImportError:
    from stage_config import OPERATOR_COORDINATE_FRAME, TEACH_MAX_OFFSET_MM


def _finite_tree(value: Any) -> bool:
    if isinstance(value, bool) or value is None or isinstance(value, (str, int)):
        return True
    if isinstance(value, float):
        return math.isfinite(value)
    if isinstance(value, list):
        return all(_finite_tree(item) for item in value)
    if isinstance(value, dict):
        return all(isinstance(key, str) and _finite_tree(item) for key, item in value.items())
    return False


def canonical_bytes(record: dict) -> bytes:
    payload = dict(record)
    payload.pop('integrity', None)
    if not _finite_tree(payload):
        raise ValueError('record contains unsupported or non-finite values')
    return json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(',', ':'),
        allow_nan=False,
    ).encode('utf-8')


def with_integrity(record: dict) -> dict:
    output = dict(record)
    output['integrity'] = {'canonical_sha256': hashlib.sha256(canonical_bytes(output)).hexdigest()}
    return output


SLOT_COUNT = 4
SLOT_PITCH_MM = 64.0
SLOT_NOMINAL_X0_MM = {'0': 216.0, '1': 152.0, '2': 88.0, '3': 24.0}
# Teaching may exceed the automatic 24..216 mm soft envelope (the end slots sit
# exactly on its edge), but never closer than the guard to the mechanical stops.
# CAD rack overhang (02 v9, ±14 mm) does not move these stop planes.
MECHANICAL_MIN_X0_MM = 0.0
MECHANICAL_MAX_X0_MM = 240.0
TEACH_MECHANICAL_GUARD_MM = 2.0


def validate_record(record: dict) -> dict:
    if not isinstance(record, dict):
        raise ValueError('unsupported calibration record')
    schema = record.get('schema')
    if isinstance(schema, int) and 1 <= schema <= 6:
        raise ValueError('legacy coordinate frame requires four-slot operator reteach')
    if schema != 7:
        raise ValueError('unsupported calibration record')
    if record.get('coordinate_frame') != OPERATOR_COORDINATE_FRAME:
        raise ValueError('calibration coordinate frame does not match the operator front view')
    if record.get('kind') != 'ivts_slot_teach_calibration':
        raise ValueError('invalid calibration kind')
    integrity = record.get('integrity')
    if not isinstance(integrity, dict):
        raise ValueError('missing calibration integrity')
    expected = hashlib.sha256(canonical_bytes(record)).hexdigest()
    if integrity.get('canonical_sha256') != expected:
        raise ValueError('calibration integrity mismatch')
    if record.get('passed') is not True:
        raise ValueError('calibration record is not usable')
    if record.get('datum_source') != 'operator_taught_slot_positions':
        raise ValueError('unsupported calibration datum source')
    if int(record.get('slot_count', 0)) != SLOT_COUNT:
        raise ValueError('calibration slot count does not match current tray geometry')
    if abs(float(record.get('slot_pitch_mm', 0.0)) - SLOT_PITCH_MM) > 1e-6:
        raise ValueError('calibration slot pitch does not match current tray geometry')
    nominal = record.get('slot_nominal_x0_mm')
    taught = record.get('slot_taught_x0_mm')
    if not isinstance(nominal, dict) or not isinstance(taught, dict):
        raise ValueError('calibration slot tables are missing')
    if sorted(nominal) != sorted(SLOT_NOMINAL_X0_MM) or sorted(taught) != sorted(SLOT_NOMINAL_X0_MM):
        raise ValueError('calibration must cover all four slots exactly once')
    for key, expected_nominal in SLOT_NOMINAL_X0_MM.items():
        nominal_value = float(nominal[key])
        taught_value = float(taught[key])
        if not math.isfinite(nominal_value) or not math.isfinite(taught_value):
            raise ValueError('calibration slot coordinates contain non-finite values')
        if abs(nominal_value - expected_nominal) > 1e-6:
            raise ValueError('calibration nominal slot coordinates do not match current geometry')
        if not (MECHANICAL_MIN_X0_MM + TEACH_MECHANICAL_GUARD_MM - 1e-6
                <= taught_value
                <= MECHANICAL_MAX_X0_MM - TEACH_MECHANICAL_GUARD_MM + 1e-6):
            raise ValueError('taught slot coordinate enters the mechanical-end guard zone')
        if abs(taught_value - nominal_value) > TEACH_MAX_OFFSET_MM + 1e-6:
            raise ValueError('taught slot offset exceeds the allowed teach range')
    return record


def load_record(path: str) -> dict | None:
    file_path = Path(os.path.expanduser(path))
    if not file_path.exists():
        return None
    with file_path.open('r', encoding='utf-8') as handle:
        return validate_record(json.load(handle))


def atomic_write_json(path: str, record: dict) -> dict:
    file_path = Path(os.path.expanduser(path))
    file_path.parent.mkdir(parents=True, exist_ok=True)
    complete = with_integrity(record)
    validate_record(complete)
    temp_path = file_path.with_suffix(file_path.suffix + '.tmp')
    data = json.dumps(complete, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False) + '\n'
    try:
        with temp_path.open('w', encoding='utf-8', newline='\n') as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_path, file_path)
        try:
            directory_fd = os.open(str(file_path.parent), os.O_RDONLY)
        except (AttributeError, OSError):
            directory_fd = None
        if directory_fd is not None:
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
    finally:
        if temp_path.exists():
            temp_path.unlink()
    return load_record(str(file_path))
