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

42,000 users: 21,098 free delivery, 20,902 control.

**Randomisation:** no significant difference in group size (p = 0.34), city mix (p = 0.49), or pre-launch orders (p = 0.83) and AOV (p = 0.14).

| Since launch, per assigned user | Control | Free | Difference (95% CI) | p |
|---|---|---|---|---|
| Night conversion | 21.18% | 21.53% | +0.35 pts (−0.43 to 1.14) | 0.38 |
| Night orders | 0.650 | 0.747 | +0.097 (0.067 to 0.126) | <0.001 |
| Night AOV (per order) | ₹474.54 | ₹475.54 | +₹0.99 (−4.21 to 6.19) | 0.71 |
| Night margin | ₹40.30 | ₹27.82 | −₹12.48 (−14.16 to −10.80) | <0.001 |
| Day orders | 3.421 | 3.454 | +0.033 (−0.026 to 0.091) | 0.28 |
| Margin, all orders | ₹371.84 | ₹364.37 | −₹7.47 (−13.77 to −1.16) | 0.02 |

**Novelty effect:** the lift in night orders was 36.6% in week 1, 27.2% in week 2, about 10–14% in weeks 3–6, 7.5% in week 7 (not significant) and 0% in week 8.

**Reading:** free delivery brought more night orders from a similar number of users, lowered margin, and the extra ordering faded away.

**Method:** Welch z-tests with 95% confidence intervals; per-order ratios use user-level standard errors. Margin here is before night store cost, which is a fixed cost that the delivery fee does not change.

**With night store cost** (each city's total spread over its night orders):

| Night margin | Control | Free | Difference (95% CI) |
|---|---|---|---|
| Per assigned user | −₹5.39 | −₹24.59 | −₹19.20 (−20.51 to −17.89) |
| Per order | −₹8.29 | −₹32.93 | −₹24.64 (−26.17 to −23.10) |

The conclusion holds either way: free delivery lowers margin. This allocation charges more store cost to the group that orders more, although the total store cost is fixed.

### Where the experiment could be wrong

- **Short window:** 8 weeks cannot show long-term habit or retention. The lift reaching zero in week 8 rests on one week.
- **Shared operations:** both groups use the same stores and riders, so extra orders from one group could affect delivery times for the other. This was not tested.
- **Small conversion effects:** the conversion interval is −0.43 to +1.14 points, so a small real effect cannot be ruled out.
- **Many comparisons:** weekly and secondary tests are not adjusted for multiple testing.
- **Store cost allocation:** splitting a fixed cost by orders charges more to the group that orders more.
- **Scope:** results apply to these 4 cities and to a ₹25 fee against ₹0, not to other fee levels.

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
