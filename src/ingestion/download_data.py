"""Download and validate the official Cricsheet IPL JSON archive."""

from __future__ import annotations

import argparse
import logging
import os
import tempfile
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

LOGGER = logging.getLogger(__name__)

CRICSHEET_IPL_JSON_URL = "https://cricsheet.org/downloads/ipl_json.zip"
ARCHIVE_FILENAME = "ipl_json.zip"
DEFAULT_TIMEOUT_SECONDS = 60


class DownloadError(RuntimeError):
    """Raised when the Cricsheet archive cannot be downloaded or validated."""


def download_ipl_json_archive(
    destination_dir: Path | str,
    *,
    force: bool = False,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
) -> Path:
    """Download the IPL JSON archive, validate it, and return its path."""
    if timeout <= 0:
        raise ValueError("timeout must be greater than zero")

    destination = Path(destination_dir).expanduser().resolve()
    destination.mkdir(parents=True, exist_ok=True)
    archive_path = destination / ARCHIVE_FILENAME

    if archive_path.is_file() and not force:
        if zipfile.is_zipfile(archive_path):
            LOGGER.info("Using existing Cricsheet archive: %s", archive_path)
            return archive_path
        LOGGER.warning("Existing archive is invalid; downloading a replacement.")

    request = urllib.request.Request(
        CRICSHEET_IPL_JSON_URL,
        headers={"User-Agent": "IPL-Data-Analytics/1.0"},
    )
    temporary_path: Path | None = None

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            with tempfile.NamedTemporaryFile(
                mode="wb", suffix=".zip", prefix="cricsheet_",
                dir=destination, delete=False
            ) as temporary_file:
                temporary_path = Path(temporary_file.name)
                while chunk := response.read(1024 * 1024):
                    temporary_file.write(chunk)

        if not zipfile.is_zipfile(temporary_path):
            raise DownloadError("The downloaded file is not a valid ZIP archive.")

        with zipfile.ZipFile(temporary_path) as archive:
            corrupt_member = archive.testzip()
            if corrupt_member is not None:
                raise DownloadError(f"Corrupt ZIP member: {corrupt_member}")

        os.replace(temporary_path, archive_path)
        temporary_path = None
        LOGGER.info("Downloaded Cricsheet archive to %s", archive_path)
        return archive_path

    except (urllib.error.URLError, TimeoutError, OSError, zipfile.BadZipFile) as exc:
        raise DownloadError(f"Cricsheet download failed: {exc}") from exc
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def main() -> None:
    """Run the downloader from the command line."""
    parser = argparse.ArgumentParser(
        description="Download the official Cricsheet IPL JSON archive."
    )
    parser.add_argument(
        "--destination", type=Path, default=Path("data/raw/cricsheet"),
        help="Directory in which to save the archive.",
    )
    parser.add_argument(
        "--force", action="store_true",
        help="Download a fresh archive even if a valid one already exists.",
    )
    parser.add_argument(
        "--timeout", type=int, default=DEFAULT_TIMEOUT_SECONDS,
        help="Network timeout in seconds.",
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    print(download_ipl_json_archive(
        args.destination, force=args.force, timeout=args.timeout
    ))


if __name__ == "__main__":
    main()
