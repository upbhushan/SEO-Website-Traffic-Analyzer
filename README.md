# SEO / Website Traffic Analyzer

[![CI](https://github.com/upbhushan/SEO-Website-Traffic-Analyzer/actions/workflows/ci.yml/badge.svg)](https://github.com/upbhushan/SEO-Website-Traffic-Analyzer/actions/workflows/ci.yml)

A dashboard that turns Google Search Console (GSC) CSV exports into answers: is traffic growing,
which pages lost clicks, and what to fix first. Built with Pandas, Streamlit and Plotly.

![Overview page with sample data](docs/overview.png)

## Install and run

You need Python 3.12 or newer.

Windows (PowerShell):

```powershell
git clone https://github.com/upbhushan/SEO-Website-Traffic-Analyzer.git
cd SEO-Website-Traffic-Analyzer
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m streamlit run app.py
```

macOS or Linux: the same, with `python3 -m venv .venv` and `.venv/bin/python`.

With [uv](https://docs.astral.sh/uv/): `uv sync`, then `uv run streamlit run app.py`.

It opens at http://localhost:8501 with made-up sample data. No API keys or settings are needed.

## Use your own data

1. In Search Console open **Performance**, choose a date range (for example the last 28 days) and
   use **Export → Download CSV**. Do not use the Compare view.
2. Export the period before it in the same way, with the same number of days.
3. In the sidebar choose **Upload GSC exports** and add both ZIP files.

The previous period is optional, but CTR drops need it.

## Features

| Page | What it shows |
|---|---|
| Overview | Daily trends for clicks, impressions, CTR and position, plus key insights |
| Top pages and keywords | Ranked by clicks or impressions, with search |
| CTR drops | Pages or keywords whose CTR fell, by estimated clicks lost, with a likely cause |
| Keyword groups | Price, Supplier, Local, Informational and Other |
| Data cleaning report | What was fixed in each file, and the SQL data-quality checks |

Example insight from the sample data:

> **Fix first:** `/products/cctv-camera`. Its CTR fell from 5.6% to 3.1%, costing about 837 clicks.
> Ranking steady: check snippet.

To change the keyword groups, edit `KEYWORD_GROUPS` in
[seo_dashboard/config.py](seo_dashboard/config.py).

## How the data is cleaned

- `1,234` and `3.5%` become numbers. Blank, unreadable and impossible rows are removed.
- Exact duplicates are removed. Page variants (tracking parameters, `#fragments`, trailing slashes)
  and keyword variants (case, extra spaces) are merged.
- CTR is then recalculated from the totals, and position is weighted by impressions.

Six SQL checks in [sql/quality_checks.sql](sql/quality_checks.sql) validate the result. To run them
on a folder that holds `current/` and `previous/` exports:

```shell
uv run python -m scripts.check_data_quality sample_data
```

## Tests

```shell
uv run pytest tests/unit tests/integration
uv run playwright install chromium
uv run pytest tests/e2e
```

CI runs linting, all tests, the data-quality checks and a dependency vulnerability scan on every push.

## More

[Architecture](docs/architecture.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) ·
[Code of conduct](CODE_OF_CONDUCT.md) · [MIT License](LICENSE)

The layout is inspired by Google Search Console. This project is not affiliated with Google.
