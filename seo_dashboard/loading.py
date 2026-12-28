"""Read Search Console exports from CSV or ZIP uploads."""

import io
import zipfile

import pandas as pd

from seo_dashboard.cleaning import clean_report
from seo_dashboard.config import MAX_UNZIPPED_BYTES, MAX_ZIP_FILES, REPORT_TYPES


def read_zip(name, archive):
    """Return the CSV files in a ZIP, refusing one that is suspiciously large."""
    members = [m for m in archive.infolist() if m.filename.lower().endswith(".csv")]
    if len(members) > MAX_ZIP_FILES or sum(m.file_size for m in members) > MAX_UNZIPPED_BYTES:
        raise ValueError(f"{name} is too large to be a Search Console export.")
    return [(m.filename, archive.read(m)) for m in members]


def read_exports(files):
    """Turn (filename, bytes) pairs into {report type: cleaned DataFrame}.

    Accepts CSV files or the ZIP that GSC downloads. Other reports in the ZIP
    (countries, devices, filters...) are ignored.
    Returns (reports, cleaning log).
    """
    csvs = []
    for name, content in files:
        if name.lower().endswith(".zip"):
            try:
                with zipfile.ZipFile(io.BytesIO(content)) as archive:
                    csvs += read_zip(name, archive)
            except zipfile.BadZipFile:
                raise ValueError(f"{name} is not a valid ZIP file.") from None
        else:
            csvs.append((name, content))

    reports, log = {}, []
    for name, content in csvs:
        try:
            raw = pd.read_csv(io.BytesIO(content), dtype=str, encoding="utf-8-sig")
        except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError):
            raise ValueError(f"{name} could not be read as a CSV file.") from None
        kind = REPORT_TYPES.get(str(raw.columns[0]).strip().lower())
        if kind is None:
            continue
        if kind in reports:
            raise ValueError(f"More than one {kind} report was uploaded for the same period.")
        reports[kind], stats = clean_report(raw, kind, name)
        log.append(stats)
    return reports, log
