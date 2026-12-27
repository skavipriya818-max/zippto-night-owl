# Zippto Night Owl report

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
I checked the dashboard in a private window: it showed 316,981 orders, and filtering to Mumbai and 00-04 gave a margin per order of about -9.41, matching the SQL answer to question 7.


## Answer table (M3)

### Q1

|delivered_orders|
|---|
|316981|

```sql
SELECT count(*) delivered_orders FROM orders_clean;
```

### Q2

|city|net_gmv|
|---|---|
|Bengaluru|32123771.74|
|Mumbai|29164027.49|
|Gurugram|17017372.66|
|Hyderabad|16815852.52|

```sql
SELECT city, round(sum(gmv-refund),2) net_gmv FROM orders_clean WHERE post GROUP BY 1 ORDER BY 2 DESC;
```

### Q3

|night_share|
|---|
|16.89|

```sql
SELECT round(100*avg(night::INT),2) night_share FROM orders_clean WHERE post;
```

### Q4

|night|aov|
|---|---|
|False|575.3|
|True|475.08|

```sql
SELECT night, round(avg(gmv),2) aov FROM orders_clean WHERE post GROUP BY 1;
```

### Q5

|night|on_time|
|---|---|
|False|66.58|
|True|80.31|

```sql
SELECT night, round(100*avg((delivered_minutes<=promised_minutes)::INT),2) on_time FROM orders_clean WHERE post GROUP BY 1;
```

### Q6

|night|cm_per_order|
|---|---|
|False|97.17|
|True|-21.52|

```sql
WITH v AS (SELECT night, sum(net_rev-rider_cost-pack) m, count(*) n FROM orders_clean WHERE post GROUP BY 1)
SELECT night, round((m - CASE WHEN night THEN (SELECT sum(cost) FROM store_nights) ELSE 0 END)/n,2) cm_per_order FROM v;
```

### Q7

|city|night_cm|
|---|---|
|Hyderabad|-52.14|
|Gurugram|-50.65|
|Mumbai|-9.41|
|Bengaluru|-1.77|

```sql
WITH v AS (SELECT city, sum(net_rev-rider_cost-pack) m, count(*) n FROM orders_clean WHERE post AND night GROUP BY 1),
s AS (SELECT city, sum(cost) c FROM store_nights GROUP BY 1)
SELECT city, round((m-c)/n,2) night_cm FROM v JOIN s USING(city) ORDER BY 2;
```

### Q8

|repeat_rate|
|---|
|85.72|

```sql
SELECT round(100*avg((n>=2)::INT),2) repeat_rate FROM (SELECT customer_id,count(*) n FROM orders_clean WHERE post AND night GROUP BY 1);
```

### Q9

|night|refund_rate|
|---|---|
|False|1.81|
|True|2.719|

```sql
SELECT night, round(100*sum(refund)/sum(gmv),3) refund_rate FROM orders_clean WHERE post GROUP BY 1;
```

### Q10

|duplicates_removed|
|---|
|3702|

```sql
SELECT (SELECT count(*) FROM std)-(SELECT count(*) FROM dedup) duplicates_removed;
```

### Q11

|utc_rows|
|---|
|102224|

```sql
SELECT count(*) utc_rows FROM raw WHERE created_at LIKE '%Z';
```

### Q12

|grp|users|night_orders|per_user|lift_pct|
|---|---|---|---|---|
|control|20902|13589|0.6501|0.0|
|free_delivery|21098|15754|0.7467|14.85|

```sql
WITH n AS (SELECT grp,count(*) k FROM orders_clean WHERE post AND night GROUP BY 1),
u AS (SELECT experiment_group grp,count(*) users FROM exp GROUP BY 1)
SELECT grp, users, k night_orders, round(k*1.0/users,4) per_user,
  round(100*((k*1.0/users)/max(CASE WHEN grp='control' THEN k*1.0/users END) OVER ()-1),2) lift_pct
FROM n JOIN u USING(grp) ORDER BY grp;
```

## Experiment table (M4)

|metric|control|free|diff|lo|hi|lift|lift_lo|lift_hi|p|
|---|---|---|---|---|---|---|---|---|---|
|balance: pre orders/user|3.4141|3.4076|-0.0065|-0.0648|0.0517|-0.1918|-1.8972|1.5135|0.8257|
|balance: pre GMV/user|1972.9106|1961.7794|-11.1312|-46.1879|23.9255|-0.5642|-2.336|1.2076|0.5337|
|night conversion|0.2118|0.2153|0.0035|-0.0043|0.0114|1.6675|-2.0651|5.4002|0.3773|
|night orders/user|0.6501|0.7467|0.0966|0.067|0.1262|14.855|9.9865|19.7235|0.0|
|day orders/user|3.4213|3.4539|0.0326|-0.026|0.0912|0.9537|-0.7673|2.6747|0.2752|
|all orders/user|4.0714|4.2006|0.1292|0.0635|0.1949|3.1735|1.5357|4.8113|0.0001|
|night margin/user (variable)|40.2984|27.8211|-12.4774|-14.1554|-10.7993|-30.9625|-34.363|-27.5619|0.0|
|all margin/user (variable)|371.8357|364.3706|-7.465|-13.772|-1.158|-2.0076|-3.687|-0.3283|0.0204|
|all margin/user after refunds|327.6644|318.8917|-8.7727|-15.0165|-2.5289|-2.6773|-4.5577|-0.7969|0.0059|
|night AOV|474.5427|475.5359|0.9932|-4.2066|6.193|0.2093|||0.7081|
|AOV all|558.1477|558.5882|0.4405|-2.1327|3.0137|0.0789|||0.7372|
|night margin/order (variable)|61.9853|37.2584|-24.7269|-25.8681|-23.5857|-39.8916|||0.0|

## Weekly night orders per user

|wk|control|free_delivery|lift_pct|
|---|---|---|---|
|1|0.0794|0.1084|36.5735|
|2|0.0789|0.1003|27.1882|
|3|0.0851|0.0954|12.0466|
|4|0.079|0.0904|14.4234|
|5|0.0801|0.0883|10.1906|
|6|0.0815|0.0917|12.5093|
|7|0.0819|0.088|7.4668|
|8|0.0843|0.0842|-0.0289|

## Margin by hour band and city, since launch (M2)

|hour_band|city|orders|margin_per_order|
|---|---|---|---|
|00-04|Bengaluru|10070|-1.77|
|00-04|Gurugram|5239|-50.65|
|00-04|Hyderabad|5061|-52.14|
|00-04|Mumbai|8973|-9.41|
|04-08|Bengaluru|1432|100.88|
|04-08|Gurugram|789|95.82|
|04-08|Hyderabad|768|99.9|
|04-08|Mumbai|1340|96.56|
|08-12|Bengaluru|8835|97.19|
|08-12|Gurugram|4624|98.52|
|08-12|Hyderabad|4755|96.47|
|08-12|Mumbai|8002|97.8|
|12-16|Bengaluru|10203|99.62|
|12-16|Gurugram|5479|98.96|
|12-16|Hyderabad|5435|98.05|
|12-16|Mumbai|9387|98.52|
|16-20|Bengaluru|14848|96.97|
|16-20|Gurugram|7915|98.29|
|16-20|Hyderabad|7749|97.89|
|16-20|Mumbai|13445|97.32|
|20-24|Bengaluru|13361|94.44|
|20-24|Gurugram|6963|95.43|
|20-24|Hyderabad|6874|95.72|
|20-24|Mumbai|12179|95.52|

<div style="page-break-before: always"></div>

## CFO memo (M6)

**To:** CFO** Night delivery and free night delivery

**Decision:** End free night delivery now. Do not expand night delivery. Keep it on probation at the ₹25 fee in Bengaluru and Mumbai, and fix or pause it in Gurugram and Hyderabad. Review after 4 weeks.

**Evidence** (28 Sep to 22 Nov, delivered orders)
1. Nights lose money: ₹-21.52 contribution per order against ₹97.17 by day, about ₹6.3 lakh lost in 8 weeks. Hyderabad (₹-52.14) and Gurugram (₹-50.65) are worst; Mumbai (₹-9.41) and Bengaluru (₹-1.77) are near break-even.
2. Free delivery did not build a lasting habit: its lift in night orders fell from +37% in week 1 to 0% in week 8. The share of users who tried nights did not move significantly (21.5% vs 21.2%, p = 0.38).
3. At the full ₹25 fee, night margin would be about ₹+11 per order in Bengaluru and ₹+5 in Mumbai, but ₹-37 in Gurugram and ₹-39 in Hyderabad (estimate at current volume).
4. Free delivery costs margin: variable margin per assigned user was ₹7.47 lower over all hours (95% CI ₹1.16 to ₹13.77), and 31% lower at night, despite 14.9% more night orders on average.

**Risks and limits**
- Removing a fee waiver can lower orders below control levels; this test cannot show that. Watch night orders weekly.
- Even at the full fee, night margin was about ₹-8 per order at current volume, so ending the waiver alone does not fix nights.
- Pausing a city saves store cost but may lose some day orders. Night users showed no higher day ordering before launch, but that is not proof of no effect.
- Store cost (₹2,300 per store-night) drives the result. If much of it is not avoidable, closing saves less than shown.
- Only 8 weeks, with no holdout city for night delivery itself.
