# CargoCrest (Logistics and Courier) – Shipment Tracking and Delivery Analytics System

**Minor Project – Case Study No. 37 (Variant B)**  
**Student Name:** Sandesh Pate  
**Roll Number:** 25  
**Program:** MCA (2026–2028) – Generative AI & AI/ML  
**Course:** Programming with Python & Relational Database  
**Institution:** School of Future Tech, ITM Skills University  

---

## 1. Project Overview & Problem Statement

**CargoCrest** is a regional courier and logistics provider operating across **Delhi** with **10 regional hubs** and an operational scale of **18,000 shipments/month**. Manual shipment status tracking previously caused lost parcels in transit, missed delivery SLAs, and high customer support call volumes.

This backend & live analytics system replaces manual tracking with:
1. **A 3NF-Normalized SQLite Relational Database (`sql/schema.sql`):** Enforces `PRAGMA foreign_keys = ON`, `PRIMARY KEY`, `FOREIGN KEY`, `UNIQUE`, and `CHECK` constraints across 6 core tables (`hubs`, `drivers`, `vehicles`, `routes`, `weather_logs`, `shipments`).
2. **An Object-Oriented Python CLI Application (`src/cli.py` & `src/models.py`):** Implements **Vehicle Inheritance (`Vehicle` -> `Bike`, `Van`, `Truck`)**, polymorphic delivery cost estimation, exception handling, parameterised SQL queries, atomic `commit()` / `rollback()` transactions, and Before/After change diffs.
3. **A Re-Runnable (Idempotent) ETL Pipeline (`src/etl.py`):** Extracts daily Delhi weather from the **Open-Meteo API** (`requests`), cleans and engineers features on **1,200 raw shipment records** using **Pandas**, and loads into SQLite via `INSERT ... ON CONFLICT DO UPDATE` (UPSERT) with zero duplicate rows on repeated runs.
4. **Advanced SQL & Pandas Analytics (`sql/analytics.sql` & `src/analytics.py`):** Answers the core business question:
   > *"Which hubs process the most shipments per day, and where are the bottlenecks?"*
5. **Live Auto-Updating Web Dashboard (`src/dashboard.py`):** Runs a lightweight Python HTTP server at `http://127.0.0.1:8050` that syncs in real time (every 2 seconds) with SQLite and CLI Options 1–10, displaying live KPIs, a **10-Option Before/After Inspector**, and an interactive **6-Table SQLite Database Explorer**.

---

## 2. Tech Stack & Skills Demonstrated

| Layer | Technologies & Concepts Used |
| :--- | :--- |
| **Language & Runtime** | Python 3.11+ (macOS Terminal / `zsh`, `venv`, `pathlib`, `logging`, `dataclasses`) |
| **Database Engine** | SQLite 3 (`sqlite3` module, 3NF normalization, Views, CTEs, Window Functions, Composite Indexes, `EXPLAIN QUERY PLAN`) |
| **OOP Design** | Inheritance hierarchy (`Vehicle` base class -> `Bike`, `Van`, `Truck`), method overriding (polymorphism), factory pattern |
| **Data Engineering & ETL** | `pandas` (deduplication, string standardization, missing date imputation, feature engineering, `groupby`, `merge`), `requests` (Open-Meteo API), `python-dotenv` (`.env`) |
| **Live Web Dashboard** | Python `http.server` (`ThreadingHTTPServer`), REST JSON API (`/api/state`, `/api/table`), HTML5/CSS3/JS auto-refresh UI |
| **Quality & Testing** | `pytest` (in-memory `:memory:` SQLite fixtures), `flake8` (PEP 8 linting), Git version control |

---

## 3. Folder Structure & File Responsibilities

```text
CargoCrest_CaseStudy37_SandeshPate_25/
├── .env.example                 # Template environment variables (safe to commit)
├── .flake8                      # PEP 8 linter configuration (max-line-length = 100)
├── .gitignore                   # Excludes .env, venv/, *.db, and runtime logs from Git
├── pytest.ini                   # Pytest rootpath configuration
├── README.md                    # Complete project documentation, ER diagram & macOS run guide
├── requirements.txt             # Python dependencies
├── docs/
│   ├── CargoCrest_CaseStudy37_Report_SandeshPate_25.pdf  # 3-page technical project report
│   └── cargocrest_erd_dbdiagram.dbml                     # Ready-to-import DBML code for dbdiagram.io
├── sql/
│   ├── schema.sql               # 3NF DDL schema (6 tables, PK, FK, UNIQUE, CHECK)
│   └── analytics.sql            # View, CTE, Window RANK/Running Total, Join & Index SQL
├── src/
│   ├── __init__.py
│   ├── config.py                # Pathlib & .env configuration loader
│   ├── logger.py                # File + console structured logging utility
│   ├── models.py                # OOP Vehicle inheritance (Bike, Van, Truck) & Shipment model
│   ├── database.py              # SQLite CRUD manager with parameterised queries & rollback
│   ├── seed.py                  # Seeds 10 Delhi hubs, 20 drivers/vehicles, 18 routes & 1,200 raw rows
│   ├── etl.py                   # Open-Meteo API extractor + Pandas cleaner + idempotent UPSERT
│   ├── analytics.py             # SQL vs Pandas cross-check & EXPLAIN QUERY PLAN benchmark
│   ├── cli.py                   # Main menu-driven CLI application (Options 1-10)
│   └── dashboard.py             # Live web dashboard + 6-table SQLite explorer (Port 8050)
├── tests/
│   └── test_cargocrest.py       # Pytest suite using in-memory SQLite (:memory:) fixtures
├── data/
│   ├── raw_shipments.csv        # Generated synthetic raw shipment dataset (1,200 rows)
│   ├── cleaned_shipments.csv    # Cleaned & feature-engineered dataset (1,140 valid rows)
│   └── cargocrest.db            # SQLite database (auto-generated on seed/ETL run)
├── evidence/
│   ├── sql_analytics_output.txt # Executed SQL view, CTE, window & EXPLAIN QUERY PLAN output
│   ├── pytest_results.txt       # Pytest verification output (4/4 passed)
│   └── flake8_report.txt        # Flake8 PEP 8 lint verification report
└── logs/
    └── cargocrest_YYYYMMDD.log  # Timestamped ETL & CLI audit logs

````

###4 . Project Execution & Assignment Screenshots (`SCREENSHOTS/`)

### Part A: Interactive CLI Options (Options 1 to 10)

#### Option 1 – Database Setup & Synthetic Data Seeding
![CLI Option 1](SCREENSHOTS/OPTION1.png)

#### Option 2 – Idempotent ETL Pipeline Execution (Open-Meteo API + Pandas)
![CLI Option 2](SCREENSHOTS/OPTION2.png)

#### Option 3 – Read & Search Shipments (`SELECT` with Parameterised Queries)
![CLI Option 3](SCREENSHOTS/OPTION3.png)

#### Option 4 – Create New Shipment (`INSERT` with Transaction & Validation)
![CLI Option 4](SCREENSHOTS/OPTION4.png)

#### Option 5 – Update Shipment Status & Delivery Timestamp (`UPDATE` + Before/After Diff)
![CLI Option 5](SCREENSHOTS/OPTION5.png)

#### Option 6 – Delete Shipment Record (`DELETE` with Foreign Key & Rollback Safety)
![CLI Option 6](SCREENSHOTS/OPTION6.png)

#### Option 7 – Register Fleet Vehicle (`Vehicle` -> `Bike`, `Van`, `Truck` Inheritance)
![CLI Option 7](SCREENSHOTS/OPTION7.png)

#### Option 8 – Inspect Fleet & Polymorphic Delivery Cost Estimation
![CLI Option 8](SCREENSHOTS/OPTION8.png)

#### Option 9 – Core Business Question: Hub Throughput & Bottleneck Analytics (SQL View + CTE + Window Functions)
![CLI Option 9 Hub Analytics](SCREENSHOTS/OPTION9-HUB.png)

#### Option 10 – Open-Meteo Weather Delay Correlation & `EXPLAIN QUERY PLAN` Optimization
![CLI Option 10 Weather Impact](SCREENSHOTS/OPTION%2010%20WEATHER%20IMPACT.png)

---

### Part B: Live Web Dashboard, Database Explorer & System Verification (`01_ERP` – `18_ERP`)

#### 01. System Setup, Virtual Environment & Project Initialization
![01 ERP](SCREENSHOTS/01_ERP.png)

#### 02. Database Schema Initialization & Seed Execution
![02 ERP](SCREENSHOTS/02_ERP.png)

#### 03. ETL Pipeline Run 1 & Run 2 (Idempotency Check)
![03 ERP](SCREENSHOTS/03_ERP.png)

#### 04. Live Web Dashboard Overview (`http://127.0.0.1:8050`) & Real-Time KPIs
![04 ERP](SCREENSHOTS/04_ERP.png)

#### 05. Live Dashboard – 10-Option Before/After Inspector
![05 ERP](SCREENSHOTS/05_ERP.png)

#### 06. Live SQLite Database Explorer – `SHIPMENTS` Table
![06 ERP](SCREENSHOTS/06_ERP.png)

#### 07. Live SQLite Database Explorer – `HUBS` Table
![07 ERP](SCREENSHOTS/07_ERP.png)

#### 08. Live SQLite Database Explorer – `VEHICLES` Table
![08 ERP](SCREENSHOTS/08_ERP.png)

#### 09. Live SQLite Database Explorer – `DRIVERS` Table
![09 ERP](SCREENSHOTS/09_ERP.png)

#### 10. Live SQLite Database Explorer – `ROUTES` Table
![10 ERP](SCREENSHOTS/10_ERP.png)

#### 11. Live SQLite Database Explorer – `WEATHER_LOGS` Table
![11 ERP](SCREENSHOTS/11_ERP.png)

#### 12. Real-Time Sync Between Terminal CLI & Web Dashboard
![12 ERP](SCREENSHOTS/12_ERP.png)

#### 13. SQL Analytics Execution (`vw_hub_daily_bottlenecks` & Window Functions)
![13 ERP](SCREENSHOTS/13_ERP.png)

#### 14. Pandas vs SQL Analytics Cross-Verification Output
![14 ERP](SCREENSHOTS/14_ERP.png)

#### 15. `EXPLAIN QUERY PLAN` Composite Index Performance Benchmark
![15 ERP](SCREENSHOTS/15_ERP.png)

#### 16. Automated Unit & Integration Testing (`pytest -v`)
![16 ERP](SCREENSHOTS/16_ERP.png)

#### 17. PEP 8 Code Quality & Linting Report (`flake8 src tests`)
![17 ERP](SCREENSHOTS/17_ERP.png)

#### 18. Structured Audit Logs & Git Repository Verification
![18 ERP](SCREENSHOTS/18_ERP.png)

## 5. Entity-Relationship (ER) Diagram & 3NF Justification

> **Visual ER Diagram:** Paste `docs/cargocrest_erd_dbdiagram.dbml` into [dbdiagram.io](https://dbdiagram.io/d) to render and export the ER diagram image.

```
+------------------+       1:N       +------------------+
|      HUBS        |----------------<|     DRIVERS      |
|------------------|                 |------------------|
| PK hub_id        |                 | PK driver_id     |
| UK hub_code      |                 | UK license_no    |
| UK hub_name      |                 |    full_name     |
|    zone          |                 | UK phone         |
|    daily_capacity|                 | FK assigned_hub_id|
|    pincode       |                 |    status        |
+------------------+                 +------------------+
   |      |                                   | 1:1
   |      | 1:N (origin/dest)                 v
   |      +--------------------> +------------------+
   |                             |     VEHICLES     |
   | 1:N                         |------------------|
   v                             | PK vehicle_id    |
+------------------+             | UK registration_no|
|     ROUTES       |             |    vehicle_type  | (BIKE / VAN / TRUCK)
|------------------|             |    max_payload_kg|
| PK route_id      |             |    fuel_type     |
| UK route_code    |             | FK home_hub_id   |
| FK origin_hub_id |             | FK driver_id     |
| FK dest_hub_id   |             +------------------+
|    distance_km   |                      |
|    est_hours     |                      | 1:N
+------------------+                      v
         |               +----------------------------------+       N:1       +------------------+
         +-------------->|            SHIPMENTS             |>----------------|   WEATHER_LOGS   |
                         |----------------------------------|                 |------------------|
                         | PK shipment_id                   |                 | PK weather_date  |
                         | UK tracking_number               |                 |    city          |
                         |    customer_name, weight_kg      |                 |    temp_max_c    |
                         | FK hub_id, route_id, vehicle_id  |                 |    precipitation |
                         |    shipment_date, promised_date  |                 |    wind_speed    |
                         |    actual_delivery_date, status  |                 |    condition     |
                         |    delay_hours, FK weather_date  |                 +------------------+
                         +----------------------------------+

```

### 3NF Normalization Summary

- **1NF:** Every column holds atomic values (single tracking number, single pincode, ISO `YYYY-MM-DD` dates); repeating shipment groups are eliminated.
- **2NF:** All tables use single-column integer surrogate primary keys (`hub_id`, `driver_id`, `vehicle_id`, `route_id`, `weather_id`, `shipment_id`), preventing partial key dependencies.
- **3NF:** Non-key attributes depend *only* on the primary key—hub capacities and zones are isolated in `hubs`, driver licenses in `drivers`, route distances in `routes`, and daily Delhi weather metrics in `weather_logs` rather than being duplicated across `shipments`.

### 5. Step-by-Step Setup & Execution Guide (macOS Terminal / `zsh`)

### Step 1: Navigate to Project Folder & Activate Virtual Environment

```bash
cd "/Users/sandeshpate/Documents/ITM PYTHON-02/PYTHON MINOR PROJECT/CargoCrest_CaseStudy37_SandeshPate_25"
python3 -m venv venv
source venv/bin/activate

```

### Step 2: Install Dependencies & Configure `.env`

```bash
pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
# If the project does not use environment variables, this file may be optional.

```

### Step 3: Initialize Database Schema & Seed Synthetic Data (1,200 Raw Rows)

```bash
python3 -m src.seed

```

### Step 4: Run the Re-Runnable ETL Pipeline (Run Twice to Verify Idempotency)

```bash
python3 -m src.etl
python3 -m src.etl

```

> **Verification:** Both runs log identical cleaned shipment counts (`clean_rows: 1140`), confirming 50 duplicate tracking numbers and 10 invalid negative-weight rows were cleaned and zero duplicate rows were created on the second run.

### Step 5: Launch the Live Web Dashboard & Interactive CLI (Side-by-Side)

**Terminal Tab 1 — Start Live Web Dashboard Server:**

```bash
python3 -m src.dashboard

```

Open **`http://127.0.0.1:8050`** in Chrome or Safari to inspect:

- Live KPI summary cards (Total, In Transit/Pending, Delivered, Delayed/Lost)
- **10-Option Terminal Inspector Dropdown** (Previous Data vs. Updated Data for Options `1`–`10`)
- **Live SQLite Database Explorer** showing all 6 tables (`SHIPMENTS`, `HUBS`, `VEHICLES`, `DRIVERS`, `ROUTES`, `WEATHER_LOGS`)

**Terminal Tab 2 (`Cmd + T`) — Start Interactive CLI Application:**

```bash
source venv/bin/activate
python3 -m src.cli

```

- **`3`–`6`:** Shipment CRUD (`READ`, `CREATE`, `UPDATE`, `DELETE`) with Before/After diff and SQLite transaction `commit()`/`rollback()`.
- **`7`–`8`:** Register and inspect fleet vehicles (`Bike`, `Van`, `Truck`) demonstrating OOP Inheritance & polymorphic delivery cost estimation.
- **`9`:** Core Business Question Report (`vw_hub_daily_bottlenecks` SQL View + CTE + `RANK()` & running total Window Functions + Pandas `groupby()` cross-check).
- **`10`:** Open-Meteo Weather Delay Correlation & `EXPLAIN QUERY PLAN` Index Optimization (`SCAN shipments` -> `SEARCH shipments USING INDEX idx_shipments_hub_status_date`).

### Step 6: Inspect SQLite Database Tables Visually (Optional)

- **In Web Dashboard:** Scroll to **Live SQLite Database Explorer** at `http://127.0.0.1:8050` and click any of the 6 table buttons.
- **In VS Code:** Install the **SQLite Viewer** extension and click `data/cargocrest.db`.
- **In Terminal:** Run `sqlite3 data/cargocrest.db ".headers on" ".mode box" "SELECT * FROM hubs;"`.

### Step 7: Run Automated Tests (`pytest`) & PEP 8 Linter (`flake8`)

```bash
pytest -v
flake8 src tests

```

### Step 8: Push Project to GitHub (Secrets Protected via `.gitignore`)

```bash
git init
git status   # Confirm .env, venv/, and data/*.db are ignored by .gitignore
git add .
git commit -m "feat: complete CargoCrest Case Study 37 backend, live dashboard, ETL and tests"
git branch -M main
git remote add origin https://github.com/sandeshpate31/cargocrest-case-study-37.git
git push -u origin main

```
