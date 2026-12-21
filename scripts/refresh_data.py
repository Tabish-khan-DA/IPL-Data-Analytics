"""Refresh original source data, then incrementally update curated data."""
from src.ingestion.refresh_database import refresh_database
from src.processing.build_database import build_processed_database


def main():
    raw_result = refresh_database(force_download=True)
    processed_result = build_processed_database()
    print("Raw ingestion:", raw_result)
    print("Processed matches updated:", processed_result["matches_changed"])
    print("Processed database:", processed_result["processed_path"])
    print(processed_result["season_counts"].to_string(index=False))


if __name__ == "__main__":
    main()
