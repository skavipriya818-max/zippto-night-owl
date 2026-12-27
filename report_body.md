## Data quality (M1)
|Issue|Rows|Fix|
|---|---|---|
|UTC stamps (`legacy_pos`)|102,224|Added 5h30m|
|City variants and stray spaces|102,359|Mapped to 4 cities|
|Duplicate order rows|3,702|One kept per order_id and status|
|Test orders (`C_TEST_QA`, ₹1)|917 raw, 900 after dedup|Removed|
|Refunds as negative rows|10,128 raw, 10,005 after dedup|Rolled up to parent order; take its date and hour|
|Cancelled|8,661 non-test after dedup|Excluded|

Row counts: 340,249 raw, then 336,547 after dedup, then 316,981 delivered non-test orders.

Check on the UTC fix: after conversion, no night orders exist before the 28 September launch.

## Unit economics (M2)
Margin = 22% × (GMV − discount) + delivery fee − rider − ₹7 packaging − store-night cost. There are 896 store-nights (16 stores × 56 nights), none idle. Night is margin-negative (₹-21.52); day is positive (₹97.17). Deducting full refunds gives ₹-34.44 and ₹86.76, so the conclusion holds. The dashboard shows hour band by city.

## Experiment (M4)
Randomisation passes: split p = 0.34, city p = 0.49, pre-launch orders p = 0.83, pre-launch GMV p = 0.53. Intervals are 95% (Welch for per-user metrics, delta method for ratios). Margins here exclude fixed store cost. Night lift fades by about 4 points a week (linear fit, p = 0.002). Night AOV did not change.

## Bonus
Control users who later ordered at night had 3.46 pre-launch orders against 3.40 for others: no meaningful difference.
Night forecast, next 4 weeks: about 3,550 orders a week (roughly 510 a day), based on the last 4 weeks. This is a flat baseline; it ignores holidays and policy changes.

## AI judgment (M7)
AI (Claude) profiled the data and drafted the SQL, analysis, dashboard, report and memo. Automated checks: refund-to-parent matching, time zone test, randomisation balance.
One error found in testing: the first SQL draft produced decimal cost columns that crashed the dashboard; a headless test caught it and the columns were cast to DOUBLE.
TO BE COMPLETED BY THE AUTHOR: what you checked by hand, and one place the AI was wrong.
