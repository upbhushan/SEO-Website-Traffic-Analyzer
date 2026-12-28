"""SEO / Website Traffic Analytics Dashboard. Run: streamlit run app.py"""

from pathlib import Path
from urllib.parse import urlsplit

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import seo_data as seo

ROOT = Path(__file__).parent
SAMPLE = ROOT / "sample_data"
RED, INK, MUTED, GRID = "#c5221f", "#1f1f1f", "#5f6368", "#e8eaed"

# Metric -> (label, colour, tile format, chart hover format). Colours match style.css.
METRICS = {
    "clicks": ("Total clicks", "#1967d2", "{:,.0f}", ",.0f"),
    "impressions": ("Total impressions", "#5e35b1", "{:,.0f}", ",.0f"),
    "ctr": ("Average CTR", "#00796b", "{:.2f}%", ".2f"),
    "position": ("Average position", "#b3500a", "{:.1f}", ".1f"),
}

COLUMNS = {
    "page": st.column_config.LinkColumn("Page", width="large"),
    "query": st.column_config.TextColumn("Keyword", width="large"),
    "group": "Group",
    "keywords": "Keywords",
    "date": st.column_config.DateColumn("Date"),
    "clicks": st.column_config.NumberColumn("Clicks", format="localized"),
    "impressions": st.column_config.NumberColumn("Impressions", format="localized"),
    "ctr": st.column_config.NumberColumn("CTR", format="%.2f%%"),
    "ctr_prev": st.column_config.NumberColumn("Previous CTR", format="%.2f%%"),
    "ctr_change": st.column_config.NumberColumn("CTR change (points)", format="%.2f"),
    "position": st.column_config.NumberColumn("Position", format="%.1f"),
    "position_prev": st.column_config.NumberColumn("Previous position", format="%.1f"),
    "clicks_lost": st.column_config.NumberColumn("Est. clicks lost", format="%.0f"),
    "likely_cause": st.column_config.TextColumn("Likely cause", width="medium"),
}


# ---------- Building blocks ----------

def card(name):
    return st.container(key=f"card_{name}")


def table(df, **options):
    st.dataframe(df, column_config=COLUMNS, hide_index=True, width="stretch", **options)


def show(fig, key, height, top=10):
    fig.update_layout(
        height=height, margin=dict(l=0, r=10, t=top, b=0), plot_bgcolor="white",
        paper_bgcolor="white", font=dict(family="Roboto, Segoe UI, sans-serif", color=INK),
        legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0),
        hoverlabel=dict(bgcolor="white"), bargap=0.45)
    fig.update_xaxes(gridcolor=GRID, zeroline=False, tickfont_color=MUTED, automargin=True)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, tickfont_color=MUTED, automargin=True)
    st.plotly_chart(fig, key=key, theme=None, width="stretch", config={"displayModeBar": False})


def bar_chart(df, label, value, key, color=METRICS["clicks"][1], decimals=0, suffix=""):
    """Horizontal bars, first row on top, with the value at the end of each bar."""
    df = df.iloc[::-1]
    fig = go.Figure(go.Bar(
        x=df[value], y=df[label], orientation="h", marker=dict(color=color, cornerradius=4),
        text=[f"{v:,.{decimals}f}{suffix}" for v in df[value]], textposition="outside",
        textfont_color=INK, cliponaxis=False, hovertemplate="%{y}: %{text}<extra></extra>"))
    fig.update_xaxes(visible=False, range=[0, max(df[value].max(), 1) * 1.18])
    fig.update_yaxes(showgrid=False, ticksuffix="  ")
    show(fig, key, 20 + 34 * len(df))


def trend_chart(metric):
    """Daily line for one metric; the previous period is dashed and lined up day by day."""
    _, color, _, hover = METRICS[metric]
    unit = "%" if metric == "ctr" else ""
    now, before = current["dates"], previous.get("dates")
    fig = go.Figure()
    if before is not None:
        shift = now["date"].min() - before["date"].min()
        prev = daily(before)
        fig.add_scatter(x=prev["date"] + shift, y=prev[metric], name="Previous period",
                        line=dict(color="#9aa0a6", width=2, dash="dot"),
                        customdata=prev["date"].dt.strftime("%d %b"),
                        hovertemplate=f"%{{y:{hover}}}{unit} (%{{customdata}})")
    cur = daily(now)
    fig.add_scatter(x=cur["date"], y=cur[metric], name="Current period",
                    line=dict(color=color, width=2), hovertemplate=f"%{{y:{hover}}}{unit}")
    fig.update_layout(hovermode="x unified", showlegend=before is not None)
    # Position 1 is best, so that axis runs downwards.
    fig.update_yaxes(ticksuffix=unit + "  ", nticks=5,
                     **({"autorange": "reversed"} if metric == "position" else {"rangemode": "tozero"}))
    fig.update_xaxes(showgrid=False, tickformat="%d %b", hoverformat="%d %b %Y",
                     ticklabelstandoff=8)
    show(fig, f"trend_{metric}", 250, top=30)


def daily(df):
    """One row per day, so a missing day shows as a gap instead of a straight line."""
    return df.set_index("date").asfreq("D").reset_index()


def short_url(url):
    path = urlsplit(url).path
    return path if len(path) <= 40 else path[:18] + "…" + path[-21:]


def with_labels(df, key):
    """Add a readable label for charts, kept unique so bars never merge."""
    if key == "query":
        return df.assign(label=df["query"])
    label = df["page"].map(short_url)
    return df.assign(label=label.where(~label.duplicated(keep=False), df["page"]))


def change_text(metric):
    """Change since the previous period, for a metric tile."""
    if "dates" not in previous:
        return "No previous period"
    now, before = seo.totals(current["dates"])[metric], seo.totals(previous["dates"])[metric]
    if metric in ("clicks", "impressions"):
        value, unit = seo.pct_change(now, before), "%"
    else:
        value, unit = now - before, " points" if metric == "ctr" else ""
    if value is None or pd.isna(value):
        return "No comparison"
    if metric == "position":
        word = "worse" if value > 0 else "better"
        return f"{abs(value):.1f} {word} than previous" if abs(value) >= 0.05 else "Same as previous"
    arrow = "▲" if value > 0 else "▼" if value < 0 else ""
    digits = 1 if unit == "%" else 2
    return f"{arrow} {abs(value):.{digits}f}{unit} vs previous"


def tile(metric):
    """Metric card whose checkbox turns the matching chart on or off."""
    label, _, form, _ = METRICS[metric]
    state = f"show_{metric}"
    st.session_state[state] = st.session_state.get(state, metric in ("clicks", "impressions"))
    on = st.session_state[state]
    value = seo.totals(current["dates"])[metric]
    with st.container(key=f"tile_{metric}_{'on' if on else 'off'}"):
        st.checkbox(label, key=state)
        st.html(f'<div class="tile-value">{"–" if pd.isna(value) else form.format(value)}</div>'
                f'<div class="tile-delta">{change_text(metric)}</div>')
    return on


def header(title):
    st.title(title)

    def period(df):
        return f"{df['date'].min():%d %b %Y} – {df['date'].max():%d %b %Y}"

    chips = f'<span class="chip">{period(current["dates"])}</span>'
    if "dates" in previous:
        chips += f'<span class="chip">Compared with {period(previous["dates"])}</span>'
    if source == "Sample data":
        chips += '<span class="chip sample">Made-up sample data</span>'
    st.html(chips)


def need_previous():
    st.info("Add the previous period's export in the sidebar to see CTR drops.")


# ---------- Pages ----------

def overview():
    header("Overview")
    with card("performance"):
        shown = [m for m, col in zip(METRICS, st.columns(4)) if in_column(col, m)]
        if not shown:
            st.info("Tick a metric above to see its trend.")
        for metric in shown:
            st.subheader(f"{metric_name(metric)} per day")
            trend_chart(metric)
        with st.expander("Daily table"):
            table(current["dates"])

    st.subheader("Key insights")
    found = seo.insights(current, previous)
    for start in range(0, len(found), 2):
        for i, col in enumerate(st.columns(2)):
            if start + i < len(found):
                with col, st.container(key=f"insight_{start + i}", height="stretch"):
                    st.markdown(found[start + i])

    left, right = st.columns(2)
    with left, card("overview_pages"):
        st.subheader("Top pages by clicks")
        top = current["pages"].sort_values("clicks", ascending=False).head(5)
        bar_chart(with_labels(top, "page"), "label", "clicks", "overview_pages")
    with right, card("overview_drops"):
        st.subheader("Biggest CTR drops (est. clicks lost)")
        if "pages" not in previous:
            need_previous()
        else:
            drops = seo.ctr_drops(current["pages"], previous["pages"], "page").head(5)
            if drops.empty:
                st.success("No CTR drops found.")
            else:
                bar_chart(with_labels(drops, "page"), "label", "clicks_lost", "overview_drops", RED)


def metric_name(metric):
    return "CTR" if metric == "ctr" else metric.capitalize()


def in_column(col, metric):
    with col:
        return tile(metric)


def top_results():
    header("Top pages and keywords")
    with card("results"):
        left, middle, right = st.columns([2, 2, 3], vertical_alignment="bottom")
        kind = left.segmented_control("Show", ["Pages", "Keywords"], default="Pages", required=True)
        metric = middle.segmented_control("Rank by", ["Clicks", "Impressions"], default="Clicks",
                                          required=True).lower()
        search = right.text_input("Search", placeholder="Filter by text", icon=":material/search:")
        report, key = ("pages", "page") if kind == "Pages" else ("queries", "query")
        rows = current[report]
        rows = rows[rows[key].str.contains(search.strip(), case=False, regex=False)]
        rows = rows.sort_values(metric, ascending=False)
        if rows.empty:
            st.info("Nothing matches this search.")
            return
        st.subheader(f"Top 10 {kind.lower()} by {metric}")
        bar_chart(with_labels(rows.head(10), key), "label", metric, "results", METRICS[metric][1])
        st.caption(f"{len(rows):,} {kind.lower()} in the table")
        table(rows)


def ctr_drops():
    header("CTR drops")
    with card("drops"):
        left, right = st.columns([2, 1], vertical_alignment="bottom")
        kind = left.segmented_control("Show", ["Pages", "Keywords"], default="Pages", required=True)
        minimum = right.number_input("Minimum impressions in both periods", 1, value=100, step=50,
                                     help="Hides rows with too little data for a reliable CTR.")
        report, key = ("pages", "page") if kind == "Pages" else ("queries", "query")
        if report not in previous:
            need_previous()
            return
        drops = seo.ctr_drops(current[report], previous[report], key, minimum)
        if drops.empty:
            st.success("No CTR drops at this impressions level.")
            return
        st.subheader("Estimated clicks lost to lower CTR (top 10)")
        bar_chart(with_labels(drops.head(10), key), "label", "clicks_lost", "drops", RED)
        st.caption(f"Clicks lost = fall in CTR × current impressions. Falls under {seo.MIN_CTR_FALL} "
                   "points are hidden. “Ranking fell” means the average position got worse by 1 or more.")
        table(drops[[key, "clicks_lost", "likely_cause", "ctr", "ctr_prev", "ctr_change",
                     "impressions", "position", "position_prev"]])


def keyword_groups():
    header("Keyword groups")
    groups = seo.group_keywords(current["queries"])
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
        rows = current["queries"][current["queries"]["query"].map(seo.keyword_group) == choice]
        table(rows.sort_values("clicks", ascending=False))
        st.caption("Search Console hides rare queries and exports at most 1,000 rows, "
                   "so keyword totals are lower than the site totals.")


def data_quality():
    header("Data cleaning report")
    with card("cleaning"):
        st.markdown("What was fixed in each uploaded file before the analysis.")
        logs = (("Current", current_log), ("Previous", previous_log))
        st.dataframe(pd.DataFrame([{"Period": p, **row} for p, log in logs for row in log]),
                     hide_index=True, width="stretch")


# ---------- Shell and data ----------

st.set_page_config(page_title="SEO Traffic Analytics", page_icon=":material/monitoring:", layout="wide")
st.html(ROOT / "style.css")
st.logo(ROOT / "logo.svg", size="large")

page = st.navigation([
    st.Page(overview, title="Overview", icon=":material/home:", default=True),
    st.Page(top_results, title="Top pages and keywords", icon=":material/bar_chart:"),
    st.Page(ctr_drops, title="CTR drops", icon=":material/trending_down:"),
    st.Page(keyword_groups, title="Keyword groups", icon=":material/sell:"),
    st.Page(data_quality, title="Data cleaning report", icon=":material/fact_check:"),
])


def sample(period):
    return [(p.name, p.read_bytes()) for p in sorted((SAMPLE / period).glob("*.csv"))]


def upload(label):
    files = st.file_uploader(label, ["zip", "csv"], accept_multiple_files=True)
    return [(f.name, f.getvalue()) for f in files]


with st.sidebar:
    source = st.radio("Data source", ["Sample data", "Upload GSC exports"])
    if source == "Sample data":
        current_files, previous_files = sample("current"), sample("previous")
    else:
        current_files = upload("Current period (ZIP or CSVs)")
        previous_files = upload("Previous period (needed for CTR drops)")
        st.caption("Search Console → Performance → Export → Download CSV. "
                   "Export each period separately, using the same number of days.")

if not current_files:
    st.title("Upload your data")
    st.info("Upload the Search Console export for the current period to begin.")
    st.stop()

try:
    current, current_log = seo.read_exports(current_files)
    previous, previous_log = seo.read_exports(previous_files)
except ValueError as error:
    st.error(str(error))
    st.stop()

required = {"dates": "Chart.csv", "pages": "Pages.csv", "queries": "Queries.csv"}
missing = [name for kind, name in required.items() if kind not in current]
if missing:
    st.error(f"The current period is missing {', '.join(missing)}. Upload the full export ZIP.")
    st.stop()

if "dates" in previous:
    now_days, old_days = current["dates"]["date"], previous["dates"]["date"]
    if old_days.max() >= now_days.min():
        st.warning("The previous period does not end before the current one starts. "
                   "Check that the two uploads are not swapped or overlapping.")
    if now_days.max() - now_days.min() != old_days.max() - old_days.min():
        st.warning("The two periods have different lengths, so changes in clicks and "
                   "impressions are not like for like.")

page.run()
