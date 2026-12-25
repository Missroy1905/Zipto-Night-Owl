# Zippto Night Owl: the 12 answers

Queries are DuckDB SQL, run from the repo root. Cleaned data is `data/orders_clean.parquet` (made by `clean.py`).
All queries are in `queries.sql`. Run `python clean.py`, then `python run_queries.py`.

| # | Question | Answer |
|---|---|---|
| 1 | Delivered orders after cleaning | **316,981** |
| 2 | Net GMV by city since launch | pending |
| 3 | Night share of orders | pending |
| 4 | AOV, night and day | pending |
| 5 | On-time %, night and day | pending |
| 6 | Contribution margin per order, night and day | pending |
| 7 | City with the most negative night margin | pending |
| 8 | Night repeat rate | pending |
| 9 | Refund rate, night and day | pending |
| 10 | Duplicate rows removed | **3,702** |
| 11 | Raw rows stamped in UTC | **102,224** |
| 12 | Night orders per assigned user and lift | pending |

## Queries

### Q1
```sql
SELECT COUNT(*) FROM 'data/orders_clean.parquet' WHERE status = 'DELIVERED';
```

### Q10
```sql
SELECT COUNT(*) - COUNT(DISTINCT (order_id, status))
FROM read_csv('data/orders.csv', all_varchar = true);
```

### Q11
```sql
SELECT COUNT(*) FROM read_csv('data/orders.csv', all_varchar = true)
WHERE created_at LIKE '%Z';
```
