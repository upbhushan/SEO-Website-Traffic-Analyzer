from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).parent.parent / "app.py")


def test_sample_dashboard_and_controls():
    app = AppTest.from_file(APP, default_timeout=60).run()
    assert not app.exception and not app.error and not app.warning
    assert [m.label for m in app.metric] == ["Clicks", "Impressions", "CTR", "Average position"]
    app.number_input[0].set_value(10_000_000).run()
    assert not app.exception and app.success


def test_upload_mode_waits_for_files():
    app = AppTest.from_file(APP, default_timeout=60).run()
    app.radio[0].set_value("Upload GSC exports").run()
    assert not app.exception and app.info
