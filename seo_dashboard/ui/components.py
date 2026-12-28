"""Reusable dashboard pieces: cards, tables, charts and metric tiles."""

from urllib.parse import urlsplit

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from seo_dashboard import analysis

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
        height=height,
        margin=dict(l=0, r=10, t=top, b=0),
        plot_bgcolor="white",
        paper_bgcolor="white",
        font=dict(family="Roboto, Segoe UI, sans-serif", color=INK),
        legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0),
        hoverlabel=dict(bgcolor="white"),
        bargap=0.45,
    )
    fig.update_xaxes(gridcolor=GRID, zeroline=False, tickfont_color=MUTED, automargin=True)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, tickfont_color=MUTED, automargin=True)
    st.plotly_chart(fig, key=key, theme=None, width="stretch", config={"displayModeBar": False})


def bar_chart(df, label, value, key, color=METRICS["clicks"][1], decimals=0, suffix=""):
    """Horizontal bars, first row on top, with the value at the end of each bar."""
    df = df.iloc[::-1]
    fig = go.Figure(
        go.Bar(
            x=df[value],
            y=df[label],
            orientation="h",
            marker=dict(color=color, cornerradius=4),
            text=[f"{v:,.{decimals}f}{suffix}" for v in df[value]],
            textposition="outside",
            textfont_color=INK,
            cliponaxis=False,
            hovertemplate="%{y}: %{text}<extra></extra>",
        )
    )
    fig.update_xaxes(visible=False, range=[0, max(df[value].max(), 1) * 1.18])
    fig.update_yaxes(showgrid=False, ticksuffix="  ")
    show(fig, key, 20 + 34 * len(df))


def trend_chart(data, metric):
    """Daily line for one metric; the previous period is dashed and lined up day by day."""
    _, color, _, hover = METRICS[metric]
    unit = "%" if metric == "ctr" else ""
    now, before = data.current["dates"], data.previous.get("dates")
    fig = go.Figure()
    if before is not None:
        shift = now["date"].min() - before["date"].min()
        prev = daily(before)
        fig.add_scatter(
            x=prev["date"] + shift,
            y=prev[metric],
            name="Previous period",
            line=dict(color="#9aa0a6", width=2, dash="dot"),
            customdata=prev["date"].dt.strftime("%d %b"),
            hovertemplate=f"%{{y:{hover}}}{unit} (%{{customdata}})",
        )
    cur = daily(now)
    fig.add_scatter(
        x=cur["date"],
        y=cur[metric],
        name="Current period",
        line=dict(color=color, width=2),
        hovertemplate=f"%{{y:{hover}}}{unit}",
    )
    fig.update_layout(hovermode="x unified", showlegend=before is not None)
    # Position 1 is best, so that axis runs downwards.
    fig.update_yaxes(
        ticksuffix=unit + "  ",
        nticks=5,
        **({"autorange": "reversed"} if metric == "position" else {"rangemode": "tozero"}),
    )
    fig.update_xaxes(
        showgrid=False, tickformat="%d %b", hoverformat="%d %b %Y", ticklabelstandoff=8
    )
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


def change_text(data, metric):
    """Change since the previous period, for a metric tile."""
    if "dates" not in data.previous:
        return "No previous period"
    now, before = (
        analysis.totals(data.current["dates"])[metric],
        analysis.totals(data.previous["dates"])[metric],
    )
    if metric in ("clicks", "impressions"):
        value, unit = analysis.pct_change(now, before), "%"
    else:
        value, unit = now - before, " points" if metric == "ctr" else ""
    if value is None or pd.isna(value):
        return "No comparison"
    if metric == "position":
        word = "worse" if value > 0 else "better"
        return (
            f"{abs(value):.1f} {word} than previous" if abs(value) >= 0.05 else "Same as previous"
        )
    arrow = "▲" if value > 0 else "▼" if value < 0 else ""
    digits = 1 if unit == "%" else 2
    return f"{arrow} {abs(value):.{digits}f}{unit} vs previous"


def tile(data, metric):
    """Metric card whose checkbox turns the matching chart on or off."""
    label, _, form, _ = METRICS[metric]
    state = f"show_{metric}"
    st.session_state[state] = st.session_state.get(state, metric in ("clicks", "impressions"))
    on = st.session_state[state]
    value = analysis.totals(data.current["dates"])[metric]
    with st.container(key=f"tile_{metric}_{'on' if on else 'off'}"):
        st.checkbox(label, key=state)
        st.html(
            f'<div class="tile-value">{"–" if pd.isna(value) else form.format(value)}</div>'
            f'<div class="tile-delta">{change_text(data, metric)}</div>'
        )
    return on


def header(data, title):
    st.title(title)

    def period(df):
        return f"{df['date'].min():%d %b %Y} – {df['date'].max():%d %b %Y}"

    chips = f'<span class="chip">{period(data.current["dates"])}</span>'
    if "dates" in data.previous:
        chips += f'<span class="chip">Compared with {period(data.previous["dates"])}</span>'
    if data.is_sample:
        chips += '<span class="chip sample">Made-up sample data</span>'
    st.html(chips)


def need_previous():
    st.info("Add the previous period's export in the sidebar to see CTR drops.")
