import duckdb
import pandas as pd


query = """
SELECT
    CASE
        WHEN t <  DATE '2018-01-01'                          THEN '0_truoc_2018'
        WHEN t <= DATE '2023-12-22'                          THEN '1_train'
        WHEN t <= DATE '2023-12-31'                          THEN '2_purge_train'
        WHEN t <= DATE '2024-12-24'                          THEN '3_valid'
        WHEN t <= DATE '2024-12-31'                          THEN '4_purge_valid'
        ELSE                                                      '5_test'
    END AS nhom,
    COUNT(*)                                                 AS so_dong,
    COUNT(DISTINCT t)                                        AS so_ngay,
    MIN(t)                                                   AS ngay_dau,
    MAX(t)                                                   AS ngay_cuoi,
    COUNT(*) FILTER (WHERE label_5d IS NULL OR isnan(label_5d)) AS label_thieu
FROM (
    SELECT CAST(t AS DATE) AS t, CAST(label_5d AS DOUBLE) AS label_5d
    FROM read_parquet('data/data.parquet')
)
GROUP BY nhom
ORDER BY nhom
SELECT
    CAST(t AS DATE) AS t,
    COUNT(*) AS so_dong_thieu,
    COUNT(*) FILTER (WHERE ret_fwd5 IS NULL OR isnan(ret_fwd5))         AS thieu_co_phieu,
    COUNT(*) FILTER (WHERE idx_ret_fwd5 IS NULL OR isnan(idx_ret_fwd5)) AS thieu_index,
    CASE WHEN COUNT(*) <= 5 THEN string_agg(symbol, ', ') END           AS ma
FROM read_parquet('data/data.parquet')
WHERE CAST(t AS DATE) >= DATE '2018-01-01'
  AND (label_5d IS NULL OR isnan(label_5d))
GROUP BY 1
ORDER BY 1

"""

con = duckdb.connect()
result = con.execute(query).fetchdf()
con.close()

print(result.to_string(index=False))
print("Tổng:", result["so_dong"].sum())