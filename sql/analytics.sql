-- CargoCrest Analytical SQL Queries
-- Covers: Joins, Aggregates, CTE, Window Functions (RANK & Running Total), View, Index & EXPLAIN QUERY PLAN

DROP VIEW IF EXISTS vw_hub_daily_bottlenecks;
CREATE VIEW vw_hub_daily_bottlenecks AS
SELECT
    h.hub_id,
    h.hub_code,
    h.hub_name,
    h.zone,
    h.daily_capacity,
    COUNT(s.shipment_id) AS total_shipments,
    COUNT(DISTINCT s.shipment_date) AS active_days,
    ROUND(CAST(COUNT(s.shipment_id) AS REAL) / NULLIF(COUNT(DISTINCT s.shipment_date), 0), 2) AS avg_shipments_per_day,
    SUM(CASE WHEN s.status IN ('DELAYED', 'LOST') THEN 1 ELSE 0 END) AS bottleneck_shipments,
    ROUND(
        100.0 * SUM(CASE WHEN s.status IN ('DELAYED', 'LOST') THEN 1 ELSE 0 END) / NULLIF(COUNT(s.shipment_id), 0),
        2
    ) AS delay_rate_pct,
    ROUND(AVG(s.delay_hours), 2) AS avg_delay_hours
FROM hubs h
LEFT JOIN shipments s ON h.hub_id = s.hub_id
GROUP BY h.hub_id, h.hub_code, h.hub_name, h.zone, h.daily_capacity;

-- 2. CTE + WINDOW FUNCTIONS (RANK & RUNNING TOTAL)
WITH hub_metrics AS (
    SELECT
        hub_code,
        hub_name,
        zone,
        daily_capacity,
        total_shipments,
        avg_shipments_per_day,
        bottleneck_shipments,
        delay_rate_pct,
        avg_delay_hours
    FROM vw_hub_daily_bottlenecks
)
SELECT
    RANK() OVER (ORDER BY avg_shipments_per_day DESC) AS throughput_rank,
    hub_code,
    hub_name,
    zone,
    total_shipments,
    avg_shipments_per_day,
    daily_capacity,
    delay_rate_pct,
    SUM(total_shipments) OVER (
        ORDER BY avg_shipments_per_day DESC
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS cumulative_network_shipments,
    CASE
        WHEN delay_rate_pct >= 25.0 OR avg_shipments_per_day > daily_capacity THEN 'CRITICAL BOTTLENECK'
        WHEN delay_rate_pct >= 15.0 THEN 'MODERATE BOTTLENECK'
        ELSE 'OPTIMAL'
    END AS bottleneck_status
FROM hub_metrics
ORDER BY throughput_rank;

-- 3. MULTI-TABLE JOIN: WEATHER IMPACT ON DELIVERY DELAYS ACROSS VEHICLE TYPES
SELECT
    w.weather_condition,
    v.vehicle_type,
    COUNT(s.shipment_id) AS shipment_count,
    ROUND(AVG(s.delay_hours), 2) AS avg_delay_hours,
    SUM(CASE WHEN s.status IN ('DELAYED', 'LOST') THEN 1 ELSE 0 END) AS delayed_count
FROM shipments s
JOIN weather_logs w ON s.weather_date = w.weather_date
JOIN vehicles v ON s.vehicle_id = v.vehicle_id
GROUP BY w.weather_condition, v.vehicle_type
ORDER BY avg_delay_hours DESC;

-- 4. COMPOSITE INDEX FOR QUERY PERFORMANCE OPTIMIZATION
CREATE INDEX IF NOT EXISTS idx_shipments_hub_status_date
ON shipments (hub_id, status, shipment_date);
