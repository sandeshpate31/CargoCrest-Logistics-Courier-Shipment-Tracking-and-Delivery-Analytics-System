"""SQL & Pandas Analytics Module answering CargoCrest's core business question."""

import sqlite3
from pathlib import Path
from typing import Any, Dict, List
import pandas as pd

from src.config import Config
from src.database import DatabaseManager


class CargoAnalytics:
    """Runs SQL views, CTE/window queries, index EXPLAIN comparisons, and Pandas cross-checks."""

    def __init__(self, db: DatabaseManager) -> None:
        self.db = db

    def setup_views_and_indexes(self, analytics_sql_path: Path = Config.ANALYTICS_SQL_PATH) -> None:
        """Create analytical views defined in analytics.sql."""
        sql_text = Path(analytics_sql_path).read_text(encoding="utf-8")
        view_sql = sql_text.split("-- 2. CTE + WINDOW FUNCTIONS")[0]
        conn = self.db.get_connection()
        try:
            with conn:
                conn.execute("DROP VIEW IF EXISTS vw_hub_daily_bottlenecks;")
                conn.executescript(view_sql)
        finally:
            if str(self.db.db_path) != ":memory:":
                conn.close()

    def get_hub_throughput_and_bottlenecks(self) -> List[sqlite3.Row]:
        """Execute CTE + Window Function (RANK & Running Total) over the SQL View."""
        self.setup_views_and_indexes()
        query = """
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
                WHEN delay_rate_pct >= 25.0 OR avg_shipments_per_day > daily_capacity
                    THEN 'CRITICAL BOTTLENECK'
                WHEN delay_rate_pct >= 15.0 THEN 'MODERATE BOTTLENECK'
                ELSE 'OPTIMAL'
            END AS bottleneck_status
        FROM hub_metrics
        ORDER BY throughput_rank;
        """
        return self.db.execute_query(query)

    def get_weather_delay_impact(self) -> List[sqlite3.Row]:
        """Multi-table JOIN evaluating weather conditions vs vehicle delay hours."""
        query = """
        SELECT
            w.weather_condition,
            v.vehicle_type,
            COUNT(s.shipment_id) AS shipment_count,
            ROUND(AVG(s.delay_hours), 2) AS avg_delay_hours,
            SUM(CASE WHEN s.status IN ('DELAYED', 'LOST') THEN 1 ELSE 0 END) AS delayed_or_lost
        FROM shipments s
        JOIN weather_logs w ON s.weather_date = w.weather_date
        JOIN vehicles v ON s.vehicle_id = v.vehicle_id
        GROUP BY w.weather_condition, v.vehicle_type
        ORDER BY avg_delay_hours DESC;
        """
        return self.db.execute_query(query)

    def compare_explain_query_plan(self) -> Dict[str, Any]:
        """Compare SQLite EXPLAIN QUERY PLAN before and after creating composite index."""
        benchmark_query = """
        SELECT tracking_number, shipment_date, delay_hours
        FROM shipments
        WHERE hub_id = 1 AND status = 'DELAYED' AND shipment_date >= '2026-11-01';
        """
        conn = self.db.get_connection()
        try:
            conn.execute("DROP INDEX IF EXISTS idx_shipments_hub_status_date;")
            before_rows = conn.execute(f"EXPLAIN QUERY PLAN {benchmark_query}").fetchall()
            before_plan = [dict(r)["detail"] for r in before_rows]

            conn.execute(
                """
                CREATE INDEX idx_shipments_hub_status_date
                ON shipments (hub_id, status, shipment_date);
                """
            )
            after_rows = conn.execute(f"EXPLAIN QUERY PLAN {benchmark_query}").fetchall()
            after_plan = [dict(r)["detail"] for r in after_rows]
            return {"before_index": before_plan, "after_index": after_plan}
        finally:
            if str(self.db.db_path) != ":memory:":
                conn.close()

    def crosscheck_sql_vs_pandas(self) -> pd.DataFrame:
        """Cross-verify SQL View results against independent Pandas groupby calculations."""
        sql_rows = self.get_hub_throughput_and_bottlenecks()
        sql_df = pd.DataFrame([dict(r) for r in sql_rows])

        conn = self.db.get_connection()
        try:
            raw_shipments = pd.read_sql_query(
                """
                SELECT s.tracking_number, s.shipment_date, s.status, h.hub_code
                FROM shipments s
                JOIN hubs h ON s.hub_id = h.hub_id
                """,
                conn,
            )
        finally:
            if str(self.db.db_path) != ":memory:":
                conn.close()

        pandas_df = (
            raw_shipments.groupby("hub_code", as_index=False)
            .agg(
                pandas_total=("tracking_number", "count"),
                pandas_days=("shipment_date", "nunique"),
            )
        )
        pandas_df["pandas_avg_per_day"] = (
            pandas_df["pandas_total"] / pandas_df["pandas_days"]
        ).round(2)

        comparison = pd.merge(
            sql_df[
                [
                    "hub_code",
                    "hub_name",
                    "total_shipments",
                    "avg_shipments_per_day",
                    "delay_rate_pct",
                    "bottleneck_status",
                ]
            ],
            pandas_df[["hub_code", "pandas_total", "pandas_avg_per_day"]],
            on="hub_code",
        )
        comparison["exact_match"] = (
            comparison["total_shipments"] == comparison["pandas_total"]
        ) & (comparison["avg_shipments_per_day"] == comparison["pandas_avg_per_day"])
        return comparison
