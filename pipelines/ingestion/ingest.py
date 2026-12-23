"""Command-line entry point for the IPL source ingestion workflow."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from connectors.cricsheet.downloader import DEFAULT_DATA_ROOT, download_ipl_archive


def main() -> None:
    """Run the Cricsheet IPL download and preservation step."""
    parser = argparse.ArgumentParser(
        description="Download and preserve the complete Cricsheet IPL JSON dataset."
    )
    parser.add_argument("--data-root", type=Path, default=DEFAULT_DATA_ROOT)
    parser.add_argument(
        "--force",
        action="store_true",
        help="Download and validate a fresh archive even if one already exists.",
    )
    args = parser.parse_args()
    result = download_ipl_archive(data_root=args.data_root, force=args.force)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
