"""Read every JSON member from the Cricsheet archive without parsing or filtering it."""
import hashlib
import zipfile
from pathlib import Path


def inspect_archive(archive_path):
    result = {}
    with zipfile.ZipFile(archive_path) as archive:
        for name in sorted(n for n in archive.namelist() if not n.endswith("/") and n.lower().endswith(".json")):
            raw = archive.read(name)
            result[Path(name).stem] = {
                "name": name,
                "sha256": hashlib.sha256(raw).hexdigest(),
                "source_json": raw.decode("utf-8-sig"),
            }
    return result
