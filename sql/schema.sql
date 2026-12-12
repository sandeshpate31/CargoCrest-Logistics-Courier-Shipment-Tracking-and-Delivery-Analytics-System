-- CargoCrest (Logistics and Courier) - 3NF Relational Schema
-- Student: Sandesh Pate | Roll No: 25 | ITM Skills University
-- Case Study No. 37 (Variant B: Delhi, 10 Hubs, 18,000 Shipments/Month Scale)

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS hubs (
    hub_id INTEGER PRIMARY KEY AUTOINCREMENT,
    hub_code TEXT NOT NULL UNIQUE,
    hub_name TEXT NOT NULL UNIQUE,
    zone TEXT NOT NULL CHECK (zone IN ('North', 'South', 'East', 'West', 'Central')),
    daily_capacity INTEGER NOT NULL CHECK (daily_capacity > 0),
    pincode TEXT NOT NULL CHECK (length(pincode) = 6)
);

CREATE TABLE IF NOT EXISTS drivers (
    driver_id INTEGER PRIMARY KEY AUTOINCREMENT,
    license_number TEXT NOT NULL UNIQUE,
    full_name TEXT NOT NULL,
    phone TEXT NOT NULL UNIQUE,
    assigned_hub_id INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE', 'ON_LEAVE', 'INACTIVE')),
    FOREIGN KEY (assigned_hub_id) REFERENCES hubs(hub_id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS vehicles (
    vehicle_id INTEGER PRIMARY KEY AUTOINCREMENT,
    registration_no TEXT NOT NULL UNIQUE,
    vehicle_type TEXT NOT NULL CHECK (vehicle_type IN ('BIKE', 'VAN', 'TRUCK')),
    max_payload_kg REAL NOT NULL CHECK (max_payload_kg > 0),
    fuel_type TEXT NOT NULL CHECK (fuel_type IN ('PETROL', 'DIESEL', 'ELECTRIC', 'CNG')),
    home_hub_id INTEGER NOT NULL,
    driver_id INTEGER UNIQUE,
    FOREIGN KEY (home_hub_id) REFERENCES hubs(hub_id) ON DELETE RESTRICT,
    FOREIGN KEY (driver_id) REFERENCES drivers(driver_id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS routes (
    route_id INTEGER PRIMARY KEY AUTOINCREMENT,
    route_code TEXT NOT NULL UNIQUE,
    origin_hub_id INTEGER NOT NULL,
    destination_hub_id INTEGER NOT NULL,
    distance_km REAL NOT NULL CHECK (distance_km > 0),
    estimated_hours REAL NOT NULL CHECK (estimated_hours > 0),
    CHECK (origin_hub_id != destination_hub_id),
    FOREIGN KEY (origin_hub_id) REFERENCES hubs(hub_id) ON DELETE RESTRICT,
    FOREIGN KEY (destination_hub_id) REFERENCES hubs(hub_id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS weather_logs (
    weather_id INTEGER PRIMARY KEY AUTOINCREMENT,
    weather_date TEXT NOT NULL UNIQUE,
    city TEXT NOT NULL DEFAULT 'Delhi',
    temp_max_c REAL NOT NULL,
    precipitation_mm REAL NOT NULL CHECK (precipitation_mm >= 0),
    wind_speed_kmh REAL NOT NULL CHECK (wind_speed_kmh >= 0),
    weather_condition TEXT NOT NULL CHECK (weather_condition IN ('CLEAR', 'CLOUDY', 'RAIN', 'HEAVY_RAIN', 'FOG'))
);

CREATE TABLE IF NOT EXISTS shipments (
    shipment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    tracking_number TEXT NOT NULL UNIQUE,
    customer_name TEXT NOT NULL,
    weight_kg REAL NOT NULL CHECK (weight_kg > 0),
    hub_id INTEGER NOT NULL,
    route_id INTEGER NOT NULL,
    vehicle_id INTEGER NOT NULL,
    shipment_date TEXT NOT NULL,
    promised_delivery_date TEXT NOT NULL,
    actual_delivery_date TEXT,
    status TEXT NOT NULL CHECK (status IN ('PENDING', 'IN_TRANSIT', 'DELIVERED', 'DELAYED', 'LOST')),
    delay_hours REAL NOT NULL DEFAULT 0.0 CHECK (delay_hours >= 0),
    weather_date TEXT,
    FOREIGN KEY (hub_id) REFERENCES hubs(hub_id) ON DELETE RESTRICT,
    FOREIGN KEY (route_id) REFERENCES routes(route_id) ON DELETE RESTRICT,
    FOREIGN KEY (vehicle_id) REFERENCES vehicles(vehicle_id) ON DELETE RESTRICT,
    FOREIGN KEY (weather_date) REFERENCES weather_logs(weather_date) ON DELETE SET NULL
);
