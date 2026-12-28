"""Sidebar data source: sample data or uploaded exports."""

from dataclasses import dataclass
from pathlib import Path

import streamlit as st

from seo_dashboard.loading import read_exports

SAMPLE = Path(__file__).resolve().parents[2] / "sample_data"
REQUIRED = {"dates": "Chart.csv", "pages": "Pages.csv", "queries": "Queries.csv"}


@dataclass
class DashboardData:
    """Cleaned reports by type ("dates", "pages", "queries") for both periods."""

    current: dict
    previous: dict
    current_log: list
    previous_log: list
    is_sample: bool


def sample(period):
    return [(p.name, p.read_bytes()) for p in sorted((SAMPLE / period).glob("*.csv"))]


def upload(label):
    files = st.file_uploader(label, ["zip", "csv"], accept_multiple_files=True)
    return [(f.name, f.getvalue()) for f in files]


def choose_files():
    """Draw the sidebar and return (current files, previous files, is sample)."""
    with st.sidebar:
        if st.radio("Data source", ["Sample data", "Upload GSC exports"]) == "Sample data":
            return sample("current"), sample("previous"), True
        current = upload("Current period (ZIP or CSVs)")
        previous = upload("Previous period (needed for CTR drops)")
        st.caption(
            "Search Console → Performance → Export → Download CSV. "
            "Export each period separately, using the same number of days."
        )
        return current, previous, False


def load():
    """Return the chosen data, or stop the page with a message saying what is wrong."""
    current_files, previous_files, is_sample = choose_files()
    if not current_files:
        st.title("Upload your data")
        st.info("Upload the Search Console export for the current period to begin.")
        st.stop()
    try:
        current, current_log = read_exports(current_files)
        previous, previous_log = read_exports(previous_files)
    except ValueError as error:
        st.error(str(error))
        st.stop()
    missing = [name for kind, name in REQUIRED.items() if kind not in current]
    if missing:
        st.error(f"The current period is missing {', '.join(missing)}. Upload the full export ZIP.")
        st.stop()
    warn_about_periods(current, previous)
    return DashboardData(current, previous, current_log, previous_log, is_sample)


def warn_about_periods(current, previous):
    if "dates" not in previous:
        return
    now, before = current["dates"]["date"], previous["dates"]["date"]
    if before.max() >= now.min():
        st.warning(
            "The previous period does not end before the current one starts. "
            "Check that the two uploads are not swapped or overlapping."
        )
    if now.max() - now.min() != before.max() - before.min():
        st.warning(
            "The two periods have different lengths, so changes in clicks and "
            "impressions are not like for like."
        )
