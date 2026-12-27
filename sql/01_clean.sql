CREATE OR REPLACE TABLE raw AS SELECT * FROM read_csv('data/orders.csv', types={'created_at':'VARCHAR'});
-- legacy_pos stamps UTC (trailing Z); app stamps IST
CREATE OR REPLACE TABLE std AS SELECT * EXCLUDE(city, created_at),
  CASE lower(trim(city)) WHEN 'bombay' THEN 'Mumbai' WHEN 'mumbai' THEN 'Mumbai'
    WHEN 'blr' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'bengaluru' THEN 'Bengaluru'
    WHEN 'gurgaon' THEN 'Gurugram' WHEN 'gurugram' THEN 'Gurugram'
    WHEN 'hyd' THEN 'Hyderabad' WHEN 'hyderabad' THEN 'Hyderabad' END AS city,
  replace(replace(created_at,'T',' '),'Z','')::TIMESTAMP
    + CASE WHEN source_system='legacy_pos' THEN INTERVAL '330 minutes' ELSE INTERVAL '0 minutes' END AS ts
FROM raw;
CREATE OR REPLACE TABLE dedup AS SELECT * FROM std QUALIFY row_number() OVER (PARTITION BY order_id,status ORDER BY source_system)=1;
CREATE OR REPLACE TABLE refunds AS SELECT regexp_replace(order_id,'-R$','') order_id, -sum(gmv) refund FROM dedup WHERE status='REFUNDED' AND NOT is_test GROUP BY 1;
CREATE OR REPLACE TABLE rider AS SELECT * FROM read_csv('data/cost_rider_by_hour.csv');
CREATE OR REPLACE TABLE exp AS SELECT * FROM read_csv('data/experiment_assignment.csv');
CREATE OR REPLACE TABLE o0 AS SELECT d.*, hour(ts) hr, hour(ts)<4 night, ts>=TIMESTAMP '2026-09-28' post,
  coalesce(r.refund,0) refund, e.experiment_group grp, rider_cost_per_order rider_cost, 7.0::DOUBLE pack,
  (0.22::DOUBLE*(gmv-discount)+delivery_fee)::DOUBLE net_rev
FROM dedup d LEFT JOIN refunds r USING(order_id) LEFT JOIN exp e USING(customer_id)
JOIN rider ON rider.hour=hour(ts) WHERE status='DELIVERED' AND NOT is_test;
-- every night-enabled store x every night since launch, including idle ones
CREATE OR REPLACE TABLE store_nights AS SELECT store_id, city, d::DATE night_date, 2300.0::DOUBLE cost
FROM read_csv('data/stores.csv'), range(TIMESTAMP '2026-09-28', (SELECT max(ts)::DATE FROM o0)+INTERVAL 1 DAY, INTERVAL 1 DAY) t(d) WHERE night_enabled;
CREATE OR REPLACE TABLE orders_clean AS SELECT o.*,
  CASE WHEN night AND post THEN 2300.0::DOUBLE/count(*) OVER (PARTITION BY store_id, ts::DATE, night) ELSE 0::DOUBLE END store_cost
FROM o0 o;
