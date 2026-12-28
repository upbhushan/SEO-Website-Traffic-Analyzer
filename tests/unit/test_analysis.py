import pytest

from seo_dashboard.analysis import ctr_drops, keyword_group
from tests.helpers import frame


def test_ctr_drops():
    prev = frame(
        "page",
        [
            ["https://x.com/a", "100", "1000", "", "3"],
            ["https://x.com/b", "50", "1000", "", "3"],
            ["https://x.com/c", "10", "50", "", "3"],
            ["https://x.com/d", "100", "1000", "", "3"],
        ],
    )
    cur = frame(
        "page",
        [
            ["https://x.com/a", "100", "2000", "", "3"],
            ["https://x.com/b", "60", "1000", "", "3"],
            ["https://x.com/c", "1", "50", "", "3"],
            ["https://x.com/d", "80", "1000", "", "5"],
        ],
    )
    drops = ctr_drops(cur, prev, "page")
    assert list(drops["page"]) == ["https://x.com/a", "https://x.com/d"]  # b rose, c is too small
    assert list(drops["clicks_lost"].round(6)) == [100, 20]
    assert drops["likely_cause"][0].startswith("Ranking steady")
    assert drops["likely_cause"][1] == "Ranking fell"


@pytest.mark.parametrize(
    "query, group",
    [
        ("water pump price", "Price"),
        ("led supplier in delhi", "Supplier"),
        ("pump near me", "Local"),
        ("how to fit a pump", "Informational"),
        ("corporate gifts", "Other"),
    ],
)
def test_keyword_group_matches_whole_words(query, group):
    assert keyword_group(query) == group
