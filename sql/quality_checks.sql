-- Each check returns the rows that break the rule, so 0 rows means it passed.

-- name: Every row has a key and counts
SELECT * FROM all_rows
WHERE item IS NULL OR TRIM(item) = '' OR clicks IS NULL OR impressions IS NULL;

-- name: No duplicate keys within a report
SELECT period, report, item, COUNT(*) AS copies FROM all_rows
GROUP BY period, report, item HAVING COUNT(*) > 1;

-- name: Clicks are between 0 and impressions
SELECT * FROM all_rows WHERE clicks < 0 OR clicks > impressions;

-- name: CTR equals clicks / impressions
SELECT * FROM all_rows
WHERE impressions > 0 AND (ctr IS NULL OR ABS(ctr - 100.0 * clicks / impressions) > 0.001);

-- name: Average position is 1 or more
SELECT * FROM all_rows WHERE impressions > 0 AND position < 1;

-- name: No missing days
SELECT period, JULIANDAY(MAX(date)) - JULIANDAY(MIN(date)) + 1 - COUNT(DISTINCT date) AS missing_days
FROM dates GROUP BY period HAVING missing_days <> 0;
