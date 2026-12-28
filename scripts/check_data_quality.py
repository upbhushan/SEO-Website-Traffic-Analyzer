"""Load exports, clean them and run the SQL data-quality checks.

Usage: python -m scripts.check_data_quality [folder]
The folder holds current/ and, optionally, previous/. Exits with 1 if a check fails.
"""

import sys
from pathlib import Path

from seo_dashboard.loading import read_exports
from seo_dashboard.quality import run_checks


def main(folder="sample_data"):
    periods = {}
    for period in ("current", "previous"):
        files = sorted(p for p in Path(folder, period).glob("*") if p.suffix in (".csv", ".zip"))
        periods[period], _ = read_exports([(p.name, p.read_bytes()) for p in files])
    if not periods["current"]:
        print(f"No Search Console exports found in {Path(folder, 'current')}")
        return 1
    results = run_checks(periods)
    print(results.to_string(index=False))
    return int((results["Result"] == "Fail").any())


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:2]))
