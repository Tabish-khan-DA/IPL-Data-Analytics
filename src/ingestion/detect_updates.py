"""Read Cricsheet JSON files without discarding their original contents."""
import hashlib
import json
import zipfile
from pathlib import Path


def inspect_archive(archive_path):
    result = {}
    with zipfile.ZipFile(archive_path) as archive:
        for name in sorted(n for n in archive.namelist() if n.lower().endswith(".json")):
            raw = archive.read(name)
            source_json = raw.decode("utf-8-sig")
            payload = json.loads(source_json)
            if isinstance(payload, dict) and isinstance(payload.get("info"), dict):
                result[Path(name).stem] = {
                    "name": name,
                    "sha256": hashlib.sha256(raw).hexdigest(),
                    "payload": payload,
                    "source_json": source_json,
                }
    return result
