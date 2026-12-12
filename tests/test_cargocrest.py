"""Pytest test suite using in-memory SQLite (:memory:) fixtures for CargoCrest."""

from pathlib import Path
import pandas as pd
import pytest

from src.analytics import CargoAnalytics
from src.config import Config
from src.database import DatabaseManager
from src.etl import clean_shipments_dataframe, run_etl
from src.logger import get_logger
from src.models import Bike, Shipment, Truck, Van, create_vehicle_instance
from src.seed import generate_raw_shipments_csv, seed_master_tables


@pytest.fixture
def memory_db() -> DatabaseManager:
    """Provide a fresh in-memory SQLite database initialized with 3NF schema & master data."""
    db = DatabaseManager(Path(":memory:"))
    db.initialize_schema(Config.SCHEMA_PATH)
    seed_master_tables(db)
    return db


def test_foreign_key_enforcement(memory_db: DatabaseManager) -> None:
    """Verify PRAGMA foreign_keys = ON blocks shipments referencing a non-existent hub_id."""
    bad_shipment = Shipment(
        tracking_number="CC-TEST-BADFK",
        customer_name="Test User",
        weight_kg=2.5,
        hub_id=9999,
        route_id=1,
        vehicle_id=1,
        shipment_date="2026-11-10",
        promised_delivery_date="2026-11-12",
    )
    with pytest.raises(RuntimeError, match="FOREIGN KEY constraint failed"):
        memory_db.add_shipment(bad_shipment)


def test_vehicle_inheritance_and_polymorphism(memory_db: DatabaseManager) -> None:
    """Verify Bike, Van, and Truck inheritance, validation rules, and polymorphic pricing."""
    bike = Bike("DL01BK01", home_hub_id=1)
    van = Van("DL01VN01", home_hub_id=2)
    truck = Truck("DL01TR01", home_hub_id=3)

    assert isinstance(bike, Bike)
    assert bike.can_carry(10.0) is True
    assert bike.can_carry(40.0) is False
    assert truck.can_carry(3000.0) is True

    assert bike.estimate_delivery_cost(20, 15) < van.estimate_delivery_cost(20, 15)
    assert van.estimate_delivery_cost(20, 15) < truck.estimate_delivery_cost(20, 15)

    vid = memory_db.add_vehicle(create_vehicle_instance("BIKE", "DL01BK99", 1, "ELECTRIC", 20.0))
    assert vid > 0

    with pytest.raises(ValueError):
        Bike("DL01ERR", home_hub_id=1, max_payload_kg=100.0)


def test_shipment_crud_lifecycle(memory_db: DatabaseManager) -> None:
    """Verify Create, Read, Update, and Delete shipment operations with commit/rollback."""
    shipment = Shipment(
        tracking_number="CC-TEST-1001",
        customer_name="Aarav Sharma",
        weight_kg=4.2,
        hub_id=1,
        route_id=1,
        vehicle_id=1,
        shipment_date="2026-11-15",
        promised_delivery_date="2026-11-17",
        status="PENDING",
    )
    created_id = memory_db.add_shipment(shipment)
    assert created_id > 0

    fetched = memory_db.get_shipment_by_tracking("CC-TEST-1001")
    assert fetched is not None
    assert fetched["customer_name"] == "Aarav Sharma"

    updated = memory_db.update_shipment_status("CC-TEST-1001", "DELIVERED", "2026-11-17", 0.0)
    assert updated is True
    assert memory_db.get_shipment_by_tracking("CC-TEST-1001")["status"] == "DELIVERED"

    deleted = memory_db.delete_shipment("CC-TEST-1001")
    assert deleted is True
    assert memory_db.get_shipment_by_tracking("CC-TEST-1001") is None


def test_pandas_cleaning_and_idempotent_etl(tmp_path: Path) -> None:
    """Verify Pandas deduplication/cleaning and zero duplicate rows after running ETL twice."""
    test_db_path = tmp_path / "test_cargo.db"
    test_csv_path = tmp_path / "raw_test.csv"

    db = DatabaseManager(test_db_path)
    db.initialize_schema(Config.SCHEMA_PATH)
    seed_master_tables(db)
    generate_raw_shipments_csv(test_csv_path, num_clean_records=1050)

    logger = get_logger("test_etl", tmp_path / "logs")
    raw_df = pd.read_csv(test_csv_path)
    clean_df, stats = clean_shipments_dataframe(raw_df, logger)
    assert stats["duplicates_removed"] == 50
    assert len(clean_df) >= 1000

    first_run = run_etl(db_path=test_db_path, raw_csv=test_csv_path)
    second_run = run_etl(db_path=test_db_path, raw_csv=test_csv_path)
    assert first_run["db_shipment_count"] == second_run["db_shipment_count"]
    assert second_run["db_shipment_count"] >= 1000

    analytics = CargoAnalytics(db)
    comp = analytics.crosscheck_sql_vs_pandas()
    assert bool(comp["exact_match"].all()) is True

    plans = analytics.compare_explain_query_plan()
    assert "INDEX" in " ".join(plans["after_index"]).upper()
