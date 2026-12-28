"""The dashboard's pages. Each takes the loaded DashboardData."""

import pandas as pd
import streamlit as st

from seo_dashboard import analysis
from seo_dashboard.config import MIN_CTR_FALL
from seo_dashboard.quality import run_checks
from seo_dashboard.ui.components import (
    METRICS,
    RED,
    bar_chart,
    card,
    header,
    need_previous,
    table,
    tile,
    trend_chart,
    with_labels,
)


def overview(data):
    header(data, "Overview")
    with card("performance"):
        shown = [
            m for m, col in zip(METRICS, st.columns(4), strict=True) if in_column(data, col, m)
        ]
        if not shown:
            st.info("Tick a metric above to see its trend.")
        for metric in shown:
            st.subheader(f"{metric_name(metric)} per day")
            trend_chart(data, metric)
        with st.expander("Daily table"):
            table(data.current["dates"])

    st.subheader("Key insights")
    found = analysis.insights(data.current, data.previous)
    for start in range(0, len(found), 2):
        for i, col in enumerate(st.columns(2)):
            if start + i < len(found):
                with col, st.container(key=f"insight_{start + i}", height="stretch"):
                    st.markdown(found[start + i])

    left, right = st.columns(2)
    with left, card("overview_pages"):
        st.subheader("Top pages by clicks")
        top = data.current["pages"].sort_values("clicks", ascending=False).head(5)
        bar_chart(with_labels(top, "page"), "label", "clicks", "overview_pages")
    with right, card("overview_drops"):
        st.subheader("Biggest CTR drops (est. clicks lost)")
        if "pages" not in data.previous:
            need_previous()
        else:
            drops = analysis.ctr_drops(data.current["pages"], data.previous["pages"], "page").head(
                5
            )
            if drops.empty:
                st.success("No CTR drops found.")
            else:
                bar_chart(with_labels(drops, "page"), "label", "clicks_lost", "overview_drops", RED)


def metric_name(metric):
    return "CTR" if metric == "ctr" else metric.capitalize()


def in_column(data, col, metric):
    with col:
        return tile(data, metric)


def top_results(data):
    header(data, "Top pages and keywords")
    with card("results"):
        left, middle, right = st.columns([2, 2, 3], vertical_alignment="bottom")
        kind = left.segmented_control("Show", ["Pages", "Keywords"], default="Pages", required=True)
        metric = middle.segmented_control(
            "Rank by", ["Clicks", "Impressions"], default="Clicks", required=True
        ).lower()
        search = right.text_input("Search", placeholder="Filter by text", icon=":material/search:")
        report, key = ("pages", "page") if kind == "Pages" else ("queries", "query")
        rows = data.current[report]
        rows = rows[rows[key].str.contains(search.strip(), case=False, regex=False)]
        rows = rows.sort_values(metric, ascending=False)
        if rows.empty:
            st.info("Nothing matches this search.")
            return
        st.subheader(f"Top 10 {kind.lower()} by {metric}")
        bar_chart(with_labels(rows.head(10), key), "label", metric, "results", METRICS[metric][1])
        st.caption(f"{len(rows):,} {kind.lower()} in the table")
        table(rows)


def ctr_drops(data):
    header(data, "CTR drops")
    with card("drops"):
        left, right = st.columns([2, 1], vertical_alignment="bottom")
        kind = left.segmented_control("Show", ["Pages", "Keywords"], default="Pages", required=True)
        minimum = right.number_input(
            "Minimum impressions in both periods",
            1,
            value=100,
            step=50,
            help="Hides rows with too little data for a reliable CTR.",
        )
        report, key = ("pages", "page") if kind == "Pages" else ("queries", "query")
        if report not in data.previous:
            need_previous()
            return
        drops = analysis.ctr_drops(data.current[report], data.previous[report], key, minimum)
        if drops.empty:
            st.success("No CTR drops at this impressions level.")
            return
        st.subheader("Estimated clicks lost to lower CTR (top 10)")
        bar_chart(with_labels(drops.head(10), key), "label", "clicks_lost", "drops", RED)
        st.caption(
            f"Clicks lost = fall in CTR × current impressions. Falls under {MIN_CTR_FALL} "
            "points are hidden. “Ranking fell” means the average position got worse by 1 or more."
        )
        table(
            drops[
                [
                    key,
                    "clicks_lost",
                    "likely_cause",
                    "ctr",
                    "ctr_prev",
                    "ctr_change",
                    "impressions",
                    "position",
                    "position_prev",
                ]
            ]
        )


def keyword_groups(data):
    header(data, "Keyword groups")
    groups = analysis.group_keywords(data.current["queries"])
    left, right = st.columns(2)
    with left, card("group_clicks"):
        st.subheader("Clicks by group")
        bar_chart(groups, "group", "clicks", "group_clicks")
    with right, card("group_ctr"):
        st.subheader("CTR by group")
        bar_chart(groups, "group", "ctr", "group_ctr", METRICS["ctr"][1], decimals=2, suffix="%")
    with card("groups"):
        table(groups)
        choice = st.selectbox("See the keywords in a group", groups["group"])
        rows = data.current["queries"][
            data.current["queries"]["query"].map(analysis.keyword_group) == choice
        ]
        table(rows.sort_values("clicks", ascending=False))
        st.caption(
            "Search Console hides rare queries and exports at most 1,000 rows, "
            "so keyword totals are lower than the site totals."
        )


def data_quality(data):
    header(data, "Data cleaning report")
    with card("cleaning"):
        st.markdown("What was fixed in each uploaded file before the analysis.")
        logs = (("Current", data.current_log), ("Previous", data.previous_log))
        st.dataframe(
            pd.DataFrame([{"Period": p, **row} for p, log in logs for row in log]),
            hide_index=True,
            width="stretch",
        )
    with card("quality"):
        st.subheader("SQL data-quality checks")
        st.markdown("Checks run on the cleaned data. Every check should find 0 problem rows.")
        st.dataframe(
            run_checks({"current": data.current, "previous": data.previous}),
            hide_index=True,
            width="stretch",
        )
