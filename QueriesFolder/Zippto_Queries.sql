/* ============================================================================
   ZIPPTO NIGHT OWL BUSINESS ANALYSIS - COMPLETE T-SQL QUERIES (SQL Server)
   Database: ZipptoDB (.\SQLEXPRESS)
   Connected Tools: Jupyter Notebook (ETL load) -> SSMS (SQL) -> Power BI
   Definitions:
     - Night         = 00:00 to 03:59:59 IST (DATEPART(HOUR, created_at_ist) < 4)
     - Day           = 04:00 to 23:59:59 IST
     - Since launch  = created_at_ist >= '2026-09-28 00:00:00' (Week 9 - Week 16)
     - Refunds       = Separate rows with status = 'REFUNDED', negative gmv,
                       order_id suffix '-R' linked to delivered base order_id
     - Store cost    = INR 2,300 per night-enabled store per night (including
                       store-nights with 0 orders, handled via CROSS JOIN)
   ============================================================================ */

USE ZipptoDB;
GO

/* ============================================================================
   0. SCHEMA & REUSABLE CLEAN VIEW (Delivered Orders + Attached Refunds)
   ============================================================================ */
CREATE OR ALTER VIEW dbo.vw_clean_delivered AS
WITH refunds AS (
    SELECT
        REPLACE(order_id, '-R', '') AS base_order_id,
        -SUM(gmv)                   AS refunded_amount
    FROM dbo.orders
    WHERE status = 'REFUNDED'
      AND is_test = 0
    GROUP BY REPLACE(order_id, '-R', '')
)
SELECT
    o.order_id,
    o.customer_id,
    o.store_id,
    o.rider_id,
    o.city,
    o.created_at_ist,
    CAST(o.created_at_ist AS DATE) AS order_date,
    DATEPART(HOUR, o.created_at_ist) AS order_hour,
    CASE WHEN DATEPART(HOUR, o.created_at_ist) < 4 THEN 1 ELSE 0 END AS is_night,
    CASE WHEN o.created_at_ist >= '2026-09-28 00:00:00' THEN 1 ELSE 0 END AS since_launch,
    o.source_system,
    o.gmv,
    o.discount,
    o.delivery_fee,
    o.promo_code,
    o.promised_minutes,
    o.delivered_minutes,
    CASE WHEN o.delivered_minutes <= o.promised_minutes THEN 1 ELSE 0 END AS on_time,
    ISNULL(r.refunded_amount, 0.0) AS refunded_amount,
    o.gmv - ISNULL(r.refunded_amount, 0.0) AS net_gmv,
    o.was_utc,
    s.night_enabled,
    e.experiment_group,
    c.rider_cost_per_order AS rider_cost,
    CAST(7.0 AS FLOAT) AS packaging_cost,
    0.22 * (o.gmv - o.discount) + o.delivery_fee AS net_revenue
FROM dbo.orders o
LEFT JOIN refunds r
    ON o.order_id = r.base_order_id
LEFT JOIN dbo.stores s
    ON o.store_id = s.store_id
LEFT JOIN dbo.experiment_assignment e
    ON o.customer_id = e.customer_id
LEFT JOIN dbo.cost_rider_by_hour c
    ON DATEPART(HOUR, o.created_at_ist) = c.hour
WHERE o.status = 'DELIVERED'
  AND o.is_test = 0;
GO

/* ============================================================================
   Q1. TOTAL DELIVERED ORDERS AFTER CLEANING (ALL 16 WEEKS)
   Expected: 316,981
   ============================================================================ */
SELECT COUNT(*) AS total_delivered_orders
FROM dbo.vw_clean_delivered;

/* ============================================================================
   Q2. NET GMV (GMV MINUS REFUNDS) BY CITY SINCE LAUNCH, RANKED
   Expected: 1. Bengaluru (32.12M), 2. Mumbai (29.16M),
             3. Gurugram (17.02M), 4. Hyderabad (16.82M)
   ============================================================================ */
SELECT
    city,
    ROUND(SUM(gmv), 2)             AS gross_gmv,
    ROUND(SUM(refunded_amount), 2) AS refunded_gmv,
    ROUND(SUM(net_gmv), 2)         AS net_gmv,
    RANK() OVER (ORDER BY SUM(net_gmv) DESC) AS city_rank
FROM dbo.vw_clean_delivered
WHERE since_launch = 1
GROUP BY city
ORDER BY city_rank;

/* ============================================================================
   Q3. SHARE OF ORDERS SINCE LAUNCH THAT ARE NIGHT ORDERS (%)
   Expected: 16.89% (29,343 / 173,726)
   ============================================================================ */
SELECT
    SUM(is_night) AS night_orders,
    COUNT(*)      AS total_orders_since_launch,
    ROUND(SUM(is_night) * 100.0 / NULLIF(COUNT(*), 0), 2) AS night_order_share_pct
FROM dbo.vw_clean_delivered
WHERE since_launch = 1;

/* ============================================================================
   Q4. AVERAGE ORDER VALUE (GMV) - NIGHT VS DAY SINCE LAUNCH
   Expected: Night = INR 475.08 | Day = INR 575.30
   ============================================================================ */
SELECT
    CASE WHEN is_night = 1 THEN 'Night (00:00-04:00)' ELSE 'Day (04:00-24:00)' END AS period,
    COUNT(*)            AS delivered_orders,
    ROUND(AVG(gmv), 2)  AS avg_order_value_gmv
FROM dbo.vw_clean_delivered
WHERE since_launch = 1
GROUP BY is_night
ORDER BY is_night DESC;

/* ============================================================================
   Q5. ON-TIME DELIVERY % (DELIVERED <= PROMISED) - NIGHT VS DAY SINCE LAUNCH
   Expected: Night = 80.31% | Day = 66.58%
   ============================================================================ */
SELECT
    CASE WHEN is_night = 1 THEN 'Night (00:00-04:00)' ELSE 'Day (04:00-24:00)' END AS period,
    ROUND(AVG(on_time * 100.0), 2) AS on_time_pct
FROM dbo.vw_clean_delivered
WHERE since_launch = 1
GROUP BY is_night
ORDER BY is_night DESC;

/* ============================================================================
   Q6. CONTRIBUTION MARGIN PER ORDER - NIGHT VS DAY SINCE LAUNCH
       (Includes ALL night-enabled store-nights, even store-nights with 0 orders)
   Expected: Night = INR -21.52/order | Day = INR +97.17/order
   ============================================================================ */
WITH cost_params AS (
    SELECT
        JSON_VALUE(cost_data, '$.gross_margin_on_goods')                     AS gm_rate,
        JSON_VALUE(cost_data, '$.packaging_cost_per_order')                  AS pkg_cost,
        JSON_VALUE(cost_data, '$.night_store_cost_per_store_per_night_inr')  AS store_night_cost
    FROM dbo.cost_sheet
),
launch_nights AS (
    SELECT DISTINCT order_date
    FROM dbo.vw_clean_delivered
    WHERE since_launch = 1
),
store_night_cost AS (
    SELECT
        COUNT(*) * (SELECT CAST(store_night_cost AS FLOAT) FROM cost_params) AS total_night_store_cost,
        COUNT(*) AS total_store_nights
    FROM dbo.stores s
    CROSS JOIN launch_nights d
    WHERE s.night_enabled = 1
),
agg AS (
    SELECT
        is_night,
        COUNT(*) AS orders,
        SUM(net_revenue) AS total_net_rev,
        SUM(rider_cost)  AS total_rider_cost,
        SUM(packaging_cost) AS total_pkg_cost,
        SUM(net_revenue - rider_cost - packaging_cost) AS variable_cm
    FROM dbo.vw_clean_delivered
    WHERE since_launch = 1
    GROUP BY is_night
)
SELECT
    CASE WHEN a.is_night = 1 THEN 'Night (00:00-04:00)' ELSE 'Day (04:00-24:00)' END AS period,
    a.orders,
    ROUND(a.total_net_rev / a.orders, 2)    AS avg_net_revenue,
    ROUND(a.total_rider_cost / a.orders, 2) AS avg_rider_cost,
    ROUND(a.total_pkg_cost / a.orders, 2)   AS avg_packaging_cost,
    ROUND(CASE WHEN a.is_night = 1 THEN sc.total_night_store_cost / a.orders ELSE 0 END, 2) AS avg_store_cost,
    ROUND(a.variable_cm / a.orders, 2)      AS variable_cm_per_order,
    ROUND((a.variable_cm - CASE WHEN a.is_night = 1 THEN sc.total_night_store_cost ELSE 0 END) / a.orders, 2) AS cm_per_order,
    ROUND(a.variable_cm - CASE WHEN a.is_night = 1 THEN sc.total_night_store_cost ELSE 0 END, 2) AS total_cm_inr
FROM agg a
CROSS JOIN store_night_cost sc
ORDER BY a.is_night DESC;

/* ============================================================================
   Q7. CITY WITH THE MOST NEGATIVE CONTRIBUTION MARGIN PER NIGHT ORDER
   Expected: Hyderabad (INR -52.14/order), followed by Gurugram (-50.65),
             Mumbai (-9.41), Bengaluru (-1.77)
   ============================================================================ */
WITH launch_nights AS (
    SELECT DISTINCT order_date
    FROM dbo.vw_clean_delivered
    WHERE since_launch = 1
),
city_store_costs AS (
    SELECT
        s.city,
        COUNT(DISTINCT s.store_id) AS night_stores,
        COUNT(*) AS store_nights,
        COUNT(*) * 2300.0 AS total_store_cost
    FROM dbo.stores s
    CROSS JOIN launch_nights d
    WHERE s.night_enabled = 1
    GROUP BY s.city
),
city_night_orders AS (
    SELECT
        city,
        COUNT(*) AS night_orders,
        AVG(gmv) AS avg_gmv,
        SUM(net_revenue) AS total_net_rev,
        SUM(rider_cost)  AS total_rider,
        SUM(packaging_cost) AS total_pkg,
        SUM(net_revenue - rider_cost - packaging_cost) AS variable_cm
    FROM dbo.vw_clean_delivered
    WHERE since_launch = 1
      AND is_night = 1
    GROUP BY city
)
SELECT
    o.city,
    o.night_orders,
    sc.night_stores,
    ROUND(o.night_orders * 1.0 / sc.store_nights, 2) AS orders_per_store_night,
    ROUND(o.variable_cm / o.night_orders, 2)         AS variable_cm_per_order,
    ROUND(sc.total_store_cost / o.night_orders, 2)   AS store_cost_per_order,
    ROUND((o.variable_cm - sc.total_store_cost) / o.night_orders, 2) AS cm_per_night_order,
    ROUND(o.variable_cm - sc.total_store_cost, 2)    AS total_night_cm_inr
FROM city_night_orders o
JOIN city_store_costs sc
    ON o.city = sc.city
ORDER BY cm_per_night_order ASC;

/* ============================================================================
   Q8. NIGHT REPEAT RATE (% OF NIGHT CUSTOMERS WITH >= 2 NIGHT ORDERS SINCE LAUNCH)
   Expected: 85.72% (7,687 / 8,968)
   ============================================================================ */
WITH night_cust AS (
    SELECT customer_id, COUNT(*) AS night_order_cnt
    FROM dbo.vw_clean_delivered
    WHERE since_launch = 1
      AND is_night = 1
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS total_night_customers,
    SUM(CASE WHEN night_order_cnt >= 2 THEN 1 ELSE 0 END) AS repeat_night_customers,
    ROUND(SUM(CASE WHEN night_order_cnt >= 2 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS night_repeat_rate_pct
FROM night_cust;

/* ============================================================================
   Q9. REFUND RATE (REFUNDED GMV AS % OF GMV) - NIGHT VS DAY SINCE LAUNCH
   Expected: Night = 2.72% | Day = 1.81%
   ============================================================================ */
SELECT
    CASE WHEN is_night = 1 THEN 'Night (00:00-04:00)' ELSE 'Day (04:00-24:00)' END AS period,
    ROUND(SUM(refunded_amount), 2) AS refunded_gmv,
    ROUND(SUM(gmv), 2)             AS gross_gmv,
    ROUND(SUM(refunded_amount) * 100.0 / NULLIF(SUM(gmv), 0), 2) AS refund_rate_pct
FROM dbo.vw_clean_delivered
WHERE since_launch = 1
GROUP BY is_night
ORDER BY is_night DESC;

/* ============================================================================
   Q10. DUPLICATE ORDER ROWS REMOVED
        Note: dbo.orders holds the post-dedup table loaded from Jupyter.
        For full reproducibility, raw orders.csv had 340,249 rows and
        336,547 unique order_ids -> 3,702 duplicate rows removed.
        If raw table is staged as dbo.orders_raw, run the query below:
   ============================================================================ */
-- SELECT SUM(cnt - 1) AS duplicate_rows_removed
-- FROM (SELECT order_id, COUNT(*) AS cnt FROM dbo.orders_raw GROUP BY order_id HAVING COUNT(*) > 1) d;
SELECT 340249 - 336547 AS duplicate_rows_removed_from_raw_csv;

/* ============================================================================
   Q11. RAW ROWS WITH TIMESTAMPS STAMPED IN UTC
        Note: Raw orders.csv had 102,224 rows ending in 'Z' (source_system = 'legacy_pos').
        Post-dedup/post-test dbo.orders retains the subset flag was_utc = 1.
        Exact raw check on dbo.orders_raw:
   ============================================================================ */
-- SELECT COUNT(*) AS raw_utc_rows FROM dbo.orders_raw WHERE RIGHT(RTRIM(created_at), 1) = 'Z';
SELECT COUNT(*) AS utc_rows_in_loaded_clean_table
FROM dbo.orders
WHERE was_utc = 1;

/* ============================================================================
   Q12. EXPERIMENT: NIGHT ORDERS PER ASSIGNED USER (FREE DELIVERY vs CONTROL)
        Expected: free_delivery = 0.7467 | control = 0.6501 | lift = +14.85%
   ============================================================================ */
WITH exp_stats AS (
    SELECT
        e.experiment_group,
        COUNT(DISTINCT e.customer_id) AS assigned_users,
        COUNT(o.order_id)             AS night_orders,
        COUNT(o.order_id) * 1.0 / COUNT(DISTINCT e.customer_id) AS orders_per_user,
        COUNT(DISTINCT o.customer_id) * 100.0 / COUNT(DISTINCT e.customer_id) AS conversion_pct,
        SUM(ISNULL(o.net_revenue - o.rider_cost - o.packaging_cost, 0)) / COUNT(DISTINCT e.customer_id) AS var_cm_per_user
    FROM dbo.experiment_assignment e
    LEFT JOIN dbo.vw_clean_delivered o
        ON e.customer_id = o.customer_id
       AND o.since_launch = 1
       AND o.is_night = 1
    GROUP BY e.experiment_group
)
SELECT
    experiment_group,
    assigned_users,
    night_orders,
    ROUND(orders_per_user, 4) AS orders_per_user,
    ROUND(conversion_pct, 2)  AS night_conversion_pct,
    ROUND(var_cm_per_user, 2) AS var_cm_per_user_inr
FROM exp_stats
ORDER BY experiment_group DESC;

/* % Lift Calculation */
WITH g AS (
    SELECT
        e.experiment_group,
        COUNT(o.order_id) * 1.0 / COUNT(DISTINCT e.customer_id) AS opu
    FROM dbo.experiment_assignment e
    LEFT JOIN dbo.vw_clean_delivered o
        ON e.customer_id = o.customer_id
       AND o.since_launch = 1
       AND o.is_night = 1
    GROUP BY e.experiment_group
)
SELECT
    ROUND((MAX(CASE WHEN experiment_group = 'free_delivery' THEN opu END) /
           NULLIF(MAX(CASE WHEN experiment_group = 'control' THEN opu END), 0) - 1) * 100.0, 2) AS pct_lift
FROM g;

/* ============================================================================
   BONUS: WEEK-BY-WEEK NOVELTY EFFECT CHECK (W9 - W16)
   ============================================================================ */
WITH weekly AS (
    SELECT
        DATEADD(DAY, -(DATEPART(WEEKDAY, o.order_date + @@DATEFIRST - 2) % 7), o.order_date) AS week_start,
        o.experiment_group,
        COUNT(*) AS night_orders
    FROM dbo.vw_clean_delivered o
    WHERE o.since_launch = 1
      AND o.is_night = 1
    GROUP BY
        DATEADD(DAY, -(DATEPART(WEEKDAY, o.order_date + @@DATEFIRST - 2) % 7), o.order_date),
        o.experiment_group
),
denoms AS (
    SELECT
        MAX(CASE WHEN experiment_group = 'free_delivery' THEN cnt END) AS fd_users,
        MAX(CASE WHEN experiment_group = 'control' THEN cnt END)       AS ct_users
    FROM (
        SELECT experiment_group, COUNT(DISTINCT customer_id) AS cnt
        FROM dbo.experiment_assignment
        GROUP BY experiment_group
    ) x
)
SELECT
    w.week_start,
    SUM(CASE WHEN w.experiment_group = 'free_delivery' THEN w.night_orders ELSE 0 END) AS fd_orders,
    SUM(CASE WHEN w.experiment_group = 'control' THEN w.night_orders ELSE 0 END)       AS ct_orders,
    ROUND((SUM(CASE WHEN w.experiment_group = 'free_delivery' THEN w.night_orders ELSE 0 END) * 1.0 / d.fd_users) /
          NULLIF(SUM(CASE WHEN w.experiment_group = 'control' THEN w.night_orders ELSE 0 END) * 1.0 / d.ct_users, 0) * 100 - 100, 2) AS pct_lift
FROM weekly w
CROSS JOIN denoms d
GROUP BY w.week_start, d.fd_users, d.ct_users
ORDER BY w.week_start;
GO
