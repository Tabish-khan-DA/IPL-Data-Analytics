"""Reusable Pandas cleaning rules for the curated IPL dataset."""
import pandas as pd


def standardize_match_seasons(matches: pd.DataFrame) -> pd.DataFrame:
    """Return a cleaned copy with calendar-year season labels.

    The original Cricsheet label is retained in source_season. Match date
    determines the canonical year; rows without a valid date retain source.
    """
    cleaned = matches.copy()
    if "source_season" not in cleaned.columns:
        cleaned["source_season"] = cleaned["season"]
    match_dates = pd.to_datetime(cleaned["match_date"], errors="coerce")
    has_date = match_dates.notna()
    cleaned.loc[has_date, "season"] = match_dates.loc[has_date].dt.year.astype(str)
    cleaned["season"] = cleaned["season"].astype("string")
    cleaned["source_season"] = cleaned["source_season"].astype("string")
    return cleaned
