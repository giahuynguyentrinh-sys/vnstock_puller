import duckdb

con = duckdb.connect()

query = """
WITH dates AS (
    SELECT DISTINCT CAST(t AS DATE) AS date
    FROM read_parquet('data/data.parquet')
    WHERE t IS NOT NULL
),
gaps AS (
    SELECT
        LAG(date) OVER (ORDER BY date) AS prev_date,
        date AS current_date
    FROM dates
)
SELECT
    prev_date,
    current_date,
    DATE_DIFF('day', prev_date, current_date) AS gap_days
FROM gaps
WHERE DATE_DIFF('day', prev_date, current_date) > 10
ORDER BY gap_days DESC;
"""

result = con.execute(query).fetchdf()

if result.empty:
    print("No gaps greater than 10 days.")
else:
    print(result.to_string(index=False))

con.close()