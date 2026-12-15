import os, sqlite3, socket, ipaddress, time, threading
from urllib.parse import urlparse
from datetime import datetime, timezone
from flask import Flask, render_template, request, jsonify, Response
import requests

app=Flask(__name__)
DB=os.environ.get("HEALOPS_DB","healops.db")
TIMEOUT=12

def db():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row
    c.execute("""CREATE TABLE IF NOT EXISTS sites(id INTEGER PRIMARY KEY AUTOINCREMENT,url TEXT UNIQUE,created TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS checks(id INTEGER PRIMARY KEY AUTOINCREMENT,site_id INTEGER,url TEXT,checked TEXT,status INTEGER,latency REAL,ok INTEGER,error TEXT,title TEXT,FOREIGN KEY(site_id) REFERENCES sites(id))""")
    c.commit(); return c

def safe_url(raw):
    raw=(raw or "").strip()
    if not raw: raise ValueError("Enter a URL.")
    if "://" not in raw: raw="https://"+raw
    p=urlparse(raw)
    if p.scheme not in ("http","https") or not p.hostname: raise ValueError("Only valid http:// or https:// URLs are supported.")
    if p.username or p.password: raise ValueError("URLs containing credentials are not allowed.")
    host=p.hostname.lower()
    if host in ("localhost",) or host.endswith(".localhost") or host.endswith(".local"): raise ValueError("Local/private network addresses are not allowed.")
    try:
        infos=socket.getaddrinfo(host,None)
        ips={ipaddress.ip_address(x[4][0]) for x in infos}
        if not ips or any(not x.is_global for x in ips): raise ValueError("This URL resolves to a private or restricted network address.")
    except socket.gaierror: raise ValueError("The domain could not be resolved.")
    return raw

def check_url(url,site_id=None):
    started=time.perf_counter(); code=None; err=""; title=""
    try:
        # Do not follow redirects: a redirect target must be checked separately by the user.
        r=requests.get(url,timeout=TIMEOUT,allow_redirects=False,headers={"User-Agent":"HEALOPS-AI-Monitor/1.0"},stream=True)
        code=r.status_code
        latency=round((time.perf_counter()-started)*1000,1)
        if code in (301,302,303,307,308): err="Redirect response; destination not followed for safety."
        elif code>=400: err=f"HTTP {code} response"
        else: err=""
        r.close()
        ok=1 if 200<=code<400 else 0
    except requests.exceptions.Timeout:
        latency=round((time.perf_counter()-started)*1000,1); err="Request timed out"; ok=0
    except requests.exceptions.SSLError:
        latency=round((time.perf_counter()-started)*1000,1); err="TLS/SSL handshake failed"; ok=0
    except requests.exceptions.ConnectionError:
        latency=round((time.perf_counter()-started)*1000,1); err="Connection failed or host unreachable"; ok=0
    except Exception as e:
        latency=round((time.perf_counter()-started)*1000,1); err=str(e)[:180]; ok=0
    stamp=datetime.now(timezone.utc).isoformat()
    c=db()
    c.execute("INSERT INTO checks(site_id,url,checked,status,latency,ok,error,title) VALUES(?,?,?,?,?,?,?,?)",(site_id,url,stamp,code,latency,ok,err,title))
    c.commit(); c.close()
    return {"url":url,"checked":stamp,"status":code,"latency":latency,"ok":bool(ok),"error":err,"diagnosis":diagnose(code,err,latency)}

def diagnose(code,err,latency):
    if "timed out" in err.lower(): return "The server did not respond before the timeout. Check server load, network access and upstream dependencies."
    if "ssl" in err.lower(): return "TLS negotiation failed. Review certificate validity, hostname coverage and TLS configuration."
    if "connection" in err.lower() or "unreachable" in err.lower(): return "The host could not be reached. Check DNS, hosting status, firewall and service availability."
    if code==429: return "The server is rate limiting requests. Review traffic patterns and rate-limit configuration."
    if code and code>=500: return "Server-side error. Inspect application logs, recent deployments, resource limits and dependencies."
    if code in (401,403): return "Access is restricted. Check authentication, permissions and security rules."
    if code==404: return "The requested path was not found. Verify the URL path and routing configuration."
    if code and 300<=code<400: return "The server returned a redirect. Add the intended destination URL if you want to monitor it separately."
    if latency>3000: return "The site responded slowly. Check server resources, database queries and third-party dependencies."
    if code and code<400: return "The endpoint responded successfully. Continue monitoring for availability and latency changes."
    return err or "No response details available."

@app.route("/")
def home(): return render_template("index.html")
@app.get("/api/sites")
def sites():
    c=db(); rows=c.execute("""SELECT s.*, (SELECT checked FROM checks WHERE site_id=s.id ORDER BY id DESC LIMIT 1) last_checked,
    (SELECT status FROM checks WHERE site_id=s.id ORDER BY id DESC LIMIT 1) status,
    (SELECT ok FROM checks WHERE site_id=s.id ORDER BY id DESC LIMIT 1) ok,
    (SELECT latency FROM checks WHERE site_id=s.id ORDER BY id DESC LIMIT 1) latency
    FROM sites s ORDER BY s.id DESC""").fetchall(); c.close()
    return jsonify([dict(x) for x in rows])
@app.post("/api/sites")
def add_site():
    try: url=safe_url(request.json.get("url"))
    except Exception as e: return jsonify(error=str(e)),400
    c=db()
    try:
        cur=c.execute("INSERT INTO sites(url,created) VALUES(?,?)",(url,datetime.now(timezone.utc).isoformat())); sid=cur.lastrowid
        c.commit()
    except sqlite3.IntegrityError:
        row=c.execute("SELECT id FROM sites WHERE url=?",(url,)).fetchone(); sid=row["id"]
    c.close()
    result=check_url(url,sid)
    return jsonify(site_id=sid,result=result)
@app.post("/api/scan")
def scan():
    try: url=safe_url(request.json.get("url"))
    except Exception as e: return jsonify(error=str(e)),400
    return jsonify(result=check_url(url))
@app.post("/api/sites/<int:sid>/check")
def recheck(sid):
    c=db(); row=c.execute("SELECT * FROM sites WHERE id=?",(sid,)).fetchone(); c.close()
    if not row: return jsonify(error="Website not found"),404
    return jsonify(result=check_url(row["url"],sid))
@app.delete("/api/sites/<int:sid>")
def delete_site(sid):
    c=db(); c.execute("DELETE FROM checks WHERE site_id=?",(sid,)); c.execute("DELETE FROM sites WHERE id=?",(sid,)); c.commit(); c.close()
    return jsonify(ok=True)
@app.get("/api/history")
def history():
    c=db(); rows=c.execute("SELECT * FROM checks ORDER BY id DESC LIMIT 200").fetchall(); c.close()
    return jsonify([dict(x) for x in rows])
@app.get("/api/summary")
def summary():
    c=db()
    sites=c.execute("SELECT COUNT(*) n FROM sites").fetchone()["n"]
    checks=c.execute("SELECT COUNT(*) n FROM checks").fetchone()["n"]
    good=c.execute("SELECT COUNT(*) n FROM checks WHERE ok=1").fetchone()["n"]
    bad=c.execute("SELECT COUNT(*) n FROM checks WHERE ok=0").fetchone()["n"]
    c.close()
    return jsonify(sites=sites,checks=checks,good=good,bad=bad,uptime=round(good/checks*100,1) if checks else 0)
@app.get("/api/history.csv")
def csv_export():
    c=db(); rows=c.execute("SELECT checked,url,status,latency,ok,error FROM checks ORDER BY id DESC LIMIT 2000").fetchall(); c.close()
    def gen():
        yield "checked,url,http_status,latency_ms,healthy,error\n"
        for r in rows:
            vals=[str(r[k] if r[k] is not None else "") for k in ("checked","url","status","latency","ok","error")]
            yield ",".join('"'+v.replace('"','""')+'"' for v in vals)+"\n"
    return Response(gen(),mimetype="text/csv",headers={"Content-Disposition":"attachment; filename=healops-history.csv"})
@app.get("/api/health")
def health(): return jsonify(app="HEALOPS AI",status="online",version="2.0")
if __name__=="__main__":
    db(); app.run(host="0.0.0.0",port=int(os.environ.get("PORT",5000)))
