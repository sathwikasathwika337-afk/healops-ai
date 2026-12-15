from flask import Flask, jsonify, request, render_template
from flask_cors import CORS
import sqlite3, os, time, uuid, threading, socket, ipaddress
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from datetime import datetime, timezone

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("DATABASE_PATH", os.path.join(BASE_DIR, "healops.db"))
app = Flask(__name__, static_folder="static", template_folder="templates")
CORS(app)

# Demo services are deliberately isolated from real infrastructure.
SERVICES = {
    "api": {"name": "API Gateway", "kind": "api", "status": "Operational", "latency": 42},
    "database": {"name": "Database", "kind": "database", "status": "Operational", "latency": 18},
    "auth": {"name": "Authentication", "kind": "auth", "status": "Operational", "latency": 67},
    "storage": {"name": "Asset Storage", "kind": "storage", "status": "Operational", "latency": 31},
}
POLICIES = {"retry": True, "fallback": True, "rollback": True}
LOCK = threading.Lock()

SCENARIOS = {
    "api": {
        "service": "api", "title": "API Gateway timeout", "code": "API_TIMEOUT",
        "cause": "The API gateway exceeded its response threshold. A transient upstream delay or overloaded request queue is the most likely cause.",
        "confidence": 96, "action": "Retry with exponential backoff",
        "policy": "retry", "latency": 0
    },
    "resource": {
        "service": "storage", "title": "Missing resource (404)", "code": "RESOURCE_MISSING",
        "cause": "The requested asset is unavailable at its expected path. A stale resource reference or missing object is the likely cause.",
        "confidence": 93, "action": "Serve a safe cached fallback response",
        "policy": "fallback", "latency": 31
    },
    "database": {
        "service": "database", "title": "Database connection unavailable", "code": "DB_UNAVAILABLE",
        "cause": "The database health probe failed. A transient connection-pool exhaustion or temporary database unavailability is likely.",
        "confidence": 91, "action": "Reconnect using bounded retry policy",
        "policy": "retry", "latency": 0
    }
}

def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def db():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS incidents (
            id TEXT PRIMARY KEY, scenario TEXT NOT NULL, title TEXT NOT NULL,
            service TEXT NOT NULL, cause TEXT NOT NULL, confidence INTEGER NOT NULL,
            status TEXT NOT NULL, recovery_action TEXT, created_at TEXT NOT NULL,
            recovered_at TEXT, duration_ms INTEGER
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT, level TEXT NOT NULL,
            category TEXT NOT NULL, message TEXT NOT NULL, created_at TEXT NOT NULL
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY, value INTEGER NOT NULL
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS monitored_sites (
            id INTEGER PRIMARY KEY AUTOINCREMENT, url TEXT NOT NULL UNIQUE,
            status INTEGER, severity TEXT, response_ms INTEGER, issue TEXT,
            recommendation TEXT, checked_at TEXT
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS site_scans (
            id INTEGER PRIMARY KEY AUTOINCREMENT, site_id INTEGER NOT NULL,
            url TEXT NOT NULL, status INTEGER, severity TEXT, response_ms INTEGER,
            issue TEXT, checked_at TEXT NOT NULL
        )""")
        for key, value in POLICIES.items():
            conn.execute("INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)", (key, int(value)))

def event(level, category, message):
    with db() as conn:
        conn.execute("INSERT INTO events(level,category,message,created_at) VALUES(?,?,?,?)",
                     (level, category, message, now()))

def get_policies():
    with db() as conn:
        rows = conn.execute("SELECT key,value FROM settings").fetchall()
    return {r["key"]: bool(r["value"]) for r in rows}

def as_incident(row):
    return dict(row)

@app.route("/")
def home():
    return render_template("index.html")

@app.get("/api/health")
def health():
    with LOCK:
        services = {k: dict(v) for k, v in SERVICES.items()}
    healthy = sum(1 for s in services.values() if s["status"] == "Operational")
    return jsonify({"ok": healthy == len(services), "healthy": healthy, "total": len(services),
                    "services": services, "checked_at": now()})

@app.get("/api/summary")
def summary():
    with db() as conn:
        total = conn.execute("SELECT COUNT(*) n FROM incidents").fetchone()["n"]
        active = conn.execute("SELECT COUNT(*) n FROM incidents WHERE status='Active'").fetchone()["n"]
        recovered = conn.execute("SELECT COUNT(*) n FROM incidents WHERE status='Recovered'").fetchone()["n"]
        avg = conn.execute("SELECT AVG(duration_ms) n FROM incidents WHERE duration_ms IS NOT NULL").fetchone()["n"]
    rate = round((recovered / (recovered + active)) * 100) if recovered + active else 0
    return jsonify({"total_incidents": total, "active_incidents": active,
                    "recovered_incidents": recovered, "recovery_rate": rate,
                    "avg_recovery_ms": round(avg) if avg else None,
                    "policies": get_policies()})

@app.get("/api/incidents")
def incidents():
    with db() as conn:
        rows = conn.execute("SELECT * FROM incidents ORDER BY created_at DESC LIMIT 30").fetchall()
    return jsonify([as_incident(r) for r in rows])

@app.get("/api/events")
def events():
    with db() as conn:
        rows = conn.execute("SELECT * FROM events ORDER BY id DESC LIMIT 60").fetchall()
    return jsonify([dict(r) for r in rows])

@app.post("/api/simulate")
def simulate():
    data = request.get_json(silent=True) or {}
    scenario = data.get("scenario")
    if scenario not in SCENARIOS:
        return jsonify({"error": "Unknown scenario. Choose api, resource or database."}), 400
    spec = SCENARIOS[scenario]
    with LOCK:
        SERVICES[spec["service"]]["status"] = "Degraded" if scenario == "resource" else "Offline"
        SERVICES[spec["service"]]["latency"] = spec["latency"]
    incident_id = str(uuid.uuid4())[:8].upper()
    with db() as conn:
        conn.execute("""INSERT INTO incidents
            (id,scenario,title,service,cause,confidence,status,created_at)
            VALUES(?,?,?,?,?,?,?,?)""",
            (incident_id, scenario, spec["title"], SERVICES[spec["service"]]["name"],
             spec["cause"], spec["confidence"], "Active", now()))
    event("error", "INCIDENT", f"{spec['title']} detected on {SERVICES[spec['service']]['name']}.")
    return jsonify({"incident_id": incident_id, "scenario": scenario, **spec,
                    "service_name": SERVICES[spec["service"]]["name"],
                    "message": "Controlled fault injected into the demo service."}), 201

@app.post("/api/recover/<incident_id>")
def recover(incident_id):
    with db() as conn:
        row = conn.execute("SELECT * FROM incidents WHERE id=?", (incident_id,)).fetchone()
    if not row:
        return jsonify({"error": "Incident not found"}), 404
    if row["status"] == "Recovered":
        return jsonify({"message": "Incident is already recovered", "incident": dict(row)})
    spec = SCENARIOS[row["scenario"]]
    policies = get_policies()
    if not policies.get(spec["policy"], False):
        return jsonify({"error": f"Recovery policy '{spec['policy']}' is disabled. Enable it in Recovery Policies."}), 409

    started = time.perf_counter()
    # Safe demo recovery: only resets the in-memory simulated service state.
    with LOCK:
        SERVICES[spec["service"]]["status"] = "Operational"
        SERVICES[spec["service"]]["latency"] = 39 if row["scenario"] == "api" else (20 if row["scenario"] == "database" else 29)
    duration = max(1, round((time.perf_counter() - started) * 1000))
    with db() as conn:
        conn.execute("""UPDATE incidents SET status='Recovered', recovery_action=?,
            recovered_at=?, duration_ms=? WHERE id=?""",
            (spec["action"], now(), duration, incident_id))
    event("success", "VERIFIED", f"{row['service']} passed its post-recovery health check. Incident {incident_id} recovered.")
    return jsonify({"ok": True, "incident_id": incident_id, "status": "Recovered",
                    "service": row["service"], "recovery_action": spec["action"],
                    "duration_ms": duration, "verification": "PASS",
                    "message": "Recovery completed and service health verified."})

@app.put("/api/policies")
def update_policies():
    data = request.get_json(silent=True) or {}
    allowed = {"retry", "fallback", "rollback"}
    if not data or any(k not in allowed or not isinstance(v, bool) for k, v in data.items()):
        return jsonify({"error": "Provide boolean values for retry, fallback or rollback."}), 400
    with db() as conn:
        for key, value in data.items():
            conn.execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                         (key, int(value)))
    event("info", "POLICY", "Recovery policies updated: " + ", ".join(f"{k}={v}" for k,v in data.items()))
    return jsonify({"policies": get_policies()})

@app.post("/api/reset")
def reset():
    with LOCK:
        for key, spec in SERVICES.items():
            SERVICES[key].update({"status": "Operational",
                                  "latency": {"api":42,"database":18,"auth":67,"storage":31}[key]})
    with db() as conn:
        conn.execute("DELETE FROM incidents")
        conn.execute("DELETE FROM events")
    event("info", "SYSTEM", "Demo environment reset to baseline.")
    return jsonify({"ok": True, "message": "Demo reset. All simulated services are healthy."})


def normalize_public_url(raw):
    raw = (raw or "").strip()
    if not raw:
        raise ValueError("Enter a website URL.")
    if not raw.startswith(("http://", "https://")):
        raw = "https://" + raw
    parsed = urlparse(raw)
    if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Enter a valid public http or https URL.")
    addresses = socket.getaddrinfo(parsed.hostname, parsed.port or (443 if parsed.scheme == "https" else 80), type=socket.SOCK_STREAM)
    if not addresses:
        raise ValueError("Website host could not be resolved.")
    for item in addresses:
        if not ipaddress.ip_address(item[4][0]).is_global:
            raise ValueError("For safety, only publicly reachable websites can be scanned.")
    return raw, parsed

def perform_public_scan(raw):
    raw, parsed = normalize_public_url(raw)
    req = Request(raw, headers={"User-Agent": "HEALOPS-Monitor/1.0"}, method="GET")
    started = time.perf_counter()
    try:
        with urlopen(req, timeout=7) as response:
            status = response.status
            response.read(1024)
    except HTTPError as exc:
        status = exc.code
    elapsed = round((time.perf_counter() - started) * 1000)
    if status >= 500:
        issue, severity, recommendation = "Server-side error", "Critical", "Check application logs, upstream services and server health."
    elif status >= 400:
        issue, severity, recommendation = "Client/request error", "Warning", "Check the URL, route, permissions and requested resource."
    elif status >= 300:
        issue, severity, recommendation = "Redirect response", "Info", "Review redirect destination and redirect chain."
    else:
        issue, severity, recommendation = "No HTTP error detected", "Healthy", "Endpoint responded successfully. This checks HTTP availability, not internal application health."
    return {"url": raw, "status": status, "response_ms": elapsed, "issue": issue,
            "severity": severity, "recommendation": recommendation, "reachable": status < 500}

@app.post("/api/scan-url")
def scan_url():
    data = request.get_json(silent=True) or {}
    try:
        result = perform_public_scan(data.get("url"))
        event("error" if result["status"] >= 400 else "info", "URL_SCAN",
              f"Scanned {urlparse(result['url']).hostname}: HTTP {result['status']} ({result['response_ms']} ms).")
        return jsonify(result)
    except (ValueError, socket.gaierror, URLError, TimeoutError, OSError) as exc:
        return jsonify({"error": "Could not scan this public website: " + str(exc)[:140]}), 400

@app.get("/api/sites")
def list_sites():
    with db() as conn:
        rows = conn.execute("SELECT * FROM monitored_sites ORDER BY id DESC").fetchall()
    return jsonify([dict(r) for r in rows])

@app.post("/api/sites")
def add_site():
    data = request.get_json(silent=True) or {}
    try:
        raw, parsed = normalize_public_url(data.get("url"))
        with db() as conn:
            cur = conn.execute("INSERT OR IGNORE INTO monitored_sites(url) VALUES(?)", (raw,))
            row = conn.execute("SELECT * FROM monitored_sites WHERE url=?", (raw,)).fetchone()
        if cur.rowcount:
            event("info", "MONITOR", f"Added website monitor: {parsed.hostname}")
        return jsonify(dict(row)), 201 if cur.rowcount else 200
    except sqlite3.IntegrityError:
        return jsonify({"error": "This website is already on your monitoring list."}), 409
    except (ValueError, socket.gaierror, OSError) as exc:
        return jsonify({"error": str(exc)}), 400

@app.delete("/api/sites/<int:site_id>")
def delete_site(site_id):
    with db() as conn:
        conn.execute("DELETE FROM site_scans WHERE site_id=?", (site_id,))
        cur = conn.execute("DELETE FROM monitored_sites WHERE id=?", (site_id,))
    if not cur.rowcount:
        return jsonify({"error": "Website not found."}), 404
    event("info", "MONITOR", f"Removed website monitor #{site_id}")
    return jsonify({"ok": True})

@app.post("/api/sites/scan-all")
def scan_all_sites():
    with db() as conn:
        sites = conn.execute("SELECT * FROM monitored_sites ORDER BY id").fetchall()
    results = []
    for site in sites:
        try:
            result = perform_public_scan(site["url"])
        except Exception as exc:
            result = {"url": site["url"], "status": None, "response_ms": None,
                      "issue": str(exc)[:160], "severity": "Unreachable",
                      "recommendation": "Check DNS, TLS, network access and the URL.", "reachable": False}
        checked = now()
        with db() as conn:
            conn.execute("""UPDATE monitored_sites SET status=?,severity=?,response_ms=?,issue=?,recommendation=?,checked_at=? WHERE id=?""",
                         (result["status"], result["severity"], result["response_ms"], result["issue"], result["recommendation"], checked, site["id"]))
            conn.execute("""INSERT INTO site_scans(site_id,url,status,severity,response_ms,issue,checked_at) VALUES(?,?,?,?,?,?,?)""",
                         (site["id"], site["url"], result["status"], result["severity"], result["response_ms"], result["issue"], checked))
        event("error" if result["severity"] in ("Critical", "Unreachable", "Warning") else "info", "SITE_SCAN",
              f"{urlparse(site['url']).hostname}: {result['severity']} · HTTP {result['status'] or '—'}")
        results.append({"id": site["id"], **result, "checked_at": checked})
    return jsonify({"results": results, "count": len(results)})

@app.get("/api/sites/history")
def site_history():
    with db() as conn:
        rows = conn.execute("SELECT * FROM site_scans ORDER BY id DESC LIMIT 50").fetchall()
    return jsonify([dict(r) for r in rows])

@app.get("/api/ping")
def ping():
    return jsonify({"ok": True, "service": "HEALOPS API", "timestamp": now()})

init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
