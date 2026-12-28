"""SEO / Website Traffic Analytics Dashboard. Run: streamlit run app.py"""

from pathlib import Path
from urllib.parse import urlsplit

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import seo_data as seo

SAMPLE = Path(__file__).parent / "sample_data"
BLUE, RED, GRAY = "#257de0", "#dc3c3d", "#9c9c9c"
INK, MUTED, GRID = "#191919", "#666666", "#e7e7e7"

COLUMNS = {
    "page": st.column_config.LinkColumn("Page", width="large"),
    "query": st.column_config.TextColumn("Keyword", width="medium"),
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


def table(df):
    st.dataframe(df, column_config=COLUMNS, hide_index=True, width="stretch")


def show(fig, key, height, top=30):
    fig.update_layout(
        height=height, margin=dict(l=0, r=10, t=top, b=0), plot_bgcolor="white",
        paper_bgcolor="white", font=dict(family="system-ui, Segoe UI, sans-serif", color=INK),
        legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0),
        hoverlabel=dict(bgcolor="white"), bargap=0.35)
    fig.update_xaxes(gridcolor=GRID, zeroline=False, tickfont_color=MUTED, automargin=True)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, tickfont_color=MUTED, automargin=True)
    st.plotly_chart(fig, key=key, theme=None, width="stretch", config={"displayModeBar": False})


def bar_chart(df, label, value, key, color=BLUE, decimals=0, suffix=""):
    """Horizontal bars, biggest on top, with the value at the end of each bar."""
    df = df.iloc[::-1]
    fig = go.Figure(go.Bar(
        x=df[value], y=df[label], orientation="h", marker=dict(color=color, cornerradius=4),
        text=[f"{v:,.{decimals}f}{suffix}" for v in df[value]], textposition="outside",
        textfont_color=INK, cliponaxis=False, hovertemplate="%{y}: %{text}<extra></extra>"))
    fig.update_xaxes(visible=False, range=[0, max(df[value].max(), 1) * 1.15])
    fig.update_yaxes(showgrid=False, ticksuffix="  ")
    show(fig, key, 20 + 34 * len(df), top=5)


def trend_chart(current, previous, metric):
    fig = go.Figure()
    if previous is not None:
        # Line the periods up day by day; hover still shows the real date.
        shift = current["date"].min() - previous["date"].min()
        prev = daily(previous)
        fig.add_scatter(x=prev["date"] + shift, y=prev[metric], name="Previous period",
                        line=dict(color=GRAY, width=2), customdata=prev["date"].dt.strftime("%d %b"),
                        hovertemplate="%{y:,} (%{customdata})")
    cur = daily(current)
    fig.add_scatter(x=cur["date"], y=cur[metric], name="Current period",
                    line=dict(color=BLUE, width=2), hovertemplate="%{y:,}")
    fig.update_layout(hovermode="x unified", showlegend=previous is not None)
    fig.update_yaxes(rangemode="tozero", tickformat=",")
    fig.update_xaxes(showgrid=False, tickformat="%d %b", hoverformat="%d %b %Y")
    show(fig, f"trend_{metric}", 280)


def daily(df):
    """One row per day, so a missing day shows as a gap instead of a straight line."""
    return df.set_index("date").asfreq("D").reset_index()


def short_url(url):
    path = urlsplit(url).path
    return path if len(path) <= 45 else path[:21] + "…" + path[-23:]


def shorten(df):
    """Add a readable, still unique, label for each page."""
    label = df["page"].map(short_url)
    return df.assign(label=label.where(~label.duplicated(keep=False), df["page"]))


def period(df):
    return f"{df['date'].min():%d %b %Y} to {df['date'].max():%d %b %Y}"


# ---------- Data ----------

st.set_page_config(page_title="SEO Traffic Dashboard", page_icon="📈", layout="wide")
st.title("SEO / Website Traffic Analytics")

with st.sidebar:
    st.header("Data")
    source = st.radio("Source", ["Sample data", "Upload GSC exports"])
    current_files, previous_files = [], []
    if source == "Sample data":
        current_files = [(p.name, p.read_bytes()) for p in sorted((SAMPLE / "current").glob("*.csv"))]
        previous_files = [(p.name, p.read_bytes()) for p in sorted((SAMPLE / "previous").glob("*.csv"))]
    else:
        up = st.file_uploader("Current period (ZIP or CSVs)", ["zip", "csv"], accept_multiple_files=True)
        current_files = [(f.name, f.getvalue()) for f in up]
        up = st.file_uploader("Previous period (needed for CTR drops)", ["zip", "csv"],
                              accept_multiple_files=True)
        previous_files = [(f.name, f.getvalue()) for f in up]
        st.caption("Search Console → Performance → Export → Download CSV. "
                   "Export each period separately, using the same number of days.")

if not current_files:
    st.info("Upload the Search Console export for the current period to begin.")
    st.stop()

try:
    current, current_log = seo.read_exports(current_files)
    previous, previous_log = seo.read_exports(previous_files)
except ValueError as error:
    st.error(str(error))
    st.stop()

missing = {"dates": "Chart.csv", "pages": "Pages.csv", "queries": "Queries.csv"}
missing = [name for kind, name in missing.items() if kind not in current]
if missing:
    st.error(f"The current period is missing {', '.join(missing)}. Upload the full export ZIP.")
    st.stop()

if source == "Sample data":
    st.caption("Showing made-up sample data. Choose **Upload GSC exports** in the sidebar to use your own.")
prev_dates = previous.get("dates")
st.markdown(f"**{period(current['dates'])}**"
            + (f" compared with {period(prev_dates)}" if prev_dates is not None else ""))

if prev_dates is not None:
    if prev_dates["date"].max() >= current["dates"]["date"].min():
        st.warning("The previous period does not end before the current one starts. "
                   "Check that the two uploads are not swapped or overlapping.")
    lengths = [(d["date"].max() - d["date"].min()).days for d in (current["dates"], prev_dates)]
    if lengths[0] != lengths[1]:
        st.warning("The two periods have different lengths, so changes in clicks and "
                   "impressions are not like for like.")

# ---------- Summary ----------

now = seo.totals(current["dates"])
before = seo.totals(prev_dates) if prev_dates is not None else None


def change(metric):
    value = seo.pct_change(now[metric], before[metric]) if before else None
    return None if value is None else f"{value:+.1f}%"


def difference(metric, unit):
    if not before or pd.isna(now[metric]) or pd.isna(before[metric]):
        return None
    return f"{now[metric] - before[metric]:+.2f}{unit}"


cols = st.columns(4)
cols[0].metric("Clicks", f"{now['clicks']:,}", change("clicks"))
cols[1].metric("Impressions", f"{now['impressions']:,}", change("impressions"))
cols[2].metric("CTR", f"{now['ctr']:.2f}%", difference("ctr", " points"))
cols[3].metric("Average position", f"{now['position']:.1f}", difference("position", ""),
               delta_color="inverse", help="Lower is better: 1 is the top result.")

st.subheader("Key insights")
insight_box = st.container()

# ---------- Trends ----------

st.subheader("Clicks and impressions trends")
left, right = st.columns(2)
with left:
    st.markdown("**Clicks per day**")
    trend_chart(current["dates"], prev_dates, "clicks")
with right:
    st.markdown("**Impressions per day**")
    trend_chart(current["dates"], prev_dates, "impressions")
with st.expander("Daily table"):
    table(current["dates"])

# ---------- Top pages ----------

st.subheader("Top pages")
left, right = st.columns(2)
metric = left.segmented_control("Rank by", ["Clicks", "Impressions"], default="Clicks",
                                required=True).lower()
count = right.slider("Number of pages", 5, 25, 10)
top_pages = current["pages"].sort_values(metric, ascending=False).head(count)
bar_chart(shorten(top_pages), "label", metric, "top_pages")
with st.expander("Top pages table"):
    table(top_pages)

# ---------- CTR drops ----------

st.subheader("CTR drops")
left, right = st.columns(2)
kind = left.segmented_control("Show", ["Pages", "Keywords"], default="Pages", required=True)
min_impressions = right.number_input("Minimum impressions in both periods", 1, value=100, step=50,
                                     help="Hides rows with too little data for a reliable CTR.")
report, key = ("pages", "page") if kind == "Pages" else ("queries", "query")
if report not in previous:
    st.info("Add the previous period's export in the sidebar to see CTR drops.")
else:
    drops = seo.ctr_drops(current[report], previous[report], key, min_impressions)
    if drops.empty:
        st.success("No CTR drops at this impressions level.")
    else:
        st.markdown("**Estimated clicks lost to lower CTR (top 10)**")
        top = drops.head(10)
        top = shorten(top) if key == "page" else top.assign(label=top["query"])
        bar_chart(top, "label", "clicks_lost", "ctr_drops", color=RED)
        st.caption("Clicks lost = fall in CTR × current impressions. "
                   "Falls under 0.1 points are hidden. "
                   "“Ranking fell” means the average position got worse by 1 or more.")
        table(drops[[key, "clicks_lost", "likely_cause", "ctr", "ctr_prev", "ctr_change",
                     "impressions", "position", "position_prev"]])

# ---------- Keyword grouping ----------

st.subheader("Keyword groups")
groups = seo.group_keywords(current["queries"])
left, right = st.columns(2)
with left:
    st.markdown("**Clicks by group**")
    bar_chart(groups, "group", "clicks", "group_clicks")
with right:
    st.markdown("**CTR by group**")
    bar_chart(groups, "group", "ctr", "group_ctr", decimals=2, suffix="%")
table(groups)
choice = st.selectbox("See the keywords in a group", groups["group"])
in_group = current["queries"][current["queries"]["query"].map(seo.keyword_group) == choice]
table(in_group.sort_values("clicks", ascending=False))
st.caption("Search Console hides rare queries and exports at most 1,000 rows, "
           "so keyword totals are lower than the site totals above.")

# ---------- Cleaning log ----------

with st.expander("Data cleaning report"):
    st.dataframe(pd.DataFrame([{"Period": p, **row} for p, log in
                               (("Current", current_log), ("Previous", previous_log)) for row in log]),
                 hide_index=True, width="stretch")

with insight_box:
    for text in seo.insights(current, previous, min_impressions):
        st.markdown(f"- {text}")
