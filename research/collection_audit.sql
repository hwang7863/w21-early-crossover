-- Read-only D1 collection audit. No credentials or row payloads.
WITH dates AS (
 SELECT market, trade_date, row_count, length(CAST(payload AS BLOB)) AS bytes FROM raw_daily
 UNION ALL
 SELECT market, trade_date, row_count, byte_count AS bytes FROM packed_daily
), grouped AS (
 SELECT market, COUNT(*) AS saved_days, COUNT(DISTINCT trade_date) AS distinct_days,
 MIN(trade_date) AS oldest, MAX(trade_date) AS newest, SUM(row_count) AS rows,
 SUM(bytes) AS payload_bytes FROM dates GROUP BY market
)
SELECT g.*, c.next_date,
 (SELECT COUNT(*) FROM review_dates r WHERE r.market=g.market) AS review_days
 FROM grouped g LEFT JOIN backfill_cursor c ON c.market=g.market ORDER BY g.market;
