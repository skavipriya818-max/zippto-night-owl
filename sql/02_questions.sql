-- Q1
SELECT count(*) delivered_orders FROM orders_clean;
-- Q2
SELECT city, round(sum(gmv-refund),2) net_gmv FROM orders_clean WHERE post GROUP BY 1 ORDER BY 2 DESC;
-- Q3
SELECT round(100*avg(night::INT),2) night_share FROM orders_clean WHERE post;
-- Q4
SELECT night, round(avg(gmv),2) aov FROM orders_clean WHERE post GROUP BY 1;
-- Q5
SELECT night, round(100*avg((delivered_minutes<=promised_minutes)::INT),2) on_time FROM orders_clean WHERE post GROUP BY 1;
-- Q6
WITH v AS (SELECT night, sum(net_rev-rider_cost-pack) m, count(*) n FROM orders_clean WHERE post GROUP BY 1)
SELECT night, round((m - CASE WHEN night THEN (SELECT sum(cost) FROM store_nights) ELSE 0 END)/n,2) cm_per_order FROM v;
-- Q7
WITH v AS (SELECT city, sum(net_rev-rider_cost-pack) m, count(*) n FROM orders_clean WHERE post AND night GROUP BY 1),
s AS (SELECT city, sum(cost) c FROM store_nights GROUP BY 1)
SELECT city, round((m-c)/n,2) night_cm FROM v JOIN s USING(city) ORDER BY 2;
-- Q8
SELECT round(100*avg((n>=2)::INT),2) repeat_rate FROM (SELECT customer_id,count(*) n FROM orders_clean WHERE post AND night GROUP BY 1);
-- Q9
SELECT night, round(100*sum(refund)/sum(gmv),3) refund_rate FROM orders_clean WHERE post GROUP BY 1;
-- Q10
SELECT (SELECT count(*) FROM std)-(SELECT count(*) FROM dedup) duplicates_removed;
-- Q11
SELECT count(*) utc_rows FROM raw WHERE created_at LIKE '%Z';
-- Q12
WITH n AS (SELECT grp,count(*) k FROM orders_clean WHERE post AND night GROUP BY 1),
u AS (SELECT experiment_group grp,count(*) users FROM exp GROUP BY 1)
SELECT grp, users, k night_orders, round(k*1.0/users,4) per_user,
  round(100*((k*1.0/users)/max(CASE WHEN grp='control' THEN k*1.0/users END) OVER ()-1),2) lift_pct
FROM n JOIN u USING(grp) ORDER BY grp;
