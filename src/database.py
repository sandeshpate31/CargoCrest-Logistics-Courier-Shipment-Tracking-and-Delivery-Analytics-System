"""SQLite Database Manager enforcing PRAGMA foreign_keys = ON and safe transactions."""

import sqlite3
from pathlib import Path
from typing import Any, List, Optional, Tuple
from src.models import Shipment, Vehicle


class DatabaseManager:
    """Handles SQLite connection lifecycle, schema setup, and CRUD with commit/rollback."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        if str(self.db_path) != ":memory:":
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._memory_conn: Optional[sqlite3.Connection] = None

    def get_connection(self) -> sqlite3.Connection:
        """Return a configured SQLite connection with foreign keys enabled."""
        if str(self.db_path) == ":memory:":
            if self._memory_conn is None:
                self._memory_conn = sqlite3.connect(":memory:")
                self._memory_conn.row_factory = sqlite3.Row
            self._memory_conn.execute("PRAGMA foreign_keys = ON;")
            return self._memory_conn

        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def initialize_schema(self, schema_path: Path) -> None:
        """Execute schema.sql to create all 3NF tables and constraints."""
        sql_script = Path(schema_path).read_text(encoding="utf-8")
        conn = self.get_connection()
        try:
            with conn:
                conn.executescript(sql_script)
                conn.execute("PRAGMA foreign_keys = ON;")
        except sqlite3.Error as exc:
            conn.rollback()
            raise RuntimeError(f"Schema initialization failed: {exc}") from exc
        finally:
            if str(self.db_path) != ":memory:":
                conn.close()

    def add_vehicle(self, vehicle: Vehicle) -> int:
        """Insert a Bike, Van, or Truck object using parameterised query + transaction."""
        query = """
            INSERT INTO vehicles (
                registration_no, vehicle_type, max_payload_kg,
                fuel_type, home_hub_id, driver_id
            ) VALUES (?, ?, ?, ?, ?, ?)
        """
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(query, vehicle.to_db_tuple())
            conn.commit()
            return int(cursor.lastrowid)
        except sqlite3.Error as exc:
            conn.rollback()
            raise RuntimeError(f"Failed to add vehicle {vehicle.registration_no}: {exc}") from exc
        finally:
            if str(self.db_path) != ":memory:":
                conn.close()

    def list_vehicles(self) -> List[sqlite3.Row]:
        """Retrieve all fleet vehicles joined with hub names."""
        query = """
            SELECT v.vehicle_id, v.registration_no, v.vehicle_type,
                   v.max_payload_kg, v.fuel_type, h.hub_name, d.full_name AS driver_name
            FROM vehicles v
            JOIN hubs h ON v.home_hub_id = h.hub_id
            LEFT JOIN drivers d ON v.driver_id = d.driver_id
            ORDER BY v.vehicle_id
        """
        conn = self.get_connection()
        try:
            return conn.execute(query).fetchall()
        finally:
            if str(self.db_path) != ":memory:":
                conn.close()

    def add_shipment(self, shipment: Shipment) -> int:
        """Create a new shipment record safely with commit/rollback."""
        query = """
            INSERT INTO shipments (
                tracking_number, customer_name, weight_kg, hub_id, route_id,
                vehicle_id, shipment_date, promised_delivery_date,
                actual_delivery_date, status, delay_hours, weather_date
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        params = (
            shipment.tracking_number,
            shipment.customer_name,
            shipment.weight_kg,
            shipment.hub_id,
            shipment.route_id,
            shipment.vehicle_id,
            shipment.shipment_date,
            shipment.promised_delivery_date,
            shipment.actual_delivery_date,
            shipment.status,
            shipment.delay_hours,
            shipment.weather_date,
        )
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(query, params)
            conn.commit()
            return int(cursor.lastrowid)
        except sqlite3.Error as exc:
            conn.rollback()
            raise RuntimeError(
                f"Failed to insert shipment {shipment.tracking_number}: {exc}"
            ) from exc
        finally:
            if str(self.db_path) != ":memory:":
                conn.close()

    def get_shipment_by_tracking(self, tracking_number: str) -> Optional[sqlite3.Row]:
        """Fetch full shipment details by tracking number using parameterised query."""
        query = """
            SELECT s.*, h.hub_name, r.route_code, v.registration_no, v.vehicle_type
            FROM shipments s
            JOIN hubs h ON s.hub_id = h.hub_id
            JOIN routes r ON s.route_id = r.route_id
            JOIN vehicles v ON s.vehicle_id = v.vehicle_id
            WHERE s.tracking_number = ?
        """
        conn = self.get_connection()
        try:
            return conn.execute(query, (tracking_number.strip().upper(),)).fetchone()
        finally:
            if str(self.db_path) != ":memory:":
                conn.close()

    def update_shipment_status(
        self,
        tracking_number: str,
        new_status: str,
        actual_delivery_date: Optional[str] = None,
        delay_hours: float = 0.0,
    ) -> bool:
        """Update shipment status and delay metrics atomically."""
        query = """
            UPDATE shipments
            SET status = ?,
                actual_delivery_date = COALESCE(?, actual_delivery_date),
                delay_hours = ?
            WHERE tracking_number = ?
        """
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                query,
                (
                    new_status.strip().upper(),
                    actual_delivery_date,
                    float(delay_hours),
                    tracking_number.strip().upper(),
                ),
            )
            conn.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as exc:
            conn.rollback()
            raise RuntimeError(f"Failed to update shipment {tracking_number}: {exc}") from exc
        finally:
            if str(self.db_path) != ":memory:":
                conn.close()

    def delete_shipment(self, tracking_number: str) -> bool:
        """Delete a shipment record safely using commit/rollback."""
        query = "DELETE FROM shipments WHERE tracking_number = ?"
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(query, (tracking_number.strip().upper(),))
            conn.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as exc:
            conn.rollback()
            raise RuntimeError(f"Failed to delete shipment {tracking_number}: {exc}") from exc
        finally:
            if str(self.db_path) != ":memory:":
                conn.close()

    def execute_query(self, query: str, params: Tuple[Any, ...] = ()) -> List[sqlite3.Row]:
        """Execute a read-only parameterised SQL query and return rows."""
        conn = self.get_connection()
        try:
            return conn.execute(query, params).fetchall()
        finally:
            if str(self.db_path) != ":memory:":
                conn.close()
