"""Seed generator creating 10 Delhi hubs, fleet, routes, and 1,150+ synthetic shipments."""

import random
from datetime import datetime, timedelta
from pathlib import Path
import pandas as pd

try:
    from faker import Faker
    _FAKER = Faker("en_IN")
except ImportError:
    _FAKER = None

from src.config import Config
from src.database import DatabaseManager
from src.logger import get_logger
from src.models import Bike, Truck, Van

FIRST_NAMES = [
    "Aarav", "Vivaan", "Aditya", "Vihaan", "Arjun", "Sai", "Reyansh", "Ayaan",
    "Krishna", "Ishaan", "Ananya", "Diya", "Saanvi", "Aadhya", "Kiara", "Myra",
    "Rohan", "Neha", "Priya", "Vikram", "Karan", "Pooja", "Sneha", "Rahul",
]
LAST_NAMES = [
    "Sharma", "Verma", "Gupta", "Singh", "Patel", "Mehta", "Malhotra", "Kapoor",
    "Joshi", "Nair", "Yadav", "Kulkarni", "Bansal", "Agarwal", "Chauhan", "Saxena",
]


def _synthetic_name() -> str:
    if _FAKER is not None:
        return _FAKER.name()
    return f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"


DELHI_HUBS = [
    ("DEL-OKH", "Okhla Industrial Hub", "South", 85, "110020"),
    ("DEL-DWK", "Dwarka Sector 21 Hub", "West", 80, "110075"),
    ("DEL-ROH", "Rohini Sector 18 Hub", "North", 75, "110089"),
    ("DEL-NEP", "Nehru Place Express Hub", "South", 70, "110019"),
    ("DEL-KRN", "Karol Bagh Central Hub", "Central", 65, "110005"),
    ("DEL-LPN", "Laxmi Nagar East Hub", "East", 60, "110092"),
    ("DEL-IGI", "IGI Airport Cargo Hub", "West", 95, "110037"),
    ("DEL-AZD", "Azadpur Mandi Freight Hub", "North", 80, "110033"),
    ("DEL-SHD", "Shahdara Terminal Hub", "East", 55, "110032"),
    ("DEL-VSK", "Vasant Kunj Distribution Hub", "South", 65, "110070"),
]


def seed_master_tables(db: DatabaseManager) -> None:
    """Populate 10 Delhi hubs, 20 drivers, 20 inherited vehicles, and 18 routes."""
    conn = db.get_connection()
    try:
        with conn:
            conn.executemany(
                """
                INSERT OR IGNORE INTO hubs (hub_code, hub_name, zone, daily_capacity, pincode)
                VALUES (?, ?, ?, ?, ?)
                """,
                DELHI_HUBS,
            )

            hub_rows = conn.execute("SELECT hub_id, hub_code FROM hubs ORDER BY hub_id").fetchall()
            hub_ids = [r["hub_id"] for r in hub_rows]

            random.seed(42)
            if _FAKER is not None:
                _FAKER.seed_instance(42)
            drivers_data = []
            for idx in range(1, 21):
                drivers_data.append(
                    (
                        f"DL-04202{idx:06d}",
                        _synthetic_name(),
                        f"+9198{random.randint(10000000, 99999999)}",
                        hub_ids[(idx - 1) % len(hub_ids)],
                        "ACTIVE",
                    )
                )
            conn.executemany(
                """
                INSERT OR IGNORE INTO drivers
                (license_number, full_name, phone, assigned_hub_id, status)
                VALUES (?, ?, ?, ?, ?)
                """,
                drivers_data,
            )

            driver_rows = conn.execute(
                "SELECT driver_id FROM drivers ORDER BY driver_id"
            ).fetchall()
            driver_ids = [r["driver_id"] for r in driver_rows]

            vehicles = []
            for i in range(20):
                hub_id = hub_ids[i % len(hub_ids)]
                drv_id = driver_ids[i]
                reg_no = f"DL01C{1000 + i}"
                if i % 3 == 0:
                    vehicles.append(Bike(reg_no, hub_id, "PETROL", 25.0, drv_id))
                elif i % 3 == 1:
                    vehicles.append(Van(reg_no, hub_id, "CNG", 850.0, drv_id))
                else:
                    vehicles.append(Truck(reg_no, hub_id, "DIESEL", 5000.0, drv_id))

            conn.executemany(
                """
                INSERT OR IGNORE INTO vehicles
                (registration_no, vehicle_type, max_payload_kg, fuel_type, home_hub_id, driver_id)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                [v.to_db_tuple() for v in vehicles],
            )

            routes_data = []
            route_idx = 1
            for i in range(len(hub_ids)):
                for offset in (1, 3):
                    dest_idx = (i + offset) % len(hub_ids)
                    if i != dest_idx and route_idx <= 18:
                        dist = round(random.uniform(8.5, 42.0), 1)
                        est_hrs = round(dist / random.uniform(18.0, 28.0), 2)
                        routes_data.append(
                            (
                                f"RT-DEL-{route_idx:02d}",
                                hub_ids[i],
                                hub_ids[dest_idx],
                                dist,
                                est_hrs,
                            )
                        )
                        route_idx += 1

            conn.executemany(
                """
                INSERT OR IGNORE INTO routes
                (route_code, origin_hub_id, destination_hub_id, distance_km, estimated_hours)
                VALUES (?, ?, ?, ?, ?)
                """,
                routes_data,
            )
    finally:
        if str(db.db_path) != ":memory:":
            conn.close()


def generate_raw_shipments_csv(output_csv: Path, num_clean_records: int = 1150) -> Path:
    """
    Generate synthetic daily shipment logs (1,150 unique + 50 intentional duplicates &
    dirty hub names / missing delivery dates) to demonstrate Pandas ETL data cleaning.
    """
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    random.seed(101)
    if _FAKER is not None:
        _FAKER.seed_instance(101)

    base_date = datetime(2026, 11, 1)
    hub_names = [h[1] for h in DELHI_HUBS]
    dirty_hub_aliases = {
        "Okhla Industrial Hub": ["okhla industrial hub ", "OKHLA HUB", "Okhla Industrial Hub"],
        "IGI Airport Cargo Hub": [
            "igi airport cargo hub", "IGI Cargo Hub  ", "IGI Airport Cargo Hub"
        ],
        "Dwarka Sector 21 Hub": [
            "dwarka sec 21 hub", "DWARKA SECTOR 21 HUB", "Dwarka Sector 21 Hub"
        ],
    }

    records = []
    for i in range(1, num_clean_records + 1):
        trk = f"CC-DEL-{20260000 + i}"
        hub_weights = [22, 11, 10, 9, 8, 7, 16, 7, 5, 5]
        canonical_hub = random.choices(hub_names, weights=hub_weights, k=1)[0]
        if canonical_hub in dirty_hub_aliases and random.random() < 0.25:
            hub_val = random.choice(dirty_hub_aliases[canonical_hub])
        else:
            hub_val = canonical_hub

        route_id = random.randint(1, 18)
        vehicle_id = random.randint(1, 20)
        ship_dt = base_date + timedelta(days=random.randint(0, 29))
        promised_dt = ship_dt + timedelta(days=random.choice([1, 2]))

        is_bottleneck_hub = canonical_hub in ("Okhla Industrial Hub", "IGI Airport Cargo Hub")
        delay_prob = 0.30 if is_bottleneck_hub else 0.12
        roll = random.random()

        if roll < 0.02:
            status = "LOST"
            actual_dt_str = ""
            delay_hrs = round(random.uniform(24.0, 72.0), 1)
        elif roll < 0.02 + delay_prob:
            status = "DELAYED"
            delay_days = random.choice([1, 2])
            actual_dt_str = (promised_dt + timedelta(days=delay_days)).strftime("%Y-%m-%d")
            delay_hrs = round(delay_days * 24.0 + random.uniform(1.0, 8.0), 1)
        elif roll < 0.90:
            status = "DELIVERED"
            actual_dt_str = "" if random.random() < 0.05 else promised_dt.strftime("%Y-%m-%d")
            delay_hrs = 0.0
        else:
            status = "IN_TRANSIT"
            actual_dt_str = ""
            delay_hrs = 0.0

        weight_kg = round(random.uniform(0.5, 45.0), 2)
        if random.random() < 0.01:
            weight_kg = -5.0

        records.append(
            {
                "tracking_number": trk,
                "customer_name": _synthetic_name(),
                "weight_kg": weight_kg,
                "hub_name": hub_val,
                "route_id": route_id,
                "vehicle_id": vehicle_id,
                "shipment_date": ship_dt.strftime("%Y-%m-%d"),
                "promised_delivery_date": promised_dt.strftime("%Y-%m-%d"),
                "actual_delivery_date": actual_dt_str,
                "status": status,
                "delay_hours": delay_hrs,
            }
        )

    duplicates = random.sample(records, 50)
    records.extend(duplicates)
    random.shuffle(records)

    df = pd.DataFrame(records)
    df.to_csv(output_csv, index=False)
    return output_csv


def run_seed() -> None:
    """Initialize database schema, seed master tables, and generate raw shipment CSV."""
    logger = get_logger("seed", Config.LOG_DIR)
    logger.info("Initializing CargoCrest SQLite database at %s", Config.DB_PATH)
    db = DatabaseManager(Config.DB_PATH)
    db.initialize_schema(Config.SCHEMA_PATH)
    seed_master_tables(db)
    csv_path = generate_raw_shipments_csv(Config.RAW_SHIPMENTS_CSV, num_clean_records=1150)
    logger.info("Master tables seeded and raw CSV generated at %s", csv_path)


if __name__ == "__main__":
    run_seed()
