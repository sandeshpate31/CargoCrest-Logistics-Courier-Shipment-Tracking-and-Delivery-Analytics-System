"""Live Auto-Updating Web Dashboard with 10-Option Inspector & Full SQLite Table Viewer."""

import json
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse
from src.analytics import CargoAnalytics
from src.config import Config
from src.database import DatabaseManager

ALLOWED_TABLES = ["hubs", "drivers", "vehicles", "routes", "weather_logs", "shipments"]

MENU_OPTIONS_META = [
    ("1", "Option 1: Initialize / Seed Database"),
    ("2", "Option 2: Run Re-Runnable ETL Pipeline"),
    ("3", "Option 3: Track Shipment (READ)"),
    ("4", "Option 4: Book New Shipment (CREATE)"),
    ("5", "Option 5: Update Shipment Status (UPDATE)"),
    ("6", "Option 6: Delete Shipment Record (DELETE)"),
    ("7", "Option 7: Register Vehicle — Bike/Van/Truck"),
    ("8", "Option 8: View Fleet & Cost Simulation"),
    ("9", "Option 9: Hub Throughput & Bottlenecks Report"),
    ("10", "Option 10: Weather Impact & Index EXPLAIN Plan"),
]

HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>CargoCrest Delhi — Live Logistics &amp; Database Dashboard</title>
<style>
  :root {
    --bg-dark: #071326;
    --sidebar-bg: #0b1b36;
    --card-navy: #0e2242;
    --card-white: #ffffff;
    --accent-orange: #f59e0b;
    --accent-blue: #2563eb;
    --accent-cyan: #38bdf8;
    --text-light: #f8fafc;
    --text-muted: #94a3b8;
    --text-dark: #0f172a;
    --border-navy: #1e3a66;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
  body { background: var(--bg-dark); color: var(--text-light); display: flex; min-height: 100vh; }

  .sidebar {
    width: 245px; background: var(--sidebar-bg); border-right: 1px solid var(--border-navy);
    padding: 22px 14px; display: flex; flex-direction: column; gap: 8px; flex-shrink: 0;
  }
  .brand { font-size: 20px; font-weight: 800; padding: 6px 12px 18px; display: flex; align-items: center; gap: 10px; color: #fff; }
  .brand span { color: var(--accent-orange); }
  .nav-item {
    padding: 11px 14px; border-radius: 8px; color: #cbd5e1; font-size: 13.5px; font-weight: 500;
    cursor: pointer; transition: 0.2s; display: flex; align-items: center; gap: 10px;
  }
  .nav-item.active { background: var(--accent-orange); color: #0f172a; font-weight: 700; }
  .nav-item:hover:not(.active) { background: rgba(255,255,255,0.06); }
  .student-box {
    margin-top: auto; background: rgba(15, 39, 74, 0.95); border: 1px solid var(--border-navy);
    border-radius: 10px; padding: 12px; font-size: 12px; line-height: 1.5; color: #cbd5e1;
  }

  .main { flex: 1; padding: 20px 26px; overflow-y: auto; }
  .topbar { display: flex; justify-content: space-between; align-items: center; margin-bottom: 18px; gap: 16px; }
  .search-box {
    flex: 1; max-width: 480px; background: var(--card-navy); border: 1px solid var(--border-navy);
    border-radius: 10px; padding: 10px 14px; color: #fff; font-size: 13px;
  }
  .live-pill {
    display: flex; align-items: center; gap: 8px; background: rgba(16, 185, 129, 0.15);
    border: 1px solid #10b981; color: #34d399; padding: 7px 14px; border-radius: 999px; font-size: 12px; font-weight: 600;
  }
  .dot { width: 8px; height: 8px; background: #10b981; border-radius: 50%; animation: pulse 1.4s infinite; }
  @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.3; } }

  .kpi-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin-bottom: 18px; }
  .kpi-card {
    background: var(--card-white); color: var(--text-dark); border-radius: 14px; padding: 16px 18px;
    display: flex; justify-content: space-between; align-items: center; box-shadow: 0 8px 20px rgba(0,0,0,0.25);
  }
  .kpi-title { font-size: 11.5px; color: #64748b; font-weight: 700; text-transform: uppercase; }
  .kpi-val { font-size: 27px; font-weight: 800; margin: 4px 0; color: #0f172a; }
  .kpi-sub { font-size: 11.5px; font-weight: 600; }
  .kpi-icon { width: 44px; height: 44px; border-radius: 12px; display: flex; align-items: center; justify-content: center; font-size: 20px; }

  .mid-grid { display: grid; grid-template-columns: 1.25fr 1.25fr; gap: 16px; margin-bottom: 18px; }
  .panel { background: var(--card-navy); border: 1px solid var(--border-navy); border-radius: 14px; padding: 16px; margin-bottom: 18px; }
  .panel-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; font-size: 14px; font-weight: 700; color: #fff; gap: 10px; flex-wrap: wrap; }
  .badge { padding: 3px 9px; border-radius: 999px; font-size: 11px; font-weight: 700; }
  .b-transit { background: rgba(56, 189, 248, 0.2); color: #38bdf8; }
  .b-delivered { background: rgba(16, 185, 129, 0.2); color: #34d399; }
  .b-delayed { background: rgba(244, 63, 94, 0.2); color: #fb7185; }
  .b-pending { background: rgba(245, 158, 11, 0.2); color: #fbbf24; }

  select.styled-select {
    background: #071326; color: #f8fafc; border: 1px solid var(--accent-orange);
    border-radius: 8px; padding: 8px 12px; font-size: 12.5px; font-weight: 600; outline: none; cursor: pointer;
  }
  .diff-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-top: 10px; }
  .diff-box { background: #071326; border: 1px solid var(--border-navy); border-radius: 10px; padding: 11px; min-height: 170px; max-height: 260px; overflow: auto; }
  .diff-label { font-size: 11px; font-weight: 700; text-transform: uppercase; margin-bottom: 6px; }
  .prev-lbl { color: #fb7185; }
  .curr-lbl { color: #34d399; }
  pre.json-view { white-space: pre-wrap; word-break: break-word; color: #e2e8f0; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 11.5px; line-height: 1.45; }

  .db-tabs { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 12px; }
  .db-tab {
    background: #071326; border: 1px solid var(--border-navy); color: #cbd5e1;
    padding: 7px 12px; border-radius: 8px; font-size: 12px; font-weight: 600; cursor: pointer;
  }
  .db-tab.active { background: var(--accent-blue); border-color: var(--accent-cyan); color: #fff; }
  .table-wrap { overflow-x: auto; max-height: 310px; overflow-y: auto; border: 1px solid var(--border-navy); border-radius: 10px; }
  table { width: 100%; border-collapse: collapse; font-size: 12px; }
  th { position: sticky; top: 0; background: #081730; text-align: left; padding: 9px 10px; color: var(--accent-cyan); border-bottom: 1px solid var(--border-navy); font-weight: 700; }
  td { padding: 8px 10px; border-bottom: 1px solid rgba(30, 58, 102, 0.5); color: #f1f5f9; white-space: nowrap; }
  tr:hover td { background: rgba(255,255,255,0.04); }
</style>
</head>
<body>
  <aside class="sidebar">
    <div class="brand">📦 CARGO<span>CREST</span></div>
    <div class="nav-item active">📊 Live Dashboard</div>
    <div class="nav-item" onclick="document.getElementById('inspector-panel').scrollIntoView({behavior:'smooth'})">🎛️ 10-Option Inspector</div>
    <div class="nav-item" onclick="document.getElementById('hub-panel').scrollIntoView({behavior:'smooth'})">🏭 Delhi Hubs (10)</div>
    <div class="nav-item" onclick="document.getElementById('db-panel').scrollIntoView({behavior:'smooth'})">🗄️ Database Tables (6)</div>
    <div class="student-box">
      <strong>Sandesh Pate</strong><br/>
      Roll No: 25 | MCA (2026–28)<br/>
      ITM Skills University<br/>
      <span style="color:#38bdf8;">Case Study No. 37 (Variant B)</span>
    </div>
  </aside>

  <main class="main">
    <div class="topbar">
      <input id="searchInput" class="search-box" type="text" placeholder="Search database table rows or tracking numbers..." oninput="renderDbTable()" />
      <div class="live-pill"><span class="dot"></span> LIVE SQLITE SYNC (2s AUTO-REFRESH)</div>
    </div>

    <div class="kpi-grid">
      <div class="kpi-card">
        <div>
          <div class="kpi-title">Total Shipments</div>
          <div class="kpi-val" id="kpiTotal">-</div>
          <div class="kpi-sub" style="color:#16a34a;">3NF SQLite Verified</div>
        </div>
        <div class="kpi-icon" style="background:#fef3c7;color:#d97706;">📦</div>
      </div>
      <div class="kpi-card">
        <div>
          <div class="kpi-title">In Transit / Pending</div>
          <div class="kpi-val" id="kpiTransit">-</div>
          <div class="kpi-sub" style="color:#2563eb;">Active Delhi Routes</div>
        </div>
        <div class="kpi-icon" style="background:#dbeafe;color:#2563eb;">🚚</div>
      </div>
      <div class="kpi-card">
        <div>
          <div class="kpi-title">Delivered</div>
          <div class="kpi-val" id="kpiDelivered">-</div>
          <div class="kpi-sub" style="color:#16a34a;">SLA Completed</div>
        </div>
        <div class="kpi-icon" style="background:#dcfce7;color:#16a34a;">✅</div>
      </div>
      <div class="kpi-card">
        <div>
          <div class="kpi-title">Delayed / Lost</div>
          <div class="kpi-val" id="kpiException">-</div>
          <div class="kpi-sub" style="color:#dc2626;">Bottleneck Alerts</div>
        </div>
        <div class="kpi-icon" style="background:#fee2e2;color:#dc2626;">⚠️</div>
      </div>
    </div>

    <!-- 10-OPTION TERMINAL INSPECTOR (EXACTLY 10 OPTIONS MATCHING CLI MENU) -->
    <div class="panel" id="inspector-panel">
      <div class="panel-header">
        <span>🎛️ Terminal Option Inspector (Select Option 1–10 to View Exact Latest Action)</span>
        <select id="optionDropdown" class="styled-select" onchange="renderSelectedOption()">
          <option value="1">Option 1: Initialize / Seed Database</option>
          <option value="2">Option 2: Run Re-Runnable ETL Pipeline</option>
          <option value="3">Option 3: Track Shipment (READ)</option>
          <option value="4">Option 4: Book New Shipment (CREATE)</option>
          <option value="5" selected>Option 5: Update Shipment Status (UPDATE)</option>
          <option value="6">Option 6: Delete Shipment Record (DELETE)</option>
          <option value="7">Option 7: Register Vehicle — Bike/Van/Truck</option>
          <option value="8">Option 8: View Fleet &amp; Cost Simulation</option>
          <option value="9">Option 9: Hub Throughput &amp; Bottlenecks Report</option>
          <option value="10">Option 10: Weather Impact &amp; Index EXPLAIN Plan</option>
        </select>
      </div>
      <div id="optionMetaLine" style="font-size:12px;color:#38bdf8;margin-bottom:6px;"></div>
      <div class="diff-grid">
        <div class="diff-box">
          <div class="diff-label prev-lbl">◀ Previous Data (Before Terminal Action)</div>
          <pre class="json-view" id="prevStateBox">Run this option in Terminal to see Previous Data...</pre>
        </div>
        <div class="diff-box">
          <div class="diff-label curr-lbl">▶ Updated / Output Data (After Terminal Action)</div>
          <pre class="json-view" id="currStateBox">Waiting for Terminal execution...</pre>
        </div>
      </div>
    </div>

    <!-- FULL SQLITE DATABASE EXPLORER (ALL 6 TABLES VISIBLE LIVE) -->
    <div class="panel" id="db-panel">
      <div class="panel-header">
        <span>🗄️ Live SQLite Database Explorer (data/cargocrest.db — All 6 3NF Tables)</span>
        <span class="badge b-transit" id="dbRowCountBadge">Loading tables...</span>
      </div>
      <div class="db-tabs" id="dbTabsContainer"></div>
      <div class="table-wrap">
        <table>
          <thead id="dbTableHead"></thead>
          <tbody id="dbTableBody"></tbody>
        </table>
      </div>
    </div>

    <!-- HUB THROUGHPUT & BOTTLENECKS -->
    <div class="panel" id="hub-panel">
      <div class="panel-header">
        <span>🏭 Delhi Hub Throughput &amp; Bottlenecks (SQL View + CTE + Window Functions)</span>
        <span class="badge b-delivered">100% SQL = Pandas Verified</span>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr><th>Rank</th><th>Code</th><th>Hub Name</th><th>Zone</th><th>Total</th><th>Avg/Day</th><th>Cap</th><th>Delay %</th><th>Cumul.</th><th>Status</th></tr>
          </thead>
          <tbody id="hubTableBody"></tbody>
        </table>
      </div>
    </div>
  </main>

<script>
let stateCache = { option_snapshots: {}, hubs: [], table_counts: {} };
let activeTable = 'shipments';
let activeTableRows = [];
let lastSeenAuditId = null;

function badgeForStatus(st) {
  if (!st) return '';
  if (st === 'DELIVERED' || st === 'OPTIMAL' || st === 'ACTIVE') return `<span class="badge b-delivered">${st}</span>`;
  if (st === 'IN_TRANSIT' || st === 'PENDING') return `<span class="badge b-transit">${st}</span>`;
  if (st === 'DELAYED' || st === 'LOST' || st.includes('CRITICAL')) return `<span class="badge b-delayed">${st}</span>`;
  return `<span class="badge b-pending">${st}</span>`;
}

function renderSelectedOption() {
  const opt = document.getElementById('optionDropdown').value;
  const entry = (stateCache.option_snapshots || {})[opt];
  if (!entry) {
    document.getElementById('optionMetaLine').textContent = `Option ${opt} has not been executed yet in this session. Run Option ${opt} in Terminal.`;
    document.getElementById('prevStateBox').textContent = 'No previous record yet.';
    document.getElementById('currStateBox').textContent = 'Run Option ' + opt + ' in Terminal (`python3 -m src.cli`) to populate this view.';
    return;
  }
  document.getElementById('optionMetaLine').textContent =
    `Last Executed: ${entry.created_at} | Action: ${entry.action_type} | Target: ${entry.entity_key}`;
  document.getElementById('prevStateBox').textContent = entry.previous_state || 'None (Read / New Record)';
  document.getElementById('currStateBox').textContent = entry.updated_state || 'Deleted';
}

function renderDbTabs() {
  const counts = stateCache.table_counts || {};
  const tables = ['shipments', 'hubs', 'vehicles', 'drivers', 'routes', 'weather_logs'];
  document.getElementById('dbTabsContainer').innerHTML = tables.map(t => `
    <button class="db-tab ${activeTable === t ? 'active' : ''}" onclick="selectDbTable('${t}')">
      ${t.toUpperCase()} (${counts[t] ?? 0})
    </button>
  `).join('');
}

async function selectDbTable(tableName) {
  activeTable = tableName;
  renderDbTabs();
  const res = await fetch(`/api/table?name=${encodeURIComponent(tableName)}`);
  const data = await res.json();
  activeTableRows = data.rows || [];
  renderDbTable();
}

function renderDbTable() {
  const q = document.getElementById('searchInput').value.trim().toLowerCase();
  const filtered = activeTableRows.filter(row =>
    !q || Object.values(row).some(v => String(v ?? '').toLowerCase().includes(q))
  );
  document.getElementById('dbRowCountBadge').textContent =
    `Table: ${activeTable.toUpperCase()} | Showing ${filtered.length} of ${activeTableRows.length} loaded rows`;

  if (filtered.length === 0) {
    document.getElementById('dbTableHead').innerHTML = '';
    document.getElementById('dbTableBody').innerHTML = '<tr><td>No matching rows found.</td></tr>';
    return;
  }
  const cols = Object.keys(filtered[0]);
  document.getElementById('dbTableHead').innerHTML =
    '<tr>' + cols.map(c => `<th>${c}</th>`).join('') + '</tr>';
  document.getElementById('dbTableBody').innerHTML = filtered.slice(0, 60).map(row =>
    '<tr>' + cols.map(c => {
      const val = row[c];
      if (c === 'status' || c === 'weather_condition') return `<td>${badgeForStatus(String(val))}</td>`;
      return `<td>${val === null ? '<span style="color:#64748b;">NULL</span>' : val}</td>`;
    }).join('') + '</tr>'
  ).join('');
}

async function syncDashboard() {
  try {
    const res = await fetch('/api/state');
    const data = await res.json();
    stateCache = data;

    document.getElementById('kpiTotal').textContent = data.kpis.total.toLocaleString();
    document.getElementById('kpiTransit').textContent = data.kpis.in_transit.toLocaleString();
    document.getElementById('kpiDelivered').textContent = data.kpis.delivered.toLocaleString();
    document.getElementById('kpiException').textContent = data.kpis.exception.toLocaleString();

    document.getElementById('hubTableBody').innerHTML = data.hubs.map(h => `
      <tr>
        <td>#${h.throughput_rank}</td>
        <td>${h.hub_code}</td>
        <td><strong>${h.hub_name}</strong></td>
        <td>${h.zone}</td>
        <td>${h.total_shipments}</td>
        <td>${h.avg_shipments_per_day}</td>
        <td>${h.daily_capacity}</td>
        <td>${h.delay_rate_pct}%</td>
        <td>${h.cumulative_network_shipments}</td>
        <td>${badgeForStatus(h.bottleneck_status)}</td>
      </tr>
    `).join('');

    // Auto-switch dropdown only when a brand-new terminal option runs
    if (data.latest_event && data.latest_event.audit_id !== lastSeenAuditId) {
      lastSeenAuditId = data.latest_event.audit_id;
      if (data.latest_event.menu_option) {
        document.getElementById('optionDropdown').value = String(data.latest_event.menu_option);
      }
      await selectDbTable(activeTable);
    }
    renderSelectedOption();
    renderDbTabs();
  } catch (err) {
    console.error('Sync error:', err);
  }
}

syncDashboard().then(() => selectDbTable('shipments'));
setInterval(syncDashboard, 2000);
</script>
</body>
</html>
"""


def ensure_audit_table(conn: sqlite3.Connection) -> None:
    """Create or migrate audit_trail table with menu_option column (1-10)."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS audit_trail (
            audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
            menu_option TEXT NOT NULL DEFAULT '5',
            action_type TEXT NOT NULL,
            entity_key TEXT NOT NULL,
            previous_state TEXT,
            updated_state TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
        );
        """
    )
    cols = [r["name"] for r in conn.execute("PRAGMA table_info(audit_trail);").fetchall()]
    if "menu_option" not in cols:
        conn.execute("ALTER TABLE audit_trail ADD COLUMN menu_option TEXT NOT NULL DEFAULT '5';")
    conn.commit()


def get_dashboard_payload() -> dict:
    """Return KPIs, latest snapshot per menu option (1-10), hub metrics, and table counts."""
    db = DatabaseManager(Config.DB_PATH)
    analytics = CargoAnalytics(db)
    conn = db.get_connection()
    try:
        ensure_audit_table(conn)
        kpi_row = conn.execute(
            """
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN status IN ('IN_TRANSIT', 'PENDING') THEN 1 ELSE 0 END) AS in_transit,
                SUM(CASE WHEN status = 'DELIVERED' THEN 1 ELSE 0 END) AS delivered,
                SUM(CASE WHEN status IN ('DELAYED', 'LOST') THEN 1 ELSE 0 END) AS exception
            FROM shipments
            """
        ).fetchone()

        table_counts = {}
        for tbl in ALLOWED_TABLES:
            cnt = conn.execute(f"SELECT COUNT(*) AS c FROM {tbl}").fetchone()["c"]
            table_counts[tbl] = int(cnt)

        audit_rows = conn.execute(
            """
            SELECT audit_id, menu_option, action_type, entity_key,
                   previous_state, updated_state, created_at
            FROM audit_trail
            ORDER BY audit_id DESC
            LIMIT 100
            """
        ).fetchall()
    finally:
        conn.close()

    option_snapshots = {}
    latest_event = None
    for idx, r in enumerate(audit_rows):
        row_dict = dict(r)
        if idx == 0:
            latest_event = row_dict
        opt_key = str(row_dict.get("menu_option") or "")
        if opt_key and opt_key not in option_snapshots:
            option_snapshots[opt_key] = row_dict

    hubs = [dict(r) for r in analytics.get_hub_throughput_and_bottlenecks()]
    return {
        "kpis": {k: (kpi_row[k] or 0) for k in kpi_row.keys()},
        "hubs": hubs,
        "table_counts": table_counts,
        "option_snapshots": option_snapshots,
        "latest_event": latest_event,
    }


def get_table_rows(table_name: str) -> list:
    """Safely fetch rows from one of the 6 whitelisted 3NF tables."""
    if table_name not in ALLOWED_TABLES:
        return []
    pk_map = {
        "hubs": "hub_id ASC",
        "drivers": "driver_id ASC",
        "vehicles": "vehicle_id ASC",
        "routes": "route_id ASC",
        "weather_logs": "weather_date DESC",
        "shipments": "shipment_id DESC",
    }
    db = DatabaseManager(Config.DB_PATH)
    conn = db.get_connection()
    try:
        rows = conn.execute(
            f"SELECT * FROM {table_name} ORDER BY {pk_map[table_name]} LIMIT 100"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


class DashboardHandler(BaseHTTPRequestHandler):
    """Serves live dashboard UI, JSON state, and SQLite table inspector API."""

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/state":
            payload = json.dumps(get_dashboard_payload()).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
        elif parsed.path == "/api/table":
            qs = parse_qs(parsed.query)
            tbl = qs.get("name", ["shipments"])[0]
            payload = json.dumps({"table": tbl, "rows": get_table_rows(tbl)}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
        else:
            body = HTML_PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    def log_message(self, format: str, *args) -> None:
        return


def run_dashboard(port: int = 8050) -> None:
    """Start live web dashboard server on localhost."""
    server = ThreadingHTTPServer(("127.0.0.1", port), DashboardHandler)
    print(f"\n🌐 CargoCrest Live Dashboard running at: http://127.0.0.1:{port}")
    print("   Keep this running and interact with `python3 -m src.cli` in another terminal tab!")
    server.serve_forever()


if __name__ == "__main__":
    run_dashboard()
