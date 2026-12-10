USE blinkit_ops;

-- A3: Table counts and order totals
SELECT COUNT(*) AS clusters_count FROM clusters;
SELECT COUNT(*) AS dark_stores_count FROM dark_stores;
SELECT COUNT(*) AS categories_count FROM categories;
SELECT COUNT(*) AS orders_count FROM orders;

SELECT
    SUM(delivery_minutes) AS total_delivery_minutes,
    SUM(order_value_inr) AS total_order_value_inr
FROM orders;

-- A4a: Orphan order check
SELECT COUNT(*) AS orphan_orders
FROM orders o
LEFT JOIN dark_stores ds ON o.store_id = ds.store_id
WHERE ds.store_id IS NULL;

-- A4b: Store order counts using COUNT(orders.order_id)
SELECT
    ds.store_id,
    ds.store_name,
    COUNT(o.order_id) AS order_count
FROM dark_stores ds
LEFT JOIN orders o ON ds.store_id = o.store_id
GROUP BY ds.store_id, ds.store_name
ORDER BY order_count ASC, ds.store_id ASC;

-- A4c: Store order counts using COUNT(*)
SELECT
    ds.store_id,
    ds.store_name,
    COUNT(*) AS row_count
FROM dark_stores ds
LEFT JOIN orders o ON ds.store_id = o.store_id
GROUP BY ds.store_id, ds.store_name
ORDER BY row_count ASC, ds.store_id ASC;

-- A5: Transaction demonstration
START TRANSACTION;
SELECT COUNT(*) AS store16_week8_count
FROM orders
WHERE store_id = 16 AND order_week = 8;

DELETE FROM orders
WHERE store_id = 16 AND order_week = 8;

SELECT COUNT(*) AS total_after_delete
FROM orders;

ROLLBACK;

SELECT COUNT(*) AS total_after_rollback
FROM orders;

-- C1: By city
SELECT
    c.city,
    COUNT(*) AS orders,
    ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1) AS compliance_pct,
    ROUND(AVG(o.delivery_minutes), 2) AS avg_delivery_minutes
FROM orders o
JOIN dark_stores ds ON o.store_id = ds.store_id
JOIN clusters c ON ds.cluster_id = c.cluster_id
GROUP BY c.city
ORDER BY c.city;

-- C2: By hour
SELECT
    o.order_hour,
    COUNT(*) AS orders,
    ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1) AS compliance_pct,
    ROUND(AVG(o.delivery_minutes), 2) AS avg_delivery_minutes
FROM orders o
GROUP BY o.order_hour
ORDER BY o.order_hour ASC;

-- C3: By cluster
SELECT
    c.cluster_name,
    c.city,
    COUNT(*) AS orders,
    ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1) AS compliance_pct,
    ROUND(AVG(o.delivery_minutes), 2) AS avg_delivery_minutes
FROM orders o
JOIN dark_stores ds ON o.store_id = ds.store_id
JOIN clusters c ON ds.cluster_id = c.cluster_id
GROUP BY c.cluster_id, c.cluster_name, c.city
ORDER BY compliance_pct ASC;

-- C4: By category
SELECT
    cat.category_name,
    COUNT(*) AS orders,
    ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1) AS compliance_pct,
    ROUND(AVG(o.delivery_minutes), 2) AS avg_delivery_minutes
FROM orders o
JOIN categories cat ON o.category_id = cat.category_id
GROUP BY cat.category_id, cat.category_name
ORDER BY compliance_pct ASC;

-- C5: The three bottleneck patterns
WITH cell_stats AS (
    SELECT
        c.cluster_name,
        o.day_part,
        COUNT(*) AS orders,
        ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1) AS compliance_pct
    FROM orders o
    JOIN dark_stores ds ON o.store_id = ds.store_id
    JOIN clusters c ON ds.cluster_id = c.cluster_id
    GROUP BY c.cluster_id, c.cluster_name, o.day_part
    HAVING COUNT(*) >= 100
),
ranked_cells AS (
    SELECT
        cluster_name,
        day_part,
        orders,
        compliance_pct,
        RANK() OVER (ORDER BY compliance_pct ASC) AS rnk
    FROM cell_stats
)
SELECT
    cluster_name,
    day_part,
    orders,
    compliance_pct,
    rnk
FROM ranked_cells
WHERE rnk <= 3
ORDER BY rnk ASC;

-- C6: Worst cluster in each city
WITH cluster_comp AS (
    SELECT
        c.city,
        c.cluster_name,
        COUNT(*) AS orders,
        ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1) AS compliance_pct,
        RANK() OVER (PARTITION BY c.city ORDER BY ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1) ASC) AS rnk
    FROM orders o
    JOIN dark_stores ds ON o.store_id = ds.store_id
    JOIN clusters c ON ds.cluster_id = c.cluster_id
    GROUP BY c.city, c.cluster_id, c.cluster_name
)
SELECT
    city,
    cluster_name,
    orders,
    compliance_pct
FROM cluster_comp
WHERE rnk = 1
ORDER BY city;

-- C7: Stores far below the network
WITH store_comp AS (
    SELECT
        ds.store_id,
        ds.store_name,
        COUNT(*) AS orders,
        ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1) AS compliance_pct
    FROM orders o
    JOIN dark_stores ds ON o.store_id = ds.store_id
    GROUP BY ds.store_id, ds.store_name
)
SELECT
    store_id,
    store_name,
    orders,
    compliance_pct
FROM store_comp
WHERE compliance_pct < (
    SELECT ROUND(100.0 * SUM(within_10_min) / COUNT(*), 1) - 20.0
    FROM orders
)
ORDER BY compliance_pct ASC;

-- C8: Weekly trend
SELECT
    c.city,
    o.order_week,
    COUNT(*) AS orders,
    ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1) AS compliance_pct
FROM orders o
JOIN dark_stores ds ON o.store_id = ds.store_id
JOIN clusters c ON ds.cluster_id = c.cluster_id
GROUP BY c.city, o.order_week
ORDER BY c.city ASC, o.order_week ASC;

-- C9: Where the late orders are (top 3 cells)
SELECT
    c.cluster_name,
    o.day_part,
    COUNT(*) AS late_orders,
    SUM(o.order_value_inr) AS late_order_value_inr
FROM orders o
JOIN dark_stores ds ON o.store_id = ds.store_id
JOIN clusters c ON ds.cluster_id = c.cluster_id
WHERE o.delivery_minutes > 10
GROUP BY c.cluster_id, c.cluster_name, o.day_part
ORDER BY late_orders DESC
LIMIT 3;

-- C9b: Total late orders across the network
SELECT COUNT(*) AS total_late_orders
FROM orders
WHERE delivery_minutes > 10;

-- C10a: Column cardinality for selectivity analysis
SELECT
    COUNT(*) AS total_rows,
    COUNT(DISTINCT order_id) AS distinct_order_id,
    COUNT(DISTINCT store_id) AS distinct_store_id,
    COUNT(DISTINCT category_id) AS distinct_category_id,
    COUNT(DISTINCT order_hour) AS distinct_order_hour,
    COUNT(DISTINCT day_part) AS distinct_day_part
FROM orders;

-- C10b: Create composite index and inspect
CREATE INDEX idx_orders_store_hour ON orders (store_id, order_hour);
SHOW INDEX FROM orders WHERE Key_name = 'idx_orders_store_hour';

-- D1-H2: Fresh Produce vs Other categories outside Koramangala-HSR Afternoon
SELECT
    CASE
        WHEN cat.category_name = 'Fresh Produce' THEN 'Fresh Produce'
        ELSE 'All Other Categories'
    END AS category_group,
    COUNT(*) AS orders,
    ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1) AS compliance_pct
FROM orders o
JOIN dark_stores ds ON o.store_id = ds.store_id
JOIN clusters c ON ds.cluster_id = c.cluster_id
JOIN categories cat ON o.category_id = cat.category_id
WHERE NOT (c.cluster_name = 'Koramangala-HSR' AND o.day_part = 'Afternoon')
GROUP BY category_group
ORDER BY category_group DESC;
