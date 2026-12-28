import pytest

from seo_dashboard.cleaning import clean_report, clean_url
from tests.helpers import frame, raw


def test_cleaning_fixes_numbers_duplicates_and_bad_rows():
    df, stats = clean_report(
        raw(
            "Top queries",
            [
                ["Water  Pump", "1,000", "10,000", "10%", "2"],
                ["water pump", "0", "10,000", "0%", "4"],
                ["steel", "5", "100", "5%", "3"],
                ["steel", "5", "100", "5%", "3"],
                [None, "5", "100", "5%", "3"],
                ["bad", "n/a", "-", "", ""],
                ["impossible", "20", "10", "200%", "1"],
            ],
        ),
        "queries",
    )
    assert list(df["query"]) == ["steel", "water pump"]
    pump = df.iloc[1]
    assert (pump["clicks"], pump["impressions"], pump["ctr"], pump["position"]) == (
        1000,
        20000,
        5,
        3,
    )
    assert (
        stats["Duplicates removed"],
        stats["Invalid rows removed"],
        stats["Variants merged"],
    ) == (1, 3, 1)


def test_position_is_weighted_by_impressions():
    df = frame("query", [["a", "1", "300", "", "2"], ["A", "1", "100", "", "10"]])
    assert df.iloc[0]["position"] == 4


@pytest.mark.parametrize(
    "url, expected",
    [
        ("https://X.com/a/?utm_source=m&id=5#top", "https://x.com/a?id=5"),
        ("https://x.com/", "https://x.com/"),
        ("https://x.com/a?gclid=1", "https://x.com/a"),
    ],
)
def test_clean_url(url, expected):
    assert clean_url(url) == expected
