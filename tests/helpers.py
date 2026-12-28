"""Shared builders for test data."""

import pandas as pd

from seo_dashboard.cleaning import clean_report


def raw(first, rows):
    return pd.DataFrame(
        rows, columns=[first, "Clicks", "Impressions", "CTR", "Position"], dtype=str
    )


def frame(key, rows):
    return clean_report(raw(key, rows), {"page": "pages", "query": "queries"}[key])[0]
