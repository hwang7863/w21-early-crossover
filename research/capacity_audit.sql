-- Read-only; payload estimates are not actual allocated D1 size.
WITH snapshots AS (
 SELECT market,trade_date,row_count,length(CAST(payload AS BLOB)) AS bytes,0 AS packed FROM raw_daily
 UNION ALL
 SELECT market,trade_date,row_count,byte_count,1 FROM packed_daily
), days AS (
 SELECT trade_date,SUM(bytes) AS bytes,SUM(row_count) AS records
 FROM snapshots GROUP BY trade_date
 HAVING COUNT(*)=2 AND COUNT(DISTINCT market)=2 AND MIN(packed)=1
), totals AS (
 SELECT COUNT(*) AS snapshots,COALESCE(SUM(bytes),0) AS used_bytes,
 COUNT(*)-COUNT(DISTINCT market||':'||trade_date) AS duplicate_snapshots FROM snapshots
)
SELECT totals.*, (SELECT COUNT(*) FROM days) AS paired_packed_days,
 (SELECT ROUND(AVG(bytes)) FROM days) AS mean_packed_day_bytes,
 (SELECT MAX(bytes) FROM days) AS max_packed_day_bytes,
 (SELECT ROUND(AVG(bytes)*1380) FROM days) AS illustrative_1380_day_bytes,
 (SELECT CAST(MAX(0,340000000-used_bytes)/AVG(bytes) AS INTEGER) FROM days) AS additional_days_at_sample_mean
FROM totals;
