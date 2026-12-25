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

Margin per order = 22% × (GMV − discount) + delivery fee − rider cost − ₹7 packaging − night store cost.

Night store cost is ₹2,300 × every night-enabled store × 56 nights (28 Sep to 22 Nov).

| Since launch | Night | Day |
|---|---|---|
| Margin per order | −₹21.52 | ₹97.17 |
| With refunds deducted | −₹34.44 | ₹86.76 |

| City | Night margin | With refunds |
|---|---|---|
| Hyderabad | −₹52.14 | −₹63.64 |
| Gurugram | −₹50.65 | −₹63.53 |
| Mumbai | −₹9.41 | −₹22.73 |
| Bengaluru | −₹1.77 | −₹15.06 |

**Conclusion:** night orders are not margin-positive in any city.

**Assumption:** the cost sheet formula does not mention refunds, so the main figures leave them out.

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

## Assumptions

Definitions taken as given: night is 00:00–04:00 IST and everything else is day; since launch is from 28 September 2026 00:00 IST; delivered orders only; costs and rates come from the cost files.

Choices made where the brief does not specify:

- Refunds are not deducted from the main margin, as the cost sheet formula does not mention them. Margin with refunds deducted is shown alongside.
- A refund counts in the period and hour band of its original order.
- Refunded orders stay as delivered orders and carry rider and packaging cost.
- Store cost covers 56 nights (28 September to 22 November), including store-nights with no orders.
- The cost sheet spreads store cost over each store-night's orders. For city and night totals, the total store cost is divided by total night orders, so that empty store-nights are still counted.
- Duplicates are rows with the same `order_id` and `status`.
- On-time means delivered minutes are not more than promised minutes.
- The hour-band table splits day into 04–06, 06–22 and 22–24 to follow rider cost changes. The headline figures use only the given night and day split.
