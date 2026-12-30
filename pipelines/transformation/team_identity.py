"""Canonical IPL franchise identity rules used during curation.

Historical franchise name changes are mapped to one analytical identity so
season and all-time team analysis does not split the same franchise into
multiple dimension members. Original source names remain preserved in raw JSON.
"""

# These aliases reflect the explicit consolidation previously performed and
# validated in the curated database from the data-cleaning notebook.
TEAM_NAME_ALIASES = {
    "Delhi Daredevils": "Delhi Capitals",
    "Kings XI Punjab": "Punjab Kings",
    "Royal Challengers Bangalore": "Royal Challengers Bengaluru",
    "Pune Warriors": "Pune Warriors India",
    "Rising Pune Supergiants": "Rising Pune Supergiant",
}


def canonical_team_name(team_name: str) -> str:
    """Return the approved canonical franchise name for a source team name.

    Names not listed as historical aliases are returned unchanged. This
    deliberately avoids fuzzy matching or speculative identity resolution.
    """
    return TEAM_NAME_ALIASES.get(team_name, team_name)
