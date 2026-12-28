import io
import zipfile

import pytest

from seo_dashboard import loading
from seo_dashboard.loading import read_exports


def test_zip_upload_ignores_other_reports():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        z.writestr("Chart.csv", "Date,Clicks,Impressions,CTR,Position\n2026-11-01,5,100,5%,3\n")
        z.writestr("Countries.csv", "Country,Clicks,Impressions,CTR,Position\nIndia,5,100,5%,3\n")
        z.writestr("Filters.csv", "Filter,Value\nSearch type,Web\n")
    reports, _ = read_exports([("export.zip", buffer.getvalue())])
    assert list(reports) == ["dates"]


def test_compare_export_gives_clear_error():
    csv = b"Top pages,Last 28 days Clicks,Previous 28 days Clicks\nhttps://x.com,1,2\n"
    with pytest.raises(ValueError, match="one date range"):
        read_exports([("Pages.csv", csv)])


def test_oversized_zip_is_refused(monkeypatch):
    monkeypatch.setattr(loading, "MAX_UNZIPPED_BYTES", 10)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        z.writestr("Chart.csv", "Date,Clicks,Impressions,CTR,Position\n")
    with pytest.raises(ValueError, match="too large"):
        read_exports([("export.zip", buffer.getvalue())])


@pytest.mark.parametrize(
    "name, content, message",
    [
        ("export.zip", b"not a zip", "not a valid ZIP"),
        ("Pages.csv", b"", "could not be read"),
    ],
)
def test_damaged_files_give_clear_errors(name, content, message):
    with pytest.raises(ValueError, match=message):
        read_exports([(name, content)])
