"""Load, clean and analyse Google Search Console (GSC) CSV exports."""

import io
import re
import zipfile
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import pandas as pd

METRICS = ["clicks", "impressions", "ctr", "position"]

# First column header in the GSC export -> report type.
REPORT_TYPES = {
    "date": "dates",
    "top pages": "pages",
    "page": "pages",
    "top queries": "queries",
    "query": "queries",
}

# Keyword group rules, checked top to bottom: the first match wins.
# Edit these words to suit your own site.
KEYWORD_GROUPS = {
    "Price": ["price", "prices", "rate", "rates", "cost", "cheap", "cheapest"],
    "Supplier": ["supplier", "suppliers", "manufacturer", "manufacturers",
                 "dealer", "dealers", "wholesale", "wholesaler", "exporter"],
    "Local": ["near me", "delhi", "mumbai", "pune", "chennai", "bangalore",
              "kolkata", "hyderabad", "ahmedabad"],
    "Informational": ["how", "what", "why", "which", "types", "uses", "vs",
                      "meaning", "guide"],
}

# CTR falls smaller than this (percentage points) are treated as noise.
MIN_CTR_FALL = 0.1

TRACKING_PARAMS = {"gclid", "fbclid", "msclkid"}


# ---------- Loading ----------

def read_exports(files):
    """Turn (filename, bytes) pairs into {report type: cleaned DataFrame}.

    Accepts CSV files or the ZIP that GSC downloads. Other reports in the ZIP
    (countries, devices, filters...) are ignored.
    Returns (reports, cleaning log).
    """
    csvs = []
    for name, content in files:
        if name.lower().endswith(".zip"):
            try:
                with zipfile.ZipFile(io.BytesIO(content)) as archive:
                    csvs += [(n, archive.read(n)) for n in archive.namelist()
                             if n.lower().endswith(".csv")]
            except zipfile.BadZipFile:
                raise ValueError(f"{name} is not a valid ZIP file.") from None
        else:
            csvs.append((name, content))

    reports, log = {}, []
    for name, content in csvs:
        try:
            raw = pd.read_csv(io.BytesIO(content), dtype=str, encoding="utf-8-sig")
        except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError):
            raise ValueError(f"{name} could not be read as a CSV file.") from None
        kind = REPORT_TYPES.get(str(raw.columns[0]).strip().lower())
        if kind is None:
            continue
        if kind in reports:
            raise ValueError(f"More than one {kind} report was uploaded for the same period.")
        reports[kind], stats = clean_report(raw, kind, name)
        log.append(stats)
    return reports, log


# ---------- Cleaning ----------

def to_number(series):
    """'1,234' -> 1234.0, '3.5%' -> 3.5, anything unreadable -> NaN."""
    text = series.astype("string").str.replace(r"[,%\s]", "", regex=True)
    return pd.to_numeric(text, errors="coerce").astype("float64")


def clean_url(url):
    """Remove fragments, tracking parameters and trailing slashes."""
    parts = urlsplit(url.strip())
    params = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
              if k.lower() not in TRACKING_PARAMS and not k.lower().startswith("utm_")]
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
        "File": name, "Rows read": rows_in, "Duplicates removed": duplicates,
        "Invalid rows removed": invalid, "Variants merged": before - len(df),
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


# ---------- Analysis ----------

def totals(df):
    """Overall clicks, impressions, CTR (%) and average position."""
    row = combine(df.assign(all="all"), "all").iloc[0]
    return {m: row[m] for m in METRICS}


def ctr_drops(current, previous, key, min_impressions=100):
    """Rows whose CTR fell, sorted by estimated clicks lost.

    Clicks lost = CTR fall x current impressions, i.e. the extra clicks
    today's impressions would have brought at the previous CTR.
    """
    df = current.merge(previous, on=key, suffixes=("", "_prev"))
    df = df[(df["impressions"] >= min_impressions) & (df["impressions_prev"] >= min_impressions)]
    df = df[df["ctr"] < df["ctr_prev"]].copy()
    df["ctr_change"] = df["ctr"] - df["ctr_prev"]
    df["clicks_lost"] = -df["ctr_change"] / 100 * df["impressions"]
    df = df[df["ctr_change"] <= -MIN_CTR_FALL]
    df["likely_cause"] = "Ranking steady: check snippet"
    df.loc[df["position"] - df["position_prev"] >= 1, "likely_cause"] = "Ranking fell"
    return df.sort_values("clicks_lost", ascending=False).reset_index(drop=True)


def keyword_group(query):
    for group, words in KEYWORD_GROUPS.items():
        if re.search(r"\b(" + "|".join(map(re.escape, words)) + r")\b", query):
            return group
    return "Other"


def group_keywords(queries):
    df = queries.assign(group=queries["query"].map(keyword_group))
    out = combine(df, "group")
    out.insert(1, "keywords", out["group"].map(df["group"].value_counts()))
    return out.sort_values("clicks", ascending=False).reset_index(drop=True)


def pct_change(now, before):
    return (now - before) / before * 100 if before else None


def insights(current, previous, min_impressions=100):
    """Short plain-language findings, as markdown strings."""
    found = []
    now = totals(current["dates"])

    if "dates" in previous:
        before = totals(previous["dates"])
        clicks = pct_change(now["clicks"], before["clicks"])
        shown = pct_change(now["impressions"], before["impressions"])
        if clicks is not None and shown is not None:
            text = (f"**Clicks are {'up' if clicks >= 0 else 'down'} {abs(clicks):.1f}%** while "
                    f"impressions are {'up' if shown >= 0 else 'down'} {abs(shown):.1f}%.")
            if clicks < 0 <= shown:
                text += " People still see the site but click less, so the problem is CTR, not visibility."
            elif clicks < 0 and shown < 0:
                text += " The site is being shown less often, so check rankings and search demand."
            found.append(text)

    if "pages" in previous:
        drops = ctr_drops(current["pages"], previous["pages"], "page", min_impressions)
        if len(drops):
            top = drops.iloc[0]
            found.append(
                f"**Fix first:** `{top['page']}`. Its CTR fell from {top['ctr_prev']:.1f}% to "
                f"{top['ctr']:.1f}%, costing about {top['clicks_lost']:,.0f} clicks. "
                f"{top['likely_cause']}.")

    pages = current["pages"].sort_values("clicks", ascending=False)
    if len(pages) > 5 and pages["clicks"].sum():
        share = pages["clicks"].head(5).sum() / pages["clicks"].sum() * 100
        found.append(f"**Top 5 pages bring {share:.0f}% of page clicks** "
                     f"({len(pages)} pages in the report).")

    groups = group_keywords(current["queries"])
    named = groups[groups["group"] != "Other"]
    if len(named) and groups["clicks"].sum():
        top = named.iloc[0]
        share = top["clicks"] / groups["clicks"].sum() * 100
        found.append(f"**{top['group']} keywords are the biggest named group**, with {share:.0f}% "
                     f"of keyword clicks at {top['ctr']:.1f}% CTR.")
    return found
