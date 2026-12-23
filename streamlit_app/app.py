"""Streamlit application entry point."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from streamlit_app.common import page
from streamlit_app.pages import overview, match_analysis

{"Overview": overview.render, "Match Analysis": match_analysis.render}[page]()
