from pathlib import Path

import pytest

from scripts.check_data_quality import main
from seo_dashboard.analysis import ctr_drops, insights, totals
from seo_dashboard.loading import read_exports

SAMPLE = Path(__file__).resolve().parents[2] / "sample_data"


def load(period):
    return read_exports([(p.name, p.read_bytes()) for p in (SAMPLE / period).glob("*.csv")])[0]


def test_sample_exports_to_insights():
    current, previous = load("current"), load("previous")
    assert set(current) == {"dates", "pages", "queries"}
    assert totals(current["dates"])["clicks"] < totals(previous["dates"])["clicks"]
    worst = ctr_drops(current["pages"], previous["pages"], "page").iloc[0]
    assert worst["page"].endswith("/products/cctv-camera")
    assert any("cctv-camera" in text for text in insights(current, previous))


@pytest.mark.parametrize("folder, code", [(SAMPLE, 0), ("no-such-folder", 1)])
def test_quality_command_exit_code(folder, code):
    assert main(str(folder)) == code
