"""Download and preserve the complete Cricsheet IPL JSON archive."""
from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any

CRICSHEET_IPL_JSON_URL = "https://cricsheet.org/downloads/ipl_json.zip"
# The raw folder contains the source archive, extracted JSON, manifest, and raw DuckDB.
DEFAULT_DATA_ROOT = Path("data/raw")


def _sha256_file(path: Path) -> str:
    """Calculate a file checksum using bounded memory."""
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _safe_member_path(destination: Path, member_name: str) -> Path:
    """Reject ZIP paths that could escape the extraction directory."""
    member = PurePosixPath(member_name)
    # ZIP paths use forward slashes; reject Windows separators and NUL bytes too.
    if "\\" in member_name or "\x00" in member_name:
        raise ValueError(f"Unsafe path in archive: {member_name}")
    if member.is_absolute() or ".." in member.parts or not member.parts:
        raise ValueError(f"Unsafe path in archive: {member_name}")
    target = (destination / Path(*member.parts)).resolve()
    root = destination.resolve()
    if target != root and root not in target.parents:
        raise ValueError(f"Unsafe path in archive: {member_name}")
    return target


def _extract_and_validate(archive_path: Path, destination: Path) -> list[str]:
    """Extract every archive member and validate JSON without changing source files."""
    json_files: list[str] = []
    destination.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive_path) as archive:
        corrupt_member = archive.testzip()
        if corrupt_member is not None:
            raise zipfile.BadZipFile(f"Corrupt archive member: {corrupt_member}")
        members = archive.infolist()
        if not members:
            raise ValueError("The Cricsheet archive is empty.")
        for member in members:
            target = _safe_member_path(destination, member.filename)
            unix_mode = member.external_attr >> 16
            if (unix_mode & 0o170000) == 0o120000:
                raise ValueError(f"Symbolic links are not allowed: {member.filename}")
            if member.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(member) as source, target.open("wb") as output:
                shutil.copyfileobj(source, output)
            if member.filename.lower().endswith(".json"):
                with target.open("r", encoding="utf-8") as json_file:
                    payload = json.load(json_file)
                if not isinstance(payload, dict):
                    raise ValueError(f"Expected a JSON object in {member.filename}")
                json_files.append(member.filename)
    if not json_files:
        raise ValueError("No JSON match files were found in the archive.")
    return sorted(json_files)


def download_ipl_archive(
    data_root: Path | str = DEFAULT_DATA_ROOT,
    *,
    force: bool = False,
    timeout: int = 60,
) -> dict[str, Any]:
    """Download, validate, and preserve every file in the Cricsheet IPL archive.

    The original ZIP and all extracted members remain under data/raw. A complete
    cached archive is reused unless force is enabled.
    """
    root = Path(data_root)
    root.mkdir(parents=True, exist_ok=True)
    archive_path = root / "ipl_json.zip"
    extracted_path = root / "ipl_json"
    manifest_path = root / "download_manifest.json"

    if not force and archive_path.is_file() and extracted_path.is_dir() and manifest_path.is_file():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            if manifest.get("source_url") == CRICSHEET_IPL_JSON_URL:
                # Reuse only a complete download whose archive still matches its checksum.
                archive_is_valid = _sha256_file(archive_path) == manifest.get("archive_sha256")
                members_are_present = all(
                    _safe_member_path(extracted_path, name).is_file()
                    for name in manifest.get("archive_members", [])
                )
                if archive_is_valid and members_are_present:
                    return {**manifest, "status": "already_downloaded"}
        except (OSError, json.JSONDecodeError, ValueError):
            pass

    with tempfile.TemporaryDirectory(prefix="cricsheet_ipl_", dir=root) as temp_name:
        temp_root = Path(temp_name)
        temporary_archive = temp_root / "ipl_json.zip"
        temporary_extraction = temp_root / "ipl_json"
        request = urllib.request.Request(
            CRICSHEET_IPL_JSON_URL,
            headers={"User-Agent": "IPL-Data-Analytics/1.0"},
        )
        with urllib.request.urlopen(request, timeout=timeout) as response:
            with temporary_archive.open("wb") as archive_file:
                shutil.copyfileobj(response, archive_file)

        checksum = _sha256_file(temporary_archive)
        json_files = _extract_and_validate(temporary_archive, temporary_extraction)
        # Record every extracted file, including the licence notice and metadata.
        with zipfile.ZipFile(temporary_archive) as verified_archive:
            archive_members = [
                member.filename for member in verified_archive.infolist() if not member.is_dir()
            ]
        manifest: dict[str, Any] = {
            "source": "Cricsheet",
            "source_url": CRICSHEET_IPL_JSON_URL,
            "downloaded_at_utc": datetime.now(timezone.utc).isoformat(),
            "archive_file": archive_path.name,
            "archive_size_bytes": temporary_archive.stat().st_size,
            "archive_sha256": checksum,
            "extracted_directory": extracted_path.name,
            "json_match_file_count": len(json_files),
            "json_files": json_files,
            "archive_members": archive_members,
            "preservation_policy": (
                "Original ZIP and every archive member are preserved. JSON is parsed "
                "only for validation; no fields, nested objects, or arrays are removed."
            ),
        }
        temporary_manifest = temp_root / "download_manifest.json"
        temporary_manifest.write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        # Replace extracted files only after the new archive has fully validated.
        if extracted_path.exists():
            shutil.rmtree(extracted_path)
        temporary_extraction.replace(extracted_path)
        temporary_archive.replace(archive_path)
        temporary_manifest.replace(manifest_path)
    return {**manifest, "status": "downloaded"}


if __name__ == "__main__":
    print(json.dumps(download_ipl_archive(), indent=2, ensure_ascii=False))
