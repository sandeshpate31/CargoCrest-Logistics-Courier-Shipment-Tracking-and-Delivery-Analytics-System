"""Re-runnable ETL Pipeline: Open-Meteo Weather API + Pandas Cleaning + Idempotent SQLite Load."""

from pathlib import Path
from typing import Dict, Tuple
import pandas as pd

try:
    import requests
except ImportError:
    requests = None

from src.config import Config
from src.database import DatabaseManager
from src.logger import get_logger

HUB_NAME_STANDARDIZATION: Dict[str, str] = {
    "okhla industrial hub": "Okhla Industrial Hub",
    "okhla hub": "Okhla Industrial Hub",
    "igi airport cargo hub": "IGI Airport Cargo Hub",
    "igi cargo hub": "IGI Airport Cargo Hub",
    "dwarka sector 21 hub": "Dwarka Sector 21 Hub",
    "dwarka sec 21 hub": "Dwarka Sector 21 Hub",
    "rohini sector 18 hub": "Rohini Sector 18 Hub",
    "nehru place express hub": "Nehru Place Express Hub",
    "karol bagh central hub": "Karol Bagh Central Hub",
    "laxmi nagar east hub": "Laxmi Nagar East Hub",
    "azadpur mandi freight hub": "Azadpur Mandi Freight Hub",
    "shahdara terminal hub": "Shahdara Terminal Hub",
    "vasant kunj distribution hub": "Vasant Kunj Distribution Hub",
}


def fetch_delhi_weather(start_date: str, end_date: str, logger) -> pd.DataFrame:
    """
    Extract daily weather metrics for Delhi from the Open-Meteo API.
    Falls back cleanly to deterministic Delhi November weather data if offline.
    """
    params = {
        "latitude": Config.DELHI_LAT,
        "longitude": Config.DELHI_LON,
        "daily": "temperature_2m_max,precipitation_sum,windspeed_10m_max",
        "timezone": "Asia/Kolkata",
        "start_date": start_date,
        "end_date": end_date,
    }
    try:
        if requests is None:
            raise RuntimeError("requests library not installed")
        response = requests.get(Config.OPEN_METEO_URL, params=params, timeout=5)
        response.raise_for_status()
        payload = response.json().get("daily", {})
        weather_df = pd.DataFrame(
            {
                "weather_date": payload["time"],
                "city": "Delhi",
                "temp_max_c": payload["temperature_2m_max"],
                "precipitation_mm": payload["precipitation_sum"],
                "wind_speed_kmh": payload["windspeed_10m_max"],
            }
        )
        logger.info("Fetched %d weather rows from Open-Meteo API.", len(weather_df))
    except Exception as exc:
        if not Config.USE_OFFLINE_WEATHER_FALLBACK:
            raise
        logger.warning("Open-Meteo API unreachable (%s); using deterministic Delhi fallback.", exc)
        dates = pd.date_range(start=start_date, end=end_date, freq="D")
        rows = []
        for idx, dt in enumerate(dates):
            precip = 14.5 if idx % 7 == 0 else (3.2 if idx % 5 == 0 else 0.0)
            wind = 24.0 if idx % 7 == 0 else 11.5
            temp = round(27.5 - (idx * 0.12), 1)
            rows.append(
                {
                    "weather_date": dt.strftime("%Y-%m-%d"),
                    "city": "Delhi",
                    "temp_max_c": temp,
                    "precipitation_mm": precip,
                    "wind_speed_kmh": wind,
                }
            )
        weather_df = pd.DataFrame(rows)

    def classify_weather(row: pd.Series) -> str:
        if row["precipitation_mm"] >= 10.0:
            return "HEAVY_RAIN"
        if row["precipitation_mm"] > 0.5:
            return "RAIN"
        if row["wind_speed_kmh"] > 20.0:
            return "CLOUDY"
        return "CLEAR"

    weather_df["weather_condition"] = weather_df.apply(classify_weather, axis=1)
    return weather_df


def clean_shipments_dataframe(raw_df: pd.DataFrame, logger) -> Tuple[pd.DataFrame, Dict[str, int]]:
    """
    Clean raw shipment records with documented Pandas rules:
    1. Drop duplicate tracking numbers (keep first).
    2. Normalize inconsistent hub names (strip, lowercase lookup).
    3. Filter invalid non-positive weights (weight_kg <= 0).
    4. Parse dates and impute missing actual_delivery_date for DELIVERED records.
    5. Engineer new columns: turnaround_days, is_bottleneck_delay, weight_tier.
    """
    stats: Dict[str, int] = {"raw_rows": len(raw_df)}
    df = raw_df.copy()

    df["tracking_number"] = df["tracking_number"].astype(str).str.strip().str.upper()
    before_dedup = len(df)
    df = df.drop_duplicates(subset=["tracking_number"], keep="first")
    stats["duplicates_removed"] = before_dedup - len(df)

    df["hub_name_clean"] = (
        df["hub_name"]
        .astype(str)
        .str.strip()
        .str.lower()
        .map(HUB_NAME_STANDARDIZATION)
    )
    before_hub_drop = len(df)
    df = df.dropna(subset=["hub_name_clean"]).copy()
    df["hub_name"] = df["hub_name_clean"]
    df = df.drop(columns=["hub_name_clean"])
    stats["invalid_hubs_removed"] = before_hub_drop - len(df)

    before_wt_drop = len(df)
    df = df[df["weight_kg"] > 0].copy()
    stats["invalid_weights_removed"] = before_wt_drop - len(df)

    df["shipment_date_dt"] = pd.to_datetime(df["shipment_date"], errors="coerce")
    df["promised_date_dt"] = pd.to_datetime(df["promised_delivery_date"], errors="coerce")
    df["actual_date_dt"] = pd.to_datetime(df["actual_delivery_date"], errors="coerce")

    missing_delivered_mask = (df["status"] == "DELIVERED") & (df["actual_date_dt"].isna())
    stats["missing_delivery_dates_imputed"] = int(missing_delivered_mask.sum())
    df.loc[missing_delivered_mask, "actual_date_dt"] = df.loc[
        missing_delivered_mask, "promised_date_dt"
    ]

    df["turnaround_days"] = (
        (df["actual_date_dt"] - df["shipment_date_dt"]).dt.days.fillna(-1).astype(int)
    )
    df["is_bottleneck_delay"] = df["status"].isin(["DELAYED", "LOST"]).astype(int)
    df["weight_tier"] = pd.cut(
        df["weight_kg"],
        bins=[0, 5.0, 20.0, 10000.0],
        labels=["LIGHT_PARCEL", "MEDIUM_PARCEL", "HEAVY_FREIGHT"],
    ).astype(str)

    df["shipment_date"] = df["shipment_date_dt"].dt.strftime("%Y-%m-%d")
    df["promised_delivery_date"] = df["promised_date_dt"].dt.strftime("%Y-%m-%d")
    df["actual_delivery_date"] = df["actual_date_dt"].dt.strftime("%Y-%m-%d").replace("NaT", None)

    df = df.drop(columns=["shipment_date_dt", "promised_date_dt", "actual_date_dt"])
    stats["clean_rows"] = len(df)
    logger.info("Pandas cleaning summary: %s", stats)
    return df, stats


def run_etl(
    db_path: Path = Config.DB_PATH, raw_csv: Path = Config.RAW_SHIPMENTS_CSV
) -> Dict[str, int]:
    """Execute full idempotent ETL pipeline and return row count diagnostics."""
    logger = get_logger("etl", Config.LOG_DIR)
    logger.info("Starting re-runnable ETL pipeline...")

    db = DatabaseManager(db_path)
    db.initialize_schema(Config.SCHEMA_PATH)

    if not raw_csv.exists():
        from src.seed import generate_raw_shipments_csv, seed_master_tables

        seed_master_tables(db)
        generate_raw_shipments_csv(raw_csv)

    raw_df = pd.read_csv(raw_csv)
    clean_df, stats = clean_shipments_dataframe(raw_df, logger)

    Config.CLEAN_SHIPMENTS_CSV.parent.mkdir(parents=True, exist_ok=True)
    clean_df.to_csv(Config.CLEAN_SHIPMENTS_CSV, index=False)

    start_date = str(clean_df["shipment_date"].min())
    end_date = str(clean_df["shipment_date"].max())
    weather_df = fetch_delhi_weather(start_date, end_date, logger)

    merged_df = pd.merge(
        clean_df,
        weather_df[["weather_date", "weather_condition", "precipitation_mm"]],
        left_on="shipment_date",
        right_on="weather_date",
        how="left",
    )
    hub_summary = (
        merged_df.groupby("hub_name", as_index=False)
        .agg(
            total_shipments=("tracking_number", "count"),
            active_days=("shipment_date", "nunique"),
            bottleneck_count=("is_bottleneck_delay", "sum"),
            avg_delay_hours=("delay_hours", "mean"),
        )
    )
    hub_summary["avg_shipments_per_day"] = (
        hub_summary["total_shipments"] / hub_summary["active_days"]
    ).round(2)
    logger.info(
        "Top hub via Pandas groupby: %s",
        hub_summary.sort_values("avg_shipments_per_day", ascending=False).iloc[0].to_dict(),
    )

    conn = db.get_connection()
    try:
        with conn:
            weather_tuples = [
                (
                    row["weather_date"],
                    row["city"],
                    float(row["temp_max_c"]),
                    float(row["precipitation_mm"]),
                    float(row["wind_speed_kmh"]),
                    row["weather_condition"],
                )
                for _, row in weather_df.iterrows()
            ]
            conn.executemany(
                """
                INSERT INTO weather_logs
                (
                    weather_date, city, temp_max_c,
                    precipitation_mm, wind_speed_kmh, weather_condition
                )
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(weather_date) DO UPDATE SET
                    temp_max_c = excluded.temp_max_c,
                    precipitation_mm = excluded.precipitation_mm,
                    wind_speed_kmh = excluded.wind_speed_kmh,
                    weather_condition = excluded.weather_condition
                """,
                weather_tuples,
            )

            hub_map = {
                r["hub_name"]: r["hub_id"]
                for r in conn.execute("SELECT hub_id, hub_name FROM hubs").fetchall()
            }
            clean_df["hub_id"] = clean_df["hub_name"].map(hub_map)

            shipment_tuples = [
                (
                    row["tracking_number"],
                    row["customer_name"],
                    float(row["weight_kg"]),
                    int(row["hub_id"]),
                    int(row["route_id"]),
                    int(row["vehicle_id"]),
                    row["shipment_date"],
                    row["promised_delivery_date"],
                    row["actual_delivery_date"] if pd.notna(row["actual_delivery_date"]) else None,
                    row["status"],
                    float(row["delay_hours"]),
                    row["shipment_date"],
                )
                for _, row in clean_df.iterrows()
            ]

            conn.executemany(
                """
                INSERT INTO shipments (
                    tracking_number, customer_name, weight_kg, hub_id, route_id,
                    vehicle_id, shipment_date, promised_delivery_date,
                    actual_delivery_date, status, delay_hours, weather_date
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(tracking_number) DO UPDATE SET
                    status = excluded.status,
                    actual_delivery_date = excluded.actual_delivery_date,
                    delay_hours = excluded.delay_hours,
                    weather_date = excluded.weather_date
                """,
                shipment_tuples,
            )

            db_count = conn.execute("SELECT COUNT(*) AS cnt FROM shipments").fetchone()["cnt"]
            stats["db_shipment_count"] = int(db_count)
            logger.info("ETL load completed. Total shipments in SQLite: %d", db_count)
    finally:
        if str(db.db_path) != ":memory:":
            conn.close()

    return stats


if __name__ == "__main__":
    run_etl()
