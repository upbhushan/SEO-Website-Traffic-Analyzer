-- Cleaned Search Console data, one table per report.
CREATE TABLE dates (
    period TEXT NOT NULL, date TEXT, clicks INTEGER, impressions INTEGER, ctr REAL, position REAL
);
CREATE TABLE pages (
    period TEXT NOT NULL, page TEXT, clicks INTEGER, impressions INTEGER, ctr REAL, position REAL
);
CREATE TABLE queries (
    period TEXT NOT NULL, query TEXT, clicks INTEGER, impressions INTEGER, ctr REAL, position REAL
);
-- All reports in one shape, so a check can cover them together.
CREATE VIEW all_rows AS
    SELECT period, 'dates' AS report, date AS item, clicks, impressions, ctr, position FROM dates
    UNION ALL SELECT period, 'pages', page, clicks, impressions, ctr, position FROM pages
    UNION ALL SELECT period, 'queries', query, clicks, impressions, ctr, position FROM queries;
