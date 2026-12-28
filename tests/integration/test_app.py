from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest
from streamlit.util import calc_hash

APP = str(Path(__file__).resolve().parents[2] / "app.py")


def open_page(name=""):
    app = AppTest.from_file(APP, default_timeout=60)
    if name:
        app._page_hash = calc_hash(name)
    return app.run()


@pytest.mark.parametrize(
    "name, title",
    [
        ("", "Overview"),
        ("top_results", "Top pages and keywords"),
        ("ctr_drops", "CTR drops"),
        ("keyword_groups", "Keyword groups"),
        ("data_quality", "Data cleaning report"),
    ],
)
def test_every_page_opens(name, title):
    app = open_page(name)
    assert not app.exception and not app.error and not app.warning
    assert app.title[0].value == title
    assert not any("DashboardData" in s.value for s in app.subheader)


def test_metric_tiles_turn_charts_on_and_off():
    app = open_page()
    assert [c.value for c in app.checkbox] == [True, True, False, False]
    app.checkbox[2].check().run()
    assert not app.exception
    assert "CTR per day" in [s.value for s in app.subheader]
    for box in range(3):
        app.checkbox[box].uncheck()
    app.run()
    assert "Tick a metric" in app.info[0].value


def test_search_and_minimum_impressions():
    app = open_page("top_results")
    app.text_input[0].set_value("no such page").run()
    assert not app.exception and "Nothing matches" in app.info[0].value
    app = open_page("ctr_drops")
    app.number_input[0].set_value(10_000_000).run()
    assert not app.exception and app.success


def test_upload_mode_waits_for_files():
    app = open_page()
    app.radio[0].set_value("Upload GSC exports").run()
    assert not app.exception and app.info
