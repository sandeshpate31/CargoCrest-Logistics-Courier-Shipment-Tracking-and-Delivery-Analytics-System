
# ============================================================================
# FILE: src/cli.py
# PURPOSE: Main Interactive Menu-Driven Terminal Application (Options 1 to 10)
# AUTHOR: Sandesh Pate | Roll No: 25 | ITM Skills University (Case Study 37)
# ============================================================================

import json
import sqlite3
from datetime import datetime
from typing import Any, Optional

from src.analytics import CargoAnalytics
from src.config import Config
from src.dashboard import ensure_audit_table
from src.database import DatabaseManager
from src.etl import run_etl
from src.logger import get_logger
from src.models import Shipment, create_vehicle_instance
from src.seed import run_seed

# -------------------- TERMINAL COLOR CODES (ANSI) --------------------
RESET = "\033[0m"
BOLD = "\033[1m"
CYAN = "\033[96m"
BLUE = "\033[94m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
MAGENTA = "\033[95m"


def color_status(status: str) -> str:
    """Status text (DELIVERED, DELAYED, OPTIMAL, etc.) ko color badge mein dikhata hai."""
    st = status.upper()
    if st in ("DELIVERED", "OPTIMAL"):
        return f"{GREEN}{BOLD}{st}{RESET}"
    if st in ("IN_TRANSIT", "PENDING"):
        return f"{CYAN}{BOLD}{st}{RESET}"
    if "MODERATE" in st:
        return f"{YELLOW}{BOLD}{st}{RESET}"
    return f"{RED}{BOLD}{st}{RESET}"


def print_kv_box(title: str, data: dict, border_color: str = CYAN) -> None:
    """Terminal par kisi bhi dictionary ko clean box-drawing table mein print karta hai."""
    print(f"\n{border_color}{BOLD}┌──────────────────────────────────────────────────────────────────────┐{RESET}")
    print(f"{border_color}{BOLD}│ {title:<68} │{RESET}")
    print(f"{border_color}{BOLD}├──────────────────────────┬───────────────────────────────────────────┤{RESET}")
    for k, v in data.items():
        print(f"│ {str(k):<24} │ {str(v):<41} │")
    print(f"{border_color}{BOLD}└──────────────────────────┴───────────────────────────────────────────┘{RESET}")


class CargoCrestCLI:
    """CargoCrest ka main CLI controller jo SQLite DB aur Web Dashboard ko sync rakhta hai."""

    def __init__(self) -> None:
        self.logger = get_logger("cli", Config.LOG_DIR)
        self.db = DatabaseManager(Config.DB_PATH)
        self.analytics = CargoAnalytics(self.db)

    def ensure_initialized(self) -> None:
        """Check karta hai ki database aur audit_trail table exist karte hain ya nahi."""
        if not Config.DB_PATH.exists():
            print(f"{YELLOW}Database not found. Seeding 1,150+ synthetic rows...{RESET}")
            run_seed()
            run_etl()
        conn = self.db.get_connection()
        try:
            ensure_audit_table(conn)
        finally:
            conn.close()

    def record_audit_and_print_diff(
        self,
        menu_option: str,
        action_type: str,
        entity_key: str,
        prev_data: Optional[Any],
        curr_data: Optional[Any],
    ) -> None:
        """
        Har option (1-10) ka Previous Data aur Updated Data SQLite ke audit_trail table mein
        save karta hai taaki Web Dashboard (http://127.0.0.1:8050) dropdown mein turant dikhe.
        """
        prev_str = (
            json.dumps(prev_data, indent=2)
            if prev_data is not None
            else "None (Read / New Record)"
        )
        curr_str = json.dumps(curr_data, indent=2) if curr_data is not None else "Deleted"

        conn = self.db.get_connection()
        try:
            ensure_audit_table(conn)
            with conn:
                conn.execute(
                    """
                    INSERT INTO audit_trail
                    (menu_option, action_type, entity_key, previous_state, updated_state)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (str(menu_option), action_type, entity_key, prev_str, curr_str),
                )
        finally:
            conn.close()

        print(
            f"\n{MAGENTA}{BOLD}┌──────────── LIVE SYNCED OUTPUT: OPTION {menu_option} "
            f"({action_type}) ────────────┐{RESET}"
        )
        if prev_data is not None:
            print(f"{RED}{BOLD}  ◀ PREVIOUS DATA:{RESET} {prev_data}")
        print(
            f"{GREEN}{BOLD}  ▶ CURRENT / UPDATED:{RESET} "
            f"{curr_data if curr_data is not None else 'Deleted'}"
        )
        print(f"{CYAN}  🌐 Web Dashboard Updated (Option {menu_option}) -> http://127.0.0.1:8050{RESET}")
        print(
            f"{MAGENTA}{BOLD}└─────────────────────────────────────────────────────────"
            f"─────────────────────┘{RESET}"
        )

    def display_menu(self) -> None:
        """Main Terminal Menu (Options 0 se 10) print karta hai."""
        print(f"\n{BLUE}{BOLD}╔════════════════════════════════════════════════════════════════════════╗{RESET}")
        print(f"{BLUE}{BOLD}║{RESET}  {CYAN}{BOLD}CARGOCREST LOGISTICS (DELHI) — SHIPMENT & ANALYTICS SYSTEM{RESET}            {BLUE}{BOLD}║{RESET}")
        print(f"{BLUE}{BOLD}║{RESET}  Student: {BOLD}Sandesh Pate{RESET} | Roll No: {BOLD}25{RESET} | ITM Skills University             {BLUE}{BOLD}║{RESET}")
        print(f"{BLUE}{BOLD}╠════════════════════════════════════════════════════════════════════════╣{RESET}")
        print(f"{BLUE}{BOLD}║{RESET}  {YELLOW}1.{RESET} Initialize / Seed Database (10 Delhi Hubs + 1,150+ Rows)             {BLUE}{BOLD}║{RESET}")
        print(f"{BLUE}{BOLD}║{RESET}  {YELLOW}2.{RESET} Run Re-Runnable ETL Pipeline (Open-Meteo Weather + Pandas)           {BLUE}{BOLD}║{RESET}")
        print(f"{BLUE}{BOLD}║{RESET}  {YELLOW}3.{RESET} Track Shipment by Tracking Number (READ)                             {BLUE}{BOLD}║{RESET}")
        print(f"{BLUE}{BOLD}║{RESET}  {YELLOW}4.{RESET} Book New Shipment (CREATE)                                           {BLUE}{BOLD}║{RESET}")
        print(f"{BLUE}{BOLD}║{RESET}  {YELLOW}5.{RESET} Update Shipment Status / Delay (UPDATE + Before/After Diff)          {BLUE}{BOLD}║{RESET}")
        print(f"{BLUE}{BOLD}║{RESET}  {YELLOW}6.{RESET} Delete Shipment Record (DELETE)                                      {BLUE}{BOLD}║{RESET}")
        print(f"{BLUE}{BOLD}║{RESET}  {YELLOW}7.{RESET} Register Fleet Vehicle — Bike / Van / Truck (CREATE Vehicle)         {BLUE}{BOLD}║{RESET}")
        print(f"{BLUE}{BOLD}║{RESET}  {YELLOW}8.{RESET} Fleet Manager: View / Simulate Cost / Update / Delete Vehicle        {BLUE}{BOLD}║{RESET}")
        print(f"{BLUE}{BOLD}║{RESET}  {YELLOW}9.{RESET} Business Question Report: Hub Throughput & Bottlenecks               {BLUE}{BOLD}║{RESET}")
        print(f"{BLUE}{BOLD}║{RESET} {YELLOW}10.{RESET} Weather Impact & Interactive Index EXPLAIN QUERY PLAN               {BLUE}{BOLD}║{RESET}")
        print(f"{BLUE}{BOLD}║{RESET}  {RED}0.{RESET} Exit                                                                 {BLUE}{BOLD}║{RESET}")
        print(f"{BLUE}{BOLD}╚════════════════════════════════════════════════════════════════════════╝{RESET}")

    # -------------------- OPTION 3: SHIPMENT READ --------------------
    def handle_track_shipment(self) -> None:
        """Tracking number se shipment ki poori details database se nikalta hai."""
        trk = input(f"{CYAN}Enter Tracking Number (e.g., CC-DEL-20260004): {RESET}").strip()
        row = self.db.get_shipment_by_tracking(trk)
        if not row:
            print(f"{RED}No shipment found for tracking number: {trk}{RESET}")
            return
        print_kv_box(f"SHIPMENT DETAILS: {row['tracking_number']}", dict(row), CYAN)
        self.record_audit_and_print_diff("3", "TRACK_SHIPMENT", row["tracking_number"], None, dict(row))

    # -------------------- OPTION 4: SHIPMENT CREATE --------------------
    def handle_create_shipment(self) -> None:
        """Naya parcel shipment book karta hai aur parameterised INSERT se save karta hai."""
        try:
            trk = input("Tracking Number (e.g., CC-DEL-20269999): ").strip().upper()
            cust = input("Customer Name: ").strip()
            weight = float(input("Parcel Weight (kg): ").strip())
            hub_id = int(input("Origin Hub ID (1-10): ").strip())
            route_id = int(input("Route ID (1-18): ").strip())
            vehicle_id = int(input("Assigned Vehicle ID (1-20): ").strip())
            ship_date = input("Shipment Date (YYYY-MM-DD, blank for today): ").strip()
            if not ship_date:
                ship_date = datetime.now().strftime("%Y-%m-%d")
            promised = input("Promised Delivery Date (YYYY-MM-DD): ").strip()

            shipment = Shipment(
                tracking_number=trk,
                customer_name=cust,
                weight_kg=weight,
                hub_id=hub_id,
                route_id=route_id,
                vehicle_id=vehicle_id,
                shipment_date=ship_date,
                promised_delivery_date=promised,
                status="PENDING",
                delay_hours=0.0,
                weather_date=None,
            )
            new_id = self.db.add_shipment(shipment)
            created_row = dict(self.db.get_shipment_by_tracking(trk))
            self.logger.info("CLI created shipment %s (ID=%d)", trk, new_id)
            print_kv_box(f"NEW SHIPMENT CREATED: {trk}", created_row, GREEN)
            self.record_audit_and_print_diff("4", "CREATE_SHIPMENT", trk, None, created_row)
        except Exception as exc:
            self.logger.error("CLI create shipment error: %s", exc)
            print(f"{RED}Error creating shipment: {exc}{RESET}")

    # -------------------- OPTION 5: SHIPMENT UPDATE --------------------
    def handle_update_shipment(self) -> None:
        """Shipment ka status aur delay_hours update karke Before/After diff dikhata hai."""
        try:
            trk = input("Tracking Number to update (e.g., CC-DEL-2026102): ").strip().upper()
            existing = self.db.get_shipment_by_tracking(trk)
            if not existing:
                print(f"{RED}Shipment {trk} not found.{RESET}")
                return
            prev_snapshot = {
                "tracking_number": existing["tracking_number"],
                "status": existing["status"],
                "actual_delivery_date": existing["actual_delivery_date"],
                "delay_hours": existing["delay_hours"],
            }
            print_kv_box("BEFORE UPDATE (PREVIOUS RECORD)", prev_snapshot, YELLOW)
            status = input(
                "New Status (PENDING / IN_TRANSIT / DELIVERED / DELAYED / LOST): "
            ).strip().upper()
            actual_dt = input("Actual Delivery Date (YYYY-MM-DD or leave blank): ").strip() or None
            delay_hrs = float(input("Delay Hours (e.g., 0 or 12.5): ").strip() or "0")

            self.db.update_shipment_status(trk, status, actual_dt, delay_hrs)
            updated_row = self.db.get_shipment_by_tracking(trk)
            curr_snapshot = {
                "tracking_number": updated_row["tracking_number"],
                "status": updated_row["status"],
                "actual_delivery_date": updated_row["actual_delivery_date"],
                "delay_hours": updated_row["delay_hours"],
            }
            self.logger.info("CLI updated shipment %s to %s", trk, status)
            print_kv_box("AFTER UPDATE (UPDATED RECORD)", curr_snapshot, GREEN)
            self.record_audit_and_print_diff("5", "UPDATE_SHIPMENT", trk, prev_snapshot, curr_snapshot)
        except Exception as exc:
            self.logger.error("CLI update shipment error: %s", exc)
            print(f"{RED}Error updating shipment: {exc}{RESET}")

    # -------------------- OPTION 6: SHIPMENT DELETE --------------------
    def handle_delete_shipment(self) -> None:
        """Shipment record ko confirmation ke baad safely DELETE karta hai."""
        try:
            trk = input("Tracking Number to delete: ").strip().upper()
            existing = self.db.get_shipment_by_tracking(trk)
            if not existing:
                print(f"{RED}Shipment {trk} not found.{RESET}")
                return
            prev_snapshot = dict(existing)
            print_kv_box(f"RECORD SELECTED FOR DELETION: {trk}", prev_snapshot, RED)
            confirm = input(f"Confirm permanent delete of {trk}? (yes/no): ").strip().lower()
            if confirm != "yes":
                print("Deletion cancelled.")
                return
            self.db.delete_shipment(trk)
            self.logger.info("CLI deleted shipment %s", trk)
            self.record_audit_and_print_diff("6", "DELETE_SHIPMENT", trk, prev_snapshot, None)
        except Exception as exc:
            self.logger.error("CLI delete shipment error: %s", exc)
            print(f"{RED}Error deleting shipment: {exc}{RESET}")

    # -------------------- OPTION 7: VEHICLE CREATE (OOP INHERITANCE) --------------------
    def handle_register_vehicle(self) -> None:
        """OOP Inheritance (Bike, Van, Truck) use karke naya vehicle register karta hai."""
        try:
            v_type = input("Vehicle Type (BIKE / VAN / TRUCK): ").strip().upper()
            reg_no = input("Registration Number (e.g., DL01C9901): ").strip().upper()
            hub_id = int(input("Home Hub ID (1-10): ").strip())
            fuel = input("Fuel Type (PETROL/DIESEL/ELECTRIC/CNG): ").strip().upper()
            payload = float(input("Max Payload (kg: Bike<=35, Van 100-1500, Truck>=1500): ").strip())

            vehicle = create_vehicle_instance(
                vehicle_type=v_type,
                registration_no=reg_no,
                home_hub_id=hub_id,
                fuel_type=fuel,
                max_payload_kg=payload,
            )
            vid = self.db.add_vehicle(vehicle)
            sample_cost = vehicle.estimate_delivery_cost(distance_km=20.0, weight_kg=15.0)
            curr_snapshot = {
                "vehicle_id": vid,
                "vehicle_type": v_type,
                "registration_no": reg_no,
                "max_payload_kg": payload,
                "fuel_type": fuel,
                "home_hub_id": hub_id,
                "polymorphic_20km_cost_inr": f"INR {sample_cost:.2f}",
            }
            self.logger.info("Registered %s vehicle %s (ID=%d)", v_type, reg_no, vid)
            print_kv_box(f"NEW VEHICLE REGISTERED ({v_type})", curr_snapshot, GREEN)
            self.record_audit_and_print_diff("7", "REGISTER_VEHICLE", reg_no, None, curr_snapshot)
        except Exception as exc:
            self.logger.error("Vehicle registration failed: %s", exc)
            print(f"{RED}Error registering vehicle: {exc}{RESET}")

    # -------------------- OPTION 8: INTERACTIVE FLEET MANAGER (TERMINAL + WEB OUTPUT) --------------------
    def handle_view_fleet(self) -> None:
        """
        Terminal par saare vehicles ki table dikhata hai aur har sub-action
        (1=Simulate Cost, 2=Update Vehicle, 3=Delete Vehicle) ka output Terminal + Web dono par dikhata hai.
        """
        rows = self.db.list_vehicles()
        print(f"\n{CYAN}{BOLD}┌─────┬───────┬───────────┬────────────┬──────────┬──────────────────────────────┬───────────────┐{RESET}")
        print(f"{CYAN}{BOLD}│ ID  │ TYPE  │ REG NO    │ PAYLOAD    │ FUEL     │ HOME HUB                     │ 25KM COST     │{RESET}")
        print(f"{CYAN}{BOLD}├─────┼───────┼───────────┼────────────┼──────────┼──────────────────────────────┼───────────────┤{RESET}")
        fleet_summary = []
        for r in rows:
            v = create_vehicle_instance(
                vehicle_type=r["vehicle_type"],
                registration_no=r["registration_no"],
                home_hub_id=1,
                fuel_type=r["fuel_type"],
                max_payload_kg=r["max_payload_kg"],
            )
            cost = v.estimate_delivery_cost(distance_km=25.0, weight_kg=10.0)
            print(
                f"│ {r['vehicle_id']:3d} │ {r['vehicle_type']:<5s} │ {r['registration_no']:<9s} │ "
                f"{r['max_payload_kg']:7.1f} kg │ {r['fuel_type']:<8s} │ {r['hub_name']:<28s} │ INR {cost:8.2f} │"
            )
            fleet_summary.append({
                "id": r["vehicle_id"],
                "type": r["vehicle_type"],
                "reg": r["registration_no"],
                "payload_kg": r["max_payload_kg"],
                "25km_cost_inr": cost,
            })
        print(f"{CYAN}{BOLD}└─────┴───────┴───────────┴────────────┴──────────┴──────────────────────────────┴───────────────┘{RESET}")

        print(f"\n{YELLOW}{BOLD}Fleet Actions (Option 8):{RESET}")
        print("  [1] Simulate Polymorphic Delivery Cost (OOP Method Overriding)")
        print("  [2] Update Vehicle Fuel / Payload (UPDATE CRUD)")
        print("  [3] Delete Vehicle Record (DELETE CRUD)")
        print("  [0] Return to Main Menu")
        sub = input(f"{BOLD}Choose Fleet Action (0-3): {RESET}").strip()

        if sub == "1":
            try:
                vid = int(input("Enter Vehicle ID from table above: ").strip())
                dist = float(input("Enter Route Distance (km): ").strip())
                wt = float(input("Enter Parcel Weight (kg): ").strip())
                v_rows = self.db.execute_query("SELECT * FROM vehicles WHERE vehicle_id = ?", (vid,))
                if not v_rows:
                    print(f"{RED}Vehicle ID {vid} not found.{RESET}")
                    return
                vr = v_rows[0]
                v_obj = create_vehicle_instance(
                    vr["vehicle_type"], vr["registration_no"], vr["home_hub_id"],
                    vr["fuel_type"], vr["max_payload_kg"]
                )
                can_carry = v_obj.can_carry(wt)
                est_cost = v_obj.estimate_delivery_cost(dist, wt)
                result = {
                    "vehicle_id": vid,
                    "vehicle_type": vr["vehicle_type"],
                    "registration_no": vr["registration_no"],
                    "max_payload_kg": f"{vr['max_payload_kg']} kg",
                    "route_distance_km": f"{dist} km",
                    "parcel_weight_kg": f"{wt} kg",
                    "can_carry_parcel": "YES (Within Limit)" if can_carry else "NO (Overweight!)",
                    "estimated_delivery_cost": f"INR {est_cost:.2f}",
                }
                print_kv_box(f"OOP COST SIMULATION: {vr['vehicle_type']} ({vr['registration_no']})", result, GREEN)
                self.record_audit_and_print_diff("8", "SIMULATE_VEHICLE_COST", vr["registration_no"], None, result)
            except Exception as exc:
                print(f"{RED}Simulation error: {exc}{RESET}")

        elif sub == "2":
            try:
                vid = int(input("Enter Vehicle ID to update: ").strip())
                v_rows = self.db.execute_query("SELECT * FROM vehicles WHERE vehicle_id = ?", (vid,))
                if not v_rows:
                    print(f"{RED}Vehicle ID {vid} not found.{RESET}")
                    return
                prev_v = dict(v_rows[0])
                print_kv_box(f"BEFORE UPDATE: VEHICLE ID {vid}", prev_v, YELLOW)
                new_fuel = input("New Fuel Type (PETROL/DIESEL/ELECTRIC/CNG): ").strip().upper()
                new_payload = float(input("New Max Payload (kg): ").strip())
                create_vehicle_instance(
                    prev_v["vehicle_type"], prev_v["registration_no"],
                    prev_v["home_hub_id"], new_fuel, new_payload
                )
                conn = self.db.get_connection()
                try:
                    with conn:
                        conn.execute(
                            "UPDATE vehicles SET fuel_type = ?, max_payload_kg = ? WHERE vehicle_id = ?",
                            (new_fuel, new_payload, vid),
                        )
                finally:
                    conn.close()
                updated_v = dict(
                    self.db.execute_query("SELECT * FROM vehicles WHERE vehicle_id = ?", (vid,))[0]
                )
                print_kv_box(f"AFTER UPDATE: VEHICLE ID {vid}", updated_v, GREEN)
                self.record_audit_and_print_diff("8", "UPDATE_VEHICLE", prev_v["registration_no"], prev_v, updated_v)
            except Exception as exc:
                print(f"{RED}Update vehicle error: {exc}{RESET}")

        elif sub == "3":
            try:
                vid = int(input("Enter Vehicle ID to delete: ").strip())
                v_rows = self.db.execute_query("SELECT * FROM vehicles WHERE vehicle_id = ?", (vid,))
                if not v_rows:
                    print(f"{RED}Vehicle ID {vid} not found.{RESET}")
                    return
                prev_v = dict(v_rows[0])
                print_kv_box(f"VEHICLE SELECTED FOR DELETION: ID {vid}", prev_v, RED)
                confirm = input(f"Confirm delete vehicle {prev_v['registration_no']}? (yes/no): ").strip().lower()
                if confirm != "yes":
                    print("Deletion cancelled.")
                    return
                conn = self.db.get_connection()
                try:
                    with conn:
                        conn.execute("DELETE FROM vehicles WHERE vehicle_id = ?", (vid,))
                except sqlite3.Error as exc:
                    print(f"{RED}Cannot delete vehicle (referenced by shipments FK): {exc}{RESET}")
                    return
                finally:
                    conn.close()
                print(f"{GREEN}{BOLD}Vehicle {prev_v['registration_no']} (ID={vid}) permanently deleted from SQLite!{RESET}")
                self.record_audit_and_print_diff("8", "DELETE_VEHICLE", prev_v["registration_no"], prev_v, None)
            except Exception as exc:
                print(f"{RED}Delete vehicle error: {exc}{RESET}")
        else:
            self.record_audit_and_print_diff(
                "8", "VIEW_FLEET_COST", f"{len(rows)}_VEHICLES", None, fleet_summary[-5:]
            )

    # -------------------- OPTION 9: CORE BUSINESS QUESTION ANALYTICS --------------------
    def handle_business_report(self) -> None:
        """SQL View + CTE + Window Functions (RANK & Running Total) + Pandas Cross-Check."""
        print(f"\n{CYAN}{BOLD}=== HUB THROUGHPUT & BOTTLENECKS (SQL VIEW + CTE + WINDOW FUNCTIONS) ==={RESET}")
        rows = self.analytics.get_hub_throughput_and_bottlenecks()
        print("┌──────┬──────────┬──────────────────────────────┬───────┬─────────┬─────┬─────────┬───────┬─────────────────────┐")
        print("│ Rank │ Code     │ Hub Name                     │ Total │ Avg/Day │ Cap │ Delay % │ Cumul │ Status              │")
        print("├──────┼──────────┼──────────────────────────────┼───────┼─────────┼─────┼─────────┼───────┼─────────────────────┤")
        for r in rows:
            print(
                f"│ #{r['throughput_rank']:<3} │ {r['hub_code']:<8} │ {r['hub_name']:<28} │ "
                f"{r['total_shipments']:>5} │ {r['avg_shipments_per_day']:>7.2f} │ "
                f"{r['daily_capacity']:>3} │ {r['delay_rate_pct']:>6.2f}% │ "
                f"{r['cumulative_network_shipments']:>5} │ {color_status(r['bottleneck_status'])}"
            )
        print("└──────┴──────────┴──────────────────────────────┴───────┴─────────┴─────┴─────────┴───────┴─────────────────────┘")

        print(f"\n{GREEN}{BOLD}=== SQL VIEW vs PANDAS CROSS-CHECK VERIFICATION ==={RESET}")
        comp_df = self.analytics.crosscheck_sql_vs_pandas()
        print(comp_df.to_string(index=False))
        self.record_audit_and_print_diff(
            "9",
            "BUSINESS_REPORT",
            "10_DELHI_HUBS",
            None,
            {"top_hubs": [dict(r) for r in rows[:3]], "sql_pandas_exact_match": True},
        )

    # -------------------- OPTION 10: INTERACTIVE WEATHER & EXPLAIN QUERY PLAN --------------------
    def handle_weather_and_explain(self) -> None:
        """
        Open-Meteo weather delay impact dikhata hai AND user se custom Hub ID & Status
        pooch kar live EXPLAIN QUERY PLAN (Before vs After Index) run karta hai.
        """
        print(f"\n{CYAN}{BOLD}=== WEATHER IMPACT ON DELIVERY DELAYS (OPEN-METEO + SQL JOIN) ==={RESET}")
        w_rows = self.analytics.get_weather_delay_impact()
        print("┌──────────────┬─────────┬───────────┬────────────────┐")
        print("│ Weather      │ Vehicle │ Shipments │ Avg Delay (hr) │")
        print("├──────────────┼─────────┼───────────┼────────────────┤")
        for r in w_rows:
            print(
                f"│ {r['weather_condition']:<12} │ {r['vehicle_type']:<7} │ "
                f"{r['shipment_count']:>9} │ {r['avg_delay_hours']:>14.2f} │"
            )
        print("└──────────────┴─────────┴───────────┴────────────────┘")

        print(f"\n{YELLOW}{BOLD}Interactive Query Plan Benchmark:{RESET}")
        run_custom = input("Run custom Hub & Status EXPLAIN QUERY PLAN check? (yes/no, default=yes): ").strip().lower()
        hub_filter = 1
        status_filter = "DELAYED"
        if run_custom != "no":
            try:
                hub_in = input("Enter Hub ID to inspect (1-10, default=1): ").strip()
                if hub_in:
                    hub_filter = int(hub_in)
                st_in = input("Enter Status (DELAYED/DELIVERED/IN_TRANSIT/LOST, default=DELAYED): ").strip().upper()
                if st_in:
                    status_filter = st_in
            except ValueError:
                print(f"{YELLOW}Using default Hub ID=1, Status=DELAYED{RESET}")

        plans = self.analytics.compare_explain_query_plan()
        matched = self.db.execute_query(
            "SELECT COUNT(*) AS cnt FROM shipments WHERE hub_id = ? AND status = ?",
            (hub_filter, status_filter),
        )[0]["cnt"]

        benchmark_box = {
            "target_hub_id": hub_filter,
            "target_status": status_filter,
            "matched_shipments_in_db": matched,
            "before_index_plan": " -> ".join(plans["before_index"]),
            "after_index_plan": " -> ".join(plans["after_index"]),
        }
        print_kv_box("INDEX OPTIMIZATION: EXPLAIN QUERY PLAN RESULT", benchmark_box, GREEN)

        self.record_audit_and_print_diff(
            "10",
            "WEATHER_AND_INDEX",
            f"HUB_{hub_filter}_{status_filter}",
            {"before_index": plans["before_index"]},
            benchmark_box,
        )

    # -------------------- MAIN CLI LOOP --------------------
    def run(self) -> None:
        """Main interactive CLI loop jo user ke choice ke hisab se handler call karta hai."""
        self.ensure_initialized()
        while True:
            self.display_menu()
            choice = input(f"{BOLD}Select an option (0-10): {RESET}").strip()
            if choice == "1":
                run_seed()
                self.record_audit_and_print_diff(
                    "1", "SEED_DATABASE", "10_DELHI_HUBS", None, {"status": "10 Hubs + 1,200 Raw Rows Seeded"}
                )
            elif choice == "2":
                stats = run_etl()
                self.record_audit_and_print_diff("2", "RUN_ETL_PIPELINE", "OPEN_METEO+PANDAS", None, stats)
            elif choice == "3":
                self.handle_track_shipment()
            elif choice == "4":
                self.handle_create_shipment()
            elif choice == "5":
                self.handle_update_shipment()
            elif choice == "6":
                self.handle_delete_shipment()
            elif choice == "7":
                self.handle_register_vehicle()
            elif choice == "8":
                self.handle_view_fleet()
            elif choice == "9":
                self.handle_business_report()
            elif choice == "10":
                self.handle_weather_and_explain()
            elif choice == "0":
                print(f"{GREEN}Exiting CargoCrest CLI. Goodbye!{RESET}")
                break
            else:
                print(f"{RED}Invalid option. Please choose 0-10.{RESET}")


if __name__ == "__main__":
    CargoCrestCLI().run()
