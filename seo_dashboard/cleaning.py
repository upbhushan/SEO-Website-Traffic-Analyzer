"""Clean one Search Console report and merge duplicate rows."""

from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import pandas as pd

from seo_dashboard.config import METRICS, TRACKING_PARAMS


def to_number(series):
    """'1,234' -> 1234.0, '3.5%' -> 3.5, anything unreadable -> NaN."""
    text = series.astype("string").str.replace(r"[,%\s]", "", regex=True)
    return pd.to_numeric(text, errors="coerce").astype("float64")


def clean_url(url):
    """Remove fragments, tracking parameters and trailing slashes."""
    parts = urlsplit(url.strip())
    params = [
        (k, v)
        for k, v in parse_qsl(parts.query, keep_blank_values=True)
        if k.lower() not in TRACKING_PARAMS and not k.lower().startswith("utm_")
    ]
    path = parts.path.rstrip("/") or "/"
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), path, urlencode(params), ""))


def clean_report(raw, kind, name="report"):
    """Clean one report. Returns (DataFrame, stats about what was changed)."""
    key = {"dates": "date", "pages": "page", "queries": "query"}[kind]
    df = raw.copy()
    df.columns = [key] + [str(c).strip().lower() for c in df.columns[1:]]

    missing = [c for c in ("clicks", "impressions", "position") if c not in df.columns]
    if missing:
        raise ValueError(
            f"{name} has no column named {', '.join(missing)}. Export one date range at a "
            "time from Search Console, with all four metrics on (not the Compare view)."
        )
    df = df[[key, "clicks", "impressions", "position"]]
    rows_in = len(df)

    df = df.drop_duplicates()
    duplicates = rows_in - len(df)

    for col in ("clicks", "impressions", "position"):
        df[col] = to_number(df[col])

    if kind == "dates":
        df[key] = pd.to_datetime(df[key].str.strip(), format="ISO8601", errors="coerce")
    else:
        df[key] = df[key].str.strip().replace("", pd.NA)

    before = len(df)
    df = df.dropna(subset=[key, "clicks", "impressions"])
    df = df[(df["clicks"] >= 0) & (df["impressions"] >= df["clicks"])]
    invalid = before - len(df)

    if kind == "pages":
        df[key] = df[key].map(clean_url)
    elif kind == "queries":
        df[key] = df[key].str.lower().str.replace(r"\s+", " ", regex=True)

    before = len(df)
    df = combine(df, key)
    stats = {
        "File": name,
        "Rows read": rows_in,
        "Duplicates removed": duplicates,
        "Invalid rows removed": invalid,
        "Variants merged": before - len(df),
        "Rows kept": len(df),
    }
    if df.empty:
        raise ValueError(f"{name} has no usable rows.")
    return df, stats


def combine(df, key):
    """Sum rows sharing a key. CTR is recalculated from the totals and position
    is weighted by impressions, because averaging either directly is wrong."""
    df = df.assign(
        _weighted=df["position"] * df["impressions"],
        _weight=df["impressions"].where(df["position"].notna()),
    )
    out = df.groupby(key, as_index=False)[["clicks", "impressions", "_weighted", "_weight"]].sum()
    out["ctr"] = ratio(out["clicks"], out["impressions"]) * 100
    out["position"] = ratio(out["_weighted"], out["_weight"])
    out[["clicks", "impressions"]] = out[["clicks", "impressions"]].astype("int64")
    return out[[key] + METRICS]


def ratio(top, bottom):
    return top / bottom.where(bottom > 0)
