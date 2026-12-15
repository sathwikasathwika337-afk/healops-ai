from flask import Flask, jsonify, request, render_template
import sqlite3, os, time, uuid, threading
from datetime import datetime, timezone

app=Flask(__name__)
DB=os.environ.get("DATABASE_PATH","healops.db")
LOCK=threading.RLock()
AUTO=False
SERVICES={"api":{"name":"API Gateway","status":"Operational","latency":42},"database":{"name":"Database","status":"Operational","latency":18},"auth":{"name":"Authentication","status":"Operational","latency":67},"storage":{"name":"Asset Storage","status":"Operational","latency":31}}
SCENARIOS={"api":("API Gateway timeout","api","Retry with backoff","retry"),"database":("Database connection unavailable","database","Reconnect safely","retry"),"auth":("Authentication unavailable","auth","Restore demo auth service","rollback"),"resource":("Missing resource","storage","Serve safe cached fallback","fallback")}
def now(): return datetime.now(timezone.utc).isoformat(timespec="seconds")
def db():
 c=sqlite3.connect(DB,timeout=10);c.row_factory=sqlite3.Row;return c
def event(level,category,message):
 with db() as c:c.execute("INSERT INTO events(level,category,message,created_at) VALUES(?,?,?,?)",(level,category,message,now()))
def init():
 with db() as c:
  c.execute("CREATE TABLE IF NOT EXISTS incidents(id TEXT PRIMARY KEY,scenario TEXT,title TEXT,service TEXT,status TEXT,action TEXT,created_at TEXT,recovered_at TEXT)")
  c.execute("CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY AUTOINCREMENT,level TEXT,category TEXT,message TEXT,created_at TEXT)")
  c.execute("CREATE TABLE IF NOT EXISTS policies(key TEXT PRIMARY KEY,value INTEGER)")
  for k in ("retry","fallback","rollback"):c.execute("INSERT OR IGNORE INTO policies VALUES(?,1)",(k,))
def policies():
 with db() as c:return {r["key"]:bool(r["value"]) for r in c.execute("SELECT * FROM policies")}
def recover_one(iid):
 with db() as c:r=c.execute("SELECT * FROM incidents WHERE id=?",(iid,)).fetchone()
 if not r or r["status"]=="Recovered":return
 _,svc,action,policy=SCENARIOS[r["scenario"]]
 if not policies().get(policy,False):event("warning","AUTO_HEAL","Recovery skipped: "+policy+" policy disabled");return
 with LOCK: SERVICES[svc].update(status="Operational",latency=35)
 with db() as c:c.execute("UPDATE incidents SET status='Recovered',action=?,recovered_at=? WHERE id=?",(action,now(),iid))
 event("success","AUTO_HEAL",r["service"]+" recovery verified. Incident "+iid)
@app.get("/")
def home():return render_template("index.html")
@app.get("/api/state")
def state():
 with db() as c:
  inc=[dict(x) for x in c.execute("SELECT * FROM incidents ORDER BY created_at DESC LIMIT 30")]
  ev=[dict(x) for x in c.execute("SELECT * FROM events ORDER BY id DESC LIMIT 30")]
 return jsonify(services=SERVICES,incidents=inc,events=ev,auto=AUTO,policies=policies())
@app.post("/api/auto")
def auto():
 global AUTO
 AUTO=bool((request.get_json() or {}).get("enabled"));event("info","AUTO_HEAL","Auto-healing "+("enabled" if AUTO else "disabled"))
 return jsonify(enabled=AUTO)
@app.post("/api/simulate")
def simulate():
 scenario=(request.get_json() or {}).get("scenario")
 if scenario not in SCENARIOS:return jsonify(error="Unknown scenario"),400
 title,svc,action,policy=SCENARIOS[scenario]
 with LOCK:SERVICES[svc].update(status="Offline",latency=0)
 iid=uuid.uuid4().hex[:8].upper()
 with db() as c:c.execute("INSERT INTO incidents VALUES(?,?,?,?,?,?,?,?)",(iid,scenario,title,SERVICES[svc]["name"],"Active",None,now(),None))
 event("error","INCIDENT",title+" detected")
 if AUTO:recover_one(iid)
 return jsonify(id=iid,title=title,auto=AUTO)
@app.post("/api/recover/<iid>")
def recover(iid):
 recover_one(iid)
 with db() as c:r=c.execute("SELECT status FROM incidents WHERE id=?",(iid,)).fetchone()
 if not r:return jsonify(error="Incident not found"),404
 return jsonify(status=r["status"])
@app.put("/api/policies")
def policy():
 data=request.get_json() or {}
 with db() as c:
  for k,v in data.items():
   if k in ("retry","fallback","rollback") and isinstance(v,bool):c.execute("UPDATE policies SET value=? WHERE key=?",(int(v),k))
 return jsonify(policies=policies())
@app.post("/api/reset")
def reset():
 with LOCK:
  for k,v in SERVICES.items():v.update(status="Operational",latency=35)
 with db() as c:c.execute("DELETE FROM incidents");c.execute("DELETE FROM events")
 event("info","SYSTEM","Demo reset");return jsonify(ok=True)
def worker():
 while True:
  time.sleep(3)
  if AUTO:
   with db() as c:ids=[r["id"] for r in c.execute("SELECT id FROM incidents WHERE status='Active'")]
   for iid in ids:recover_one(iid)
init()
threading.Thread(target=worker,daemon=True).start()
if __name__=="__main__":app.run(host="0.0.0.0",port=int(os.environ.get("PORT",5000)))
