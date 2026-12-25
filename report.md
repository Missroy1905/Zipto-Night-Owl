# Zippto Night Owl: report

## 1. Data quality

| Issue | Rows affected | Fix |
|---|---|---|
| UTC and IST timestamps mixed (`legacy_pos` is UTC) | 102,224 | Added 5:30 to get IST |
| City spelled in different ways | 102,359 | Mapped to 4 city names |
| Duplicate orders | 3,702 | Kept one row per `order_id` + `status` |
| Test orders | 917 raw (900 left after deduplication) | Removed |
| Refunds stored as negative rows | 10,005 after cleaning | Kept and linked by removing `-R` from the ID |

| Stage | Rows |
|---|---|
| Raw | 340,249 |
| After removing duplicates | 336,547 |
| After removing test orders | 335,647 |

Final rows: 316,981 delivered, 10,005 refunded, 8,661 cancelled.

**Cleaning decision:** times and city names are fixed before comparing copies, because the app and POS versions of one order differ in both.

## 2. Unit economics
Pending.

## 3. Experiment readout
Pending.

## 4. Dashboard
Link pending.

## 5. CFO memo
Pending.

## 6. AI judgment
- **Where AI helped:** plan, cleaning script, first data checks.
- **How I checked it:** ran `clean.py` on my laptop and compared the row counts.
- **One place it was wrong:** to be filled with a real example.
