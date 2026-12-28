# SEO / Website Traffic Analytics Dashboard

A Streamlit dashboard that reads Google Search Console (GSC) CSV exports.
Stack: Pandas, Streamlit, Plotly.

## Run

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m streamlit run app.py
```

It opens at http://localhost:8501 with made-up sample data.

## Use your own data

1. In Search Console open **Performance**, choose a date range (for example the last 28 days) and
   use **Export → Download CSV**. Do not use the Compare view.
2. Export the period before it in the same way, with the same number of days.
3. In the sidebar choose **Upload GSC exports** and add both ZIP files.

The previous period is optional, but CTR drops need it.

## Features

| Feature | What it shows |
|---|---|
| Clicks and impressions trends | Daily lines, current against previous period |
| Top pages | Pages ranked by clicks or impressions |
| CTR drops | Pages or keywords whose CTR fell, ranked by estimated clicks lost, with a likely cause |
| Keyword grouping | Price, Supplier, Local, Informational, Other, with clicks and CTR |
| Key insights | Short findings written from the data |

## How the data is cleaned

- `1,234` and `3.5%` become numbers. Blank, unreadable and impossible rows are removed.
- Exact duplicate rows are removed.
- Page variants (tracking parameters, `#fragments`, trailing slashes) and keyword variants
  (case, extra spaces) are merged.
- After merging, CTR is recalculated from the totals and position is weighted by impressions.

The **Data cleaning report** page counts each change.

## Files

- `app.py`: dashboard pages
- `logo.svg`, `style.css`: look and feel (layout inspired by Google Search Console; not a Google product)
- `seo_data.py`: loading, cleaning and analysis. Edit `KEYWORD_GROUPS` here to change the groups;
  a keyword goes into the first group that matches.
- `make_sample_data.py`: recreates `sample_data/`
- `tests/`: run with `.venv\Scripts\python -m pytest`
