"""SEO / Website Traffic Analytics Dashboard. Run: streamlit run app.py"""

from functools import partial
from pathlib import Path

import streamlit as st

from seo_dashboard.ui import data_source, pages

ASSETS = Path(__file__).parent / "assets"

# (page function, title, icon). The function name is also the page's URL.
PAGES = [
    (pages.overview, "Overview", "home"),
    (pages.top_results, "Top pages and keywords", "bar_chart"),
    (pages.ctr_drops, "CTR drops", "trending_down"),
    (pages.keyword_groups, "Keyword groups", "sell"),
    (pages.data_quality, "Data cleaning report", "fact_check"),
]

st.set_page_config(
    page_title="SEO Traffic Analytics", page_icon=":material/monitoring:", layout="wide"
)
st.html(ASSETS / "style.css")
st.logo(ASSETS / "logo.svg", size="large")

data = None


def show(view):
    view(data)


page = st.navigation(
    [
        st.Page(
            partial(show, view),
            title=title,
            icon=f":material/{icon}:",
            url_path=view.__name__,
            default=view is pages.overview,
        )
        for view, title, icon in PAGES
    ]
)
data = data_source.load()
page.run()
