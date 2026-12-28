import pandas as pd
import pytest

from seo_dashboard.quality import run_checks

GOOD = {"date": "2026-11-01", "clicks": 5, "impressions": 100, "ctr": 5.0, "position": 3.0}


def failed(*rows):
    df = pd.DataFrame(rows)
    df["date"] = pd.to_datetime(df["date"])
    results = run_checks({"current": {"dates": df}})
    return list(results.loc[results["Result"] == "Fail", "Check"])


def test_clean_data_passes():
    assert failed(GOOD, GOOD | {"date": "2026-11-02"}) == []


@pytest.mark.parametrize(
    "bad, check",
    [
        ({"clicks": None}, "Every row has a key and counts"),
        ({"date": "2026-11-01"}, "No duplicate keys within a report"),
        ({"clicks": 200, "ctr": 200.0}, "Clicks are between 0 and impressions"),
        ({"ctr": 9.0}, "CTR equals clicks / impressions"),
        ({"position": 0.5}, "Average position is 1 or more"),
        ({"date": "2026-11-05"}, "No missing days"),
    ],
)
def test_each_check_catches_its_problem(bad, check):
    assert check in failed(GOOD, GOOD | {"date": "2026-11-02"} | bad)
