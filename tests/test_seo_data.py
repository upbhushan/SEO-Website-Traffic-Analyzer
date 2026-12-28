import io
import zipfile

import pandas as pd
import pytest

import seo_data as seo


def raw(first, rows):
    return pd.DataFrame(rows, columns=[first, "Clicks", "Impressions", "CTR", "Position"], dtype=str)


def frame(key, rows):
    return seo.clean_report(raw(key, rows), {"page": "pages", "query": "queries"}[key])[0]


def test_cleaning_fixes_numbers_duplicates_and_bad_rows():
    df, stats = seo.clean_report(raw("Top queries", [
        ["Water  Pump", "1,000", "10,000", "10%", "2"],
        ["water pump", "0", "10,000", "0%", "4"],
        ["steel", "5", "100", "5%", "3"],
        ["steel", "5", "100", "5%", "3"],
        [None, "5", "100", "5%", "3"],
        ["bad", "n/a", "-", "", ""],
        ["impossible", "20", "10", "200%", "1"],
    ]), "queries")
    assert list(df["query"]) == ["steel", "water pump"]
    pump = df.iloc[1]
    assert (pump["clicks"], pump["impressions"], pump["ctr"], pump["position"]) == (1000, 20000, 5, 3)
    assert (stats["Duplicates removed"], stats["Invalid rows removed"], stats["Variants merged"]) == (1, 3, 1)


def test_position_is_weighted_by_impressions():
    df = frame("query", [["a", "1", "300", "", "2"], ["A", "1", "100", "", "10"]])
    assert df.iloc[0]["position"] == 4


@pytest.mark.parametrize("url, expected", [
    ("https://X.com/a/?utm_source=m&id=5#top", "https://x.com/a?id=5"),
    ("https://x.com/", "https://x.com/"),
    ("https://x.com/a?gclid=1", "https://x.com/a"),
])
def test_clean_url(url, expected):
    assert seo.clean_url(url) == expected


def test_ctr_drops():
    prev = frame("page", [["https://x.com/a", "100", "1000", "", "3"], ["https://x.com/b", "50", "1000", "", "3"],
                          ["https://x.com/c", "10", "50", "", "3"], ["https://x.com/d", "100", "1000", "", "3"]])
    cur = frame("page", [["https://x.com/a", "100", "2000", "", "3"], ["https://x.com/b", "60", "1000", "", "3"],
                         ["https://x.com/c", "1", "50", "", "3"], ["https://x.com/d", "80", "1000", "", "5"]])
    drops = seo.ctr_drops(cur, prev, "page")
    assert list(drops["page"]) == ["https://x.com/a", "https://x.com/d"]  # b rose, c is too small
    assert list(drops["clicks_lost"].round(6)) == [100, 20]
    assert drops["likely_cause"][0].startswith("Ranking steady")
    assert drops["likely_cause"][1] == "Ranking fell"


@pytest.mark.parametrize("query, group", [
    ("water pump price", "Price"), ("led supplier in delhi", "Supplier"), ("pump near me", "Local"),
    ("how to fit a pump", "Informational"), ("corporate gifts", "Other"),
])
def test_keyword_group_matches_whole_words(query, group):
    assert seo.keyword_group(query) == group


def test_zip_upload_ignores_other_reports():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        z.writestr("Chart.csv", "Date,Clicks,Impressions,CTR,Position\n2026-11-01,5,100,5%,3\n")
        z.writestr("Countries.csv", "Country,Clicks,Impressions,CTR,Position\nIndia,5,100,5%,3\n")
        z.writestr("Filters.csv", "Filter,Value\nSearch type,Web\n")
    reports, _ = seo.read_exports([("export.zip", buffer.getvalue())])
    assert list(reports) == ["dates"]


def test_compare_export_gives_clear_error():
    csv = b"Top pages,Last 28 days Clicks,Previous 28 days Clicks\nhttps://x.com,1,2\n"
    with pytest.raises(ValueError, match="one date range"):
        seo.read_exports([("Pages.csv", csv)])
