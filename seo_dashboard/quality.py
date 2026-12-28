"""Validate cleaned data with the SQL checks in sql/, using in-memory SQLite."""

import re
import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd

SQL = Path(__file__).resolve().parent.parent / "sql"


def load_checks():
    """Return {check name: SQL} from the '-- name:' blocks in quality_checks.sql."""
    text = (SQL / "quality_checks.sql").read_text(encoding="utf-8")
    parts = re.split(r"^-- name: (.+)$", text, flags=re.MULTILINE)
    return dict(zip(parts[1::2], (sql.strip() for sql in parts[2::2]), strict=True))


def run_checks(periods):
    """Check {period: {report type: DataFrame}}; one result row per check."""
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript((SQL / "schema.sql").read_text(encoding="utf-8"))
        for period, reports in periods.items():
            for kind, df in reports.items():
                rows = df.assign(period=period)
                if kind == "dates":
                    rows["date"] = rows["date"].dt.strftime("%Y-%m-%d")
                rows.to_sql(kind, db, if_exists="append", index=False)
        results = [(name, len(db.execute(sql).fetchall())) for name, sql in load_checks().items()]
    df = pd.DataFrame(results, columns=["Check", "Problem rows"])
    return df.assign(Result=["Pass" if n == 0 else "Fail" for n in df["Problem rows"]])
