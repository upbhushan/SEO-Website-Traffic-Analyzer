"""Turn cleaned reports into totals, CTR drops, keyword groups and insights."""

import re

from seo_dashboard.cleaning import combine
from seo_dashboard.config import KEYWORD_GROUPS, METRICS, MIN_CTR_FALL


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
            text = (
                f"**Clicks are {'up' if clicks >= 0 else 'down'} {abs(clicks):.1f}%** while "
                f"impressions are {'up' if shown >= 0 else 'down'} {abs(shown):.1f}%."
            )
            if clicks < 0 <= shown:
                text += (
                    " People still see the site but click less, "
                    "so the problem is CTR, not visibility."
                )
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
                f"{top['likely_cause']}."
            )

    pages = current["pages"].sort_values("clicks", ascending=False)
    if len(pages) > 5 and pages["clicks"].sum():
        share = pages["clicks"].head(5).sum() / pages["clicks"].sum() * 100
        found.append(
            f"**Top 5 pages bring {share:.0f}% of page clicks** ({len(pages)} pages in the report)."
        )

    groups = group_keywords(current["queries"])
    named = groups[groups["group"] != "Other"]
    if len(named) and groups["clicks"].sum():
        top = named.iloc[0]
        share = top["clicks"] / groups["clicks"].sum() * 100
        found.append(
            f"**{top['group']} keywords are the biggest named group**, with {share:.0f}% "
            f"of keyword clicks at {top['ctr']:.1f}% CTR."
        )
    return found
