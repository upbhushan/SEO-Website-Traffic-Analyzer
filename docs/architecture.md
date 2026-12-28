# Architecture

```mermaid
flowchart LR
    A[GSC ZIP or CSVs] --> B[loading.py<br>read files, find report type]
    B --> C[cleaning.py<br>fix numbers, drop bad rows, merge variants]
    C --> D[analysis.py<br>totals, CTR drops, groups, insights]
    C --> E[quality.py + sql/<br>SQL data-quality checks]
    D --> F[ui/pages.py]
    E --> F
```

| Path | Responsibility |
|---|---|
| `app.py` | Entry point: page setup and navigation |
| `seo_dashboard/config.py` | Keyword groups, thresholds, upload limits |
| `seo_dashboard/loading.py` | Reads CSV or ZIP bytes and detects each report from its first column |
| `seo_dashboard/cleaning.py` | Cleans one report and counts what it changed |
| `seo_dashboard/analysis.py` | Calculations, with no user-interface code |
| `seo_dashboard/quality.py` | Loads cleaned data into in-memory SQLite and runs `sql/quality_checks.sql` |
| `seo_dashboard/ui/` | Sidebar data source, reusable components and the five pages |
| `scripts/` | Sample data generator and command-line quality check |

## Decisions

- **CTR and position are recalculated.** After rows are merged, CTR is total clicks / total
  impressions and position is weighted by impressions. A simple average would be wrong.
- **Clicks lost** = fall in CTR × current impressions. It is an estimate for ranking what to fix.
- **Two separate exports, not the Compare export**, so both periods go through the same cleaning.
- **One chart per metric.** Clicks and impressions differ too much in size to share an axis honestly.
- **Nothing is stored.** Data lives only in the browser session, so there is no database to secure.

## Known limits

- Search Console exports at most 1,000 pages and queries, and hides rare queries.
- Keyword groups are word rules: a keyword joins the first group that matches.
- Files are processed again on each interaction, which suits exports of this size.
