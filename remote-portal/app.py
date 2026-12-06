#!/usr/bin/env python3
"""Remote site portal: manages WireGuard sites, engineers, access and status.

Addressing (assigned automatically, never clashes):
  VPS        10.50.0.1
  Site N     10.50.1.N   its devices: 10.60.N.x  (x = last number of the real IP)
  Engineer M 10.50.2.M
"""
import base64
import csv
import datetime as dt
import functools
import hashlib
import hmac
import io
import ipaddress
import json
import os
import re
import secrets
import socket
import sqlite3
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from flask import (Flask, Response, abort, flash, g, redirect,
                   render_template_string, request, session, url_for)
from flask.sessions import SecureCookieSessionInterface
from werkzeug.security import check_password_hash, generate_password_hash

import generators
from pages import PAGES

DATA = os.environ.get("PORTAL_DATA", "/var/lib/remote-portal")
KEYFILE = os.environ.get("PORTAL_KEY", "/etc/wireguard/wg1.key")
MGMTKEY = os.environ.get("PORTAL_MGMT", "/etc/wireguard/mgmt")   # SSH key the VPS uses to manage each RUT200
ENDPOINT = os.environ.get("PORTAL_ENDPOINT", "129.121.188.41")
WG = os.environ.get("PORTAL_WG", "wg")
DRY = os.environ.get("PORTAL_DRY") == "1"      # local testing: no system changes
IFACE, PORT, WEB = "wg1", 51821, 8080
DOMAIN = os.environ.get("PORTAL_DOMAIN", "")
HOSTS = {"127.0.0.1", "localhost", "10.50.0.1", "10.10.10.254", DOMAIN} - {""}
ONLINE_SECONDS = 200
READING_DAYS = int(os.environ.get("PORTAL_READING_DAYS", "90"))
DB = os.path.join(DATA, "portal.db")
DRY_LOG = []
poll_state = {"error": ""}
lock = threading.RLock()

app = Flask(__name__)
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Strict",
                  PERMANENT_SESSION_LIFETIME=dt.timedelta(hours=12),
                  MAX_CONTENT_LENGTH=256 * 1024)

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v TEXT);
CREATE TABLE IF NOT EXISTS sites(
  id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL, kind TEXT NOT NULL,
  client TEXT, location TEXT, contact TEXT, phone TEXT, plc TEXT, serial TEXT,
  sim TEXT, notes TEXT, lan TEXT NOT NULL, lan_ip TEXT, devices TEXT, ports TEXT,
  pubkey TEXT, enabled INTEGER DEFAULT 1, online INTEGER DEFAULT 0, last_seen INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS engineers(
  id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL, email TEXT, phone TEXT,
  expires TEXT NOT NULL, ranges TEXT NOT NULL, active_site INTEGER,
  pubkey TEXT, enabled INTEGER DEFAULT 1, online INTEGER DEFAULT 0, last_seen INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS access(engineer_id INTEGER, site_id INTEGER, PRIMARY KEY(engineer_id, site_id));
CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, ts INTEGER, text TEXT);
CREATE TABLE IF NOT EXISTS devices(site_id INTEGER, ip TEXT, up INTEGER, changed INTEGER, PRIMARY KEY(site_id, ip));
CREATE TABLE IF NOT EXISTS connections(id INTEGER PRIMARY KEY, engineer_id INTEGER, engineer TEXT, site TEXT,
  address TEXT, started INTEGER, ended INTEGER);
CREATE TABLE IF NOT EXISTS pcs(id INTEGER PRIMARY KEY, owner TEXT, owner_id INTEGER, serial TEXT, name TEXT,
  pubkey TEXT UNIQUE NOT NULL, ip TEXT, created INTEGER);
CREATE TABLE IF NOT EXISTS machines(
  id INTEGER PRIMARY KEY, site_id INTEGER NOT NULL, name TEXT NOT NULL, endpoint TEXT,
  interval INTEGER DEFAULT 60, enabled INTEGER DEFAULT 1, created INTEGER, UNIQUE(site_id, name));
CREATE TABLE IF NOT EXISTS tags(
  id INTEGER PRIMARY KEY, machine_id INTEGER NOT NULL, name TEXT NOT NULL, node TEXT, unit TEXT, UNIQUE(machine_id, name));
CREATE TABLE IF NOT EXISTS readings(
  machine_id INTEGER NOT NULL, tag_id INTEGER NOT NULL, ts INTEGER NOT NULL, value REAL, txt TEXT);
CREATE INDEX IF NOT EXISTS readings_tag ON readings(tag_id, ts);
"""


# ---------- storage ----------
def connect():
    con = sqlite3.connect(DB, timeout=15)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    os.makedirs(DATA, mode=0o700, exist_ok=True)
    con = connect()
    con.executescript(SCHEMA)
    for table in ("sites", "engineers"):           # columns added later
        for column in ("privkey", "token"):
            if column not in [c["name"] for c in con.execute(f"PRAGMA table_info({table})")]:
                con.execute(f"ALTER TABLE {table} ADD COLUMN {column} TEXT")
    if "grp" not in [c["name"] for c in con.execute("PRAGMA table_info(sites)")]:
        con.execute("ALTER TABLE sites ADD COLUMN grp TEXT DEFAULT ''")
    con.execute("INSERT OR IGNORE INTO meta VALUES('secret', ?)", (secrets.token_hex(32),))
    con.commit()
    app.secret_key = con.execute("SELECT v FROM meta WHERE k='secret'").fetchone()[0]
    con.close()


def db():
    if "db" not in g:
        g.db = connect()
    return g.db


@app.teardown_appcontext
def close_db(_):
    if "db" in g:
        g.pop("db").close()


def log(con, text):
    con.execute("INSERT INTO events(ts, text) VALUES(?, ?)", (int(time.time()), text))


def next_id(con, table):
    used = {r[0] for r in con.execute(f"SELECT id FROM {table}")}
    top = max(used, default=0) + 1
    if top <= 250:
        return top
    free = [i for i in range(1, 251) if i not in used]
    if not free:
        raise ValueError("The limit of 250 has been reached.")
    return free[0]


# ---------- WireGuard and firewall ----------
def run(args, data=None, check=True):
    if DRY:
        DRY_LOG.append((args, data))
        return ""
    p = subprocess.run(args, input=data, capture_output=True, text=True)
    if check and p.returncode:
        raise RuntimeError(f"{args[0]} failed: {p.stderr.strip()}")
    return p.stdout


def new_keys():
    priv = subprocess.run([WG, "genkey"], capture_output=True, check=True).stdout.strip()
    return priv.decode(), public_key(priv.decode())


def public_key(priv):
    return subprocess.run([WG, "pubkey"], input=priv.encode() + b"\n",
                          capture_output=True, check=True).stdout.strip().decode()


def server_key():
    with open(KEYFILE) as f:
        return f.read().strip()


def mgmt_pubkey():
    """The VPS management SSH public key, put into each RUT200 so the VPS can control it later. '' if not set up."""
    try:
        with open(MGMTKEY + ".pub") as f:
            return f.read().strip()
    except OSError:
        return ""


def today():
    return dt.date.today().isoformat()


def build_config(con):
    """Return (wireguard config, iptables rules) for everything currently allowed."""
    sites = {s["id"]: s for s in con.execute("SELECT * FROM sites WHERE enabled=1 AND pubkey IS NOT NULL")}
    engineers = con.execute("SELECT * FROM engineers WHERE enabled=1 AND pubkey IS NOT NULL AND expires>=?",
                            (today(),)).fetchall()
    wg = [f"[Interface]\nPrivateKey = {server_key()}\nListenPort = {PORT}\n"]
    for s in sites.values():
        wg.append(f"[Peer]\nPublicKey = {s['pubkey']}\nAllowedIPs = 10.50.1.{s['id']}/32, 10.60.{s['id']}.0/24\n")
    # A customer PC answers pings for its PLCs, so block the ping while the PLC itself does not reply.
    silent = [f"-A WGP_FWD -o {IFACE} -d 10.60.{r['site_id']}.{r['ip'].split('.')[-1]}/32 -p icmp -m icmp --icmp-type 8 -j DROP"
              for r in con.execute("SELECT * FROM devices WHERE up=0 ORDER BY site_id, ip")
              if r["site_id"] in sites and sites[r["site_id"]]["kind"] == "pc"]
    fwd, nat = [], []
    for e in engineers:
        src = f"10.50.2.{e['id']}/32"
        wg.append(f"[Peer]\nPublicKey = {e['pubkey']}\nAllowedIPs = {src}\n")
        allowed = {r[0] for r in con.execute("SELECT site_id FROM access WHERE engineer_id=?", (e["id"],))}
        for sid in sorted(allowed & set(sites)):
            fwd.append(f"-A WGP_FWD -i {IFACE} -o {IFACE} -s {src} -d 10.60.{sid}.0/24 -j ACCEPT")
        sid = e["active_site"]
        if sid in allowed and sid in sites:
            nat.append(f"-A WGP_NAT -s {src} -d {sites[sid]['lan']} -j NETMAP --to 10.60.{sid}.0/24")
    rules = "\n".join([
        "*filter", ":WGP_FWD - [0:0]", ":WGP_IN - [0:0]", *silent,
        "-A WGP_FWD -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT", *fwd, "-A WGP_FWD -j DROP",
        "-A WGP_IN -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT",
        "-A WGP_IN -p icmp -j ACCEPT",
        f"-A WGP_IN -s 10.50.2.0/24 -p tcp -m tcp --dport {WEB} -j ACCEPT",
        "-A WGP_IN -j DROP", "COMMIT",
        "*nat", ":WGP_NAT - [0:0]", *nat, "COMMIT", ""])
    return "\n".join(wg), rules


def apply(con, flush=()):
    """Push the database state to WireGuard and the firewall. Safe to repeat."""
    with lock:
        conf, rules = build_config(con)
        run(["iptables-restore", "--noflush"], rules)
        for table, chain, match, target in (
                ("filter", "FORWARD", ["-i", IFACE], "WGP_FWD"), ("filter", "FORWARD", ["-o", IFACE], "WGP_FWD"),
                ("filter", "INPUT", ["-i", IFACE], "WGP_IN"), ("nat", "PREROUTING", ["-i", IFACE], "WGP_NAT")):
            rule = [chain, *match, "-j", target]
            found = DRY or subprocess.run(["iptables", "-t", table, "-C", *rule], capture_output=True).returncode == 0
            if not found:
                run(["iptables", "-t", table, "-I", *rule])
        run(["wg", "syncconf", IFACE, "/dev/stdin"], conf)   # a pipe: Ubuntu's AppArmor may block other files
        for eid in flush:                          # drop open connections to the previous site
            run(["conntrack", "-D", "-s", f"10.50.2.{eid}"], check=False)


def read_status():
    peers = {}
    for line in run(["wg", "show", IFACE, "dump"]).splitlines()[1:]:
        f = line.split("\t")
        peers[f[0]] = {"endpoint": f[2], "seen": int(f[4]), "rx": int(f[5]), "tx": int(f[6])}
    return peers


def poll_once():
    con = connect()
    try:
        try:
            apply(con)                             # also enforces expiry dates
            poll_state["error"] = ""
        except Exception as exc:                   # still show status if this fails
            poll_state["error"] = str(exc)
            print("apply error:", exc, file=sys.stderr, flush=True)
        peers, now = read_status(), int(time.time())
        for table, label in (("sites", "Remote module"), ("engineers", "Engineer")):
            for r in con.execute(f"SELECT * FROM {table}").fetchall():
                seen = peers.get(r["pubkey"], {}).get("seen", 0)
                online = int(now - seen < ONLINE_SECONDS)
                if table == "engineers":
                    track_connection(con, r, online, seen, peers.get(r["pubkey"], {}).get("endpoint", ""))
                elif online != r["online"]:
                    log(con, f"{label} {r['name']} went {'online' if online else 'offline'}")
                con.execute(f"UPDATE {table} SET online=?, last_seen=MAX(last_seen, ?) WHERE id=?",
                            (online, seen, r["id"]))
        con.execute("DELETE FROM events WHERE ts<?", (now - 365 * 86400,))
        con.execute("DELETE FROM readings WHERE ts<?", (now - READING_DAYS * 86400,))
        con.commit()
        backup(con)
    finally:
        con.close()


def track_connection(con, e, online, seen, endpoint):
    """Keep one log row per engineer, per site, per connection."""
    row = con.execute("SELECT name FROM sites WHERE id=?", (e["active_site"],)).fetchone()
    site, now = row["name"] if row else "", int(time.time())
    current = con.execute("SELECT * FROM connections WHERE engineer_id=? AND ended IS NULL", (e["id"],)).fetchone()
    if current and (not online or current["site"] != site):
        ended = now if online else max(seen or e["last_seen"], current["started"])
        con.execute("UPDATE connections SET ended=? WHERE id=?", (ended, current["id"]))
        if not online:
            log(con, f"Engineer {e['name']} disconnected")
        current = None
    if online and not current:
        address = endpoint.rsplit(":", 1)[0]
        con.execute("INSERT INTO connections(engineer_id, engineer, site, address, started) VALUES(?,?,?,?,?)",
                    (e["id"], e["name"], site, address, now))
        log(con, f"Engineer {e['name']} connected from {address}, remote module: {site or 'none selected'}")


def device_up(kind, ports, ip):
    if kind == "rut":
        return subprocess.run(["ping", "-c", "3", "-W", "2", "-q", ip], capture_output=True).returncode == 0
    if "102" not in ports.split(", "):
        return None                                # a customer PC answers pings itself, so only S7 can be checked
    try:                                           # ask the PLC for an S7 connection, then close it
        with socket.create_connection((ip, 102), timeout=5) as c:
            c.sendall(bytes.fromhex("0300001611e00000000100c0010ac1020100c2020101"))
            return bool(c.recv(16))
    except OSError:
        return False


def check_devices():
    con = connect()
    try:
        jobs, keep = [], set()
        for s in con.execute("SELECT * FROM sites").fetchall():
            for ip in filter(None, (s["devices"] or "").split(", ")):
                keep.add((s["id"], ip))
                jobs.append((s, ip))
        with ThreadPoolExecutor(20) as pool:
            results = list(pool.map(lambda j: device_up(j[0]["kind"], j[0]["ports"] or "", f"10.60.{j[0]['id']}.{j[1].split('.')[-1]}")
                                    if j[0]["online"] and j[0]["enabled"] else None, jobs))
        old = {(r["site_id"], r["ip"]): r["up"] for r in con.execute("SELECT * FROM devices")}
        now = int(time.time())
        for (s, ip), up in zip(jobs, results):
            up, was = None if up is None else int(up), old.get((s["id"], ip), -1)
            if up != was:
                con.execute("INSERT OR REPLACE INTO devices VALUES(?,?,?,?)", (s["id"], ip, up, now))
                if up is not None and was in (0, 1):
                    log(con, f"Device {ip} at {s['name']} {'is replying again' if up else 'stopped replying'}")
        for key in set(old) - keep:
            con.execute("DELETE FROM devices WHERE site_id=? AND ip=?", key)
        con.commit()
    finally:
        con.close()


def backup(con):
    folder = os.path.join(DATA, "backups")
    os.makedirs(folder, mode=0o700, exist_ok=True)
    path = os.path.join(folder, f"portal-{today()}.db")
    if not os.path.exists(path):
        out = sqlite3.connect(path)
        con.backup(out)
        out.close()
        for old in sorted(os.listdir(folder))[:-30]:
            os.unlink(os.path.join(folder, old))


def repeat(fn, seconds):
    while True:
        try:
            fn()
        except Exception as exc:                   # keep running; visible in journalctl
            poll_state["error"] = str(exc)
            print("poll error:", exc, file=sys.stderr, flush=True)
        time.sleep(seconds)


# ---------- security ----------
failures = {}


def is_public():
    """True when the visitor came from the internet through the HTTPS web server."""
    return request.remote_addr == "127.0.0.1" and "X-Real-IP" in request.headers


def visitor_ip():
    return request.headers.get("X-Real-IP", "?") if is_public() else request.remote_addr


class Sessions(SecureCookieSessionInterface):
    def get_cookie_secure(self, _app):
        return is_public()                         # HTTPS only, except inside the VPN


app.session_interface = Sessions()


def meta(con, key):
    row = con.execute("SELECT v FROM meta WHERE k=?", (key,)).fetchone()
    return row[0] if row else None


def totp(secret, step):
    digest = hmac.new(base64.b32decode(secret), step.to_bytes(8, "big"), hashlib.sha1).digest()
    at = digest[-1] & 15
    return f"{(int.from_bytes(digest[at:at + 4], 'big') & 0x7fffffff) % 1000000:06d}"


def check_code(con, code):
    """Return the time step of a valid, unused phone code, otherwise None."""
    secret, last, now = meta(con, "totp"), int(meta(con, "totp_last") or 0), int(time.time()) // 30
    for step in (now - 1, now, now + 1):
        if step > last and hmac.compare_digest(totp(secret, step).encode(), code.replace(" ", "").encode()):
            return step
    return None


def engineer_by_ip():
    """WireGuard guarantees the source address, so it identifies the engineer."""
    m = re.fullmatch(r"10\.50\.2\.(\d+)", request.remote_addr or "")
    return m and db().execute("SELECT * FROM engineers WHERE id=?", (int(m[1]),)).fetchone()


@app.before_request
def guard():
    if request.host.split(":")[0] not in HOSTS:
        abort(400)
    if is_public() and not meta(db(), "totp"):
        abort(403)                                 # never public without phone-code login
    if request.endpoint in ("register", "ingest"):             # setup files: checked by their token instead
        return None
    session.setdefault("csrf", secrets.token_hex(16))
    if request.method == "POST" and not secrets.compare_digest(request.form.get("csrf", ""), session["csrf"]):
        abort(400, "The page expired. Go back, refresh and try again.")
    if request.endpoint in ("login", "my", "static", "logo", "favicon") or session.get("admin"):
        return None
    if request.endpoint in ("engineer_manual", "cleanup") and engineer_by_ip():
        return None
    return redirect(url_for("my" if engineer_by_ip() else "login"))


@app.after_request
def headers(response):
    response.headers.setdefault("Cache-Control", "no-store")
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "same-origin"
    return response


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        ip, now = visitor_ip(), time.time()
        for old in [k for k, v in failures.items() if not v or now - v[-1] > 600]:
            del failures[old]
        failures[ip] = [t for t in failures.get(ip, []) if now - t < 600]
        saved, two_step = meta(db(), "password"), meta(db(), "totp")
        if len(failures[ip]) >= 5:
            flash("Too many attempts. Wait 10 minutes.")
        elif ((step := check_code(db(), field("code")) if two_step else 1) and saved
              and check_password_hash(saved, request.form.get("password", ""))):
            if two_step:
                db().execute("INSERT OR REPLACE INTO meta VALUES('totp_last', ?)", (str(step),))
            log(db(), f"Admin logged in from {ip}")
            db().commit()
            session.clear()
            session.update(admin=True, csrf=secrets.token_hex(16))
            session.permanent = True
            return redirect(url_for("home"))
        else:
            failures[ip].append(now)
            flash("Wrong password or code." if two_step else "Wrong password.")
    return page("login", two_step=meta(db(), "totp"))


@app.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ---------- pages ----------
def ago(ts):
    if not ts:
        return "never"
    s = int(time.time()) - ts
    for size, unit in ((86400, "day"), (3600, "hour"), (60, "minute")):
        if s >= size:
            n = s // size
            return f"{n} {unit}{'s' if n > 1 else ''} ago"
    return "just now"


def page(name, **kw):
    return render_template_string(PAGES["base"].replace("{{BODY}}", PAGES[name]), ago=ago, today=today(), pc_number=pc_number,
                                  when=lambda t: time.strftime("%d %b %Y %H:%M", time.localtime(t)), **kw)


def form_error(fn):
    @functools.wraps(fn)
    def inner(*a, **kw):
        try:
            return fn(*a, **kw)
        except sqlite3.IntegrityError:
            db().rollback()
            flash("That name is already used.")
        except (ValueError, RuntimeError, OSError) as exc:
            db().rollback()
            flash(str(exc))
        if request.method == "POST" and request.endpoint in ("site_new", "site"):
            return site_page(kw.get("sid"), request.form.to_dict())        # keep what was typed
        if request.method == "POST" and request.endpoint in ("engineer_new", "engineer"):
            return engineer_page(find("engineers", kw["eid"]) if kw else None, request.form.to_dict())
        return redirect(request.referrer or url_for("home"))
    return inner


def field(name, limit=200):
    return request.form.get(name, "").strip()[:limit]


def find(table, rid):
    row = db().execute(f"SELECT * FROM {table} WHERE id=?", (rid,)).fetchone()
    return row or abort(404)


def engineers_of(site_id):
    return [r[0] for r in db().execute(
        "SELECT engineer_id FROM access WHERE site_id=? UNION SELECT id FROM engineers WHERE active_site=?",
        (site_id, site_id))]


# ---------- PC registration ----------
# A PC makes its own key and sends only the public half. It connects once the admin approves it,
# which copies that public key to the engineer or remote module it belongs to.
def pc_number(pc):
    code = base64.b32encode(hashlib.sha256(pc["pubkey"].encode()).digest()).decode()
    return f"{pc['serial']}-{code[:4]}-{code[4:8]}"


def setup_token(table, row):
    """The code in a setup file that says which engineer or remote module it is for."""
    if not DOMAIN:
        raise ValueError("Run enable-public.sh on the server first. PCs register through its web address.")
    if row["token"]:
        return row["token"]
    token = secrets.token_hex(24)
    db().execute(f"UPDATE {table} SET token=? WHERE id=?", (token, row["id"]))
    db().commit()
    return token


@app.post("/register")
def register():
    token, key = field("token"), field("key")
    table, o = next(((t, r) for t in ("engineers", "sites")
                     for r in db().execute(f"SELECT * FROM {t} WHERE token=?", (token,))), (None, None))
    if not o or not o["enabled"] or (o["expires"] < today() if table == "engineers" else o["kind"] != "pc"):
        return {"error": "This setup file is no longer valid. Ask your administrator for a new one."}
    try:                                           # WireGuard would reject the whole configuration over one bad key
        valid = len(base64.b64decode(key)) == 32 and base64.b64encode(base64.b64decode(key)).decode() == key
    except ValueError:
        valid = False
    if not valid:
        return {"error": "The key from this PC is not valid. Run the setup file again."}
    mine = (table, o["id"])
    pc = db().execute("SELECT * FROM pcs WHERE pubkey=?", (key,)).fetchone()
    if pc and (pc["owner"], pc["owner_id"]) != mine or any(
            (t, r[0]) != mine for t in ("engineers", "sites") for r in db().execute(f"SELECT id FROM {t} WHERE pubkey=?", (key,))):
        return {"error": "This PC is already registered for someone else."}
    if not pc:
        if sum(w["owner"] == table and w["owner_id"] == o["id"] for w in waiting()) >= 5:
            return {"error": "Too many PCs are waiting for approval. Ask your administrator to remove some."}
        serial = re.sub(r"[^A-Za-z0-9]+", "-", field("serial", 24)).strip("-") or "PC"
        db().execute("INSERT INTO pcs(owner, owner_id, serial, name, pubkey, ip, created) VALUES(?,?,?,?,?,?,?)",
                     (*mine, serial, field("name", 40), key, visitor_ip(), int(time.time())))
        pc = db().execute("SELECT * FROM pcs WHERE pubkey=?", (key,)).fetchone()
        log(db(), f"PC {pc_number(pc)} asked to connect for {o['name']}")
        db().commit()
    return {"number": pc_number(pc), "approved": o["pubkey"] == key}


def waiting():
    return [w for t in ("engineers", "sites") for w in db().execute(
        f"SELECT p.*, o.name AS who FROM pcs p JOIN {t} o ON o.id=p.owner_id "
        "WHERE p.owner=? AND p.pubkey IS NOT o.pubkey", (t,))]


def pcs_of(table, rid):
    return db().execute("SELECT * FROM pcs WHERE owner=? AND owner_id=? ORDER BY id", (table, rid)).fetchall()


@app.post("/pc/<int:pid>/<any(approve, remove):what>")
@form_error
def pc_change(pid, what):
    pc = find("pcs", pid)
    table, o = pc["owner"], find(pc["owner"], pc["owner_id"])
    if what == "approve":
        db().execute("DELETE FROM pcs WHERE pubkey=? AND id<>?", (o["pubkey"], pid))      # the PC it replaces
        db().execute(f"UPDATE {table} SET pubkey=?, privkey=NULL WHERE id=?", (pc["pubkey"], o["id"]))
    else:
        db().execute("DELETE FROM pcs WHERE id=?", (pid,))
        db().execute(f"UPDATE {table} SET pubkey=NULL WHERE id=? AND pubkey=?", (o["id"], pc["pubkey"]))
    log(db(), f"PC {pc_number(pc)} {'approved' if what == 'approve' else 'removed'} for {o['name']}")
    db().commit()
    apply(db(), [o["id"]] if table == "engineers" else [])
    flash("PC approved. It can connect now." if what == "approve" else "PC removed. It can no longer connect.")
    return redirect(url_for("engineer", eid=o["id"]) if table == "engineers" else url_for("site", sid=o["id"]))


# ---------- remote modules, engineers and logs ----------
@app.get("/")
def home():
    sites = db().execute("SELECT * FROM sites ORDER BY client, name").fetchall()
    people = db().execute("SELECT e.*, s.name AS site FROM engineers e LEFT JOIN sites s ON s.id=e.active_site "
                          "ORDER BY e.name").fetchall()
    events = db().execute("SELECT * FROM events ORDER BY id DESC LIMIT 25").fetchall()
    devices = {}
    for d in db().execute("SELECT * FROM devices ORDER BY site_id, ip"):
        devices.setdefault(d["site_id"], []).append(d)
    return page("home", sites=sites, people=people, events=events, devices=devices, error=poll_state["error"], waiting=waiting(),
                outdated={e["id"] for e in people if file_outdated(e)})


def log_rows(table, stamp, columns=(), limit=-1):
    """Log rows matching the filters in the page address, newest first, and how many match in total."""
    where, args = ["1"], []
    for c in columns:
        if request.args.get(c):
            where.append(f"{c}=?")
            args.append(request.args[c])
    if table == "events" and request.args.get("q"):
        where.append("instr(lower(text), lower(?))")
        args.append(request.args["q"].strip())
    for name, op, extra in (("from", ">=", 0), ("to", "<", 1)):
        try:
            day = dt.date.fromisoformat(request.args.get(name, "")) + dt.timedelta(days=extra)
            args.append(int(time.mktime(day.timetuple())))
            where.append(f"{stamp}{op}?")
        except (ValueError, OverflowError):
            pass                                   # no date, or not a valid one
    sql = f"FROM {table} WHERE {' AND '.join(where)}"
    return (db().execute(f"SELECT * {sql} ORDER BY id DESC LIMIT ?", [*args, limit]).fetchall(),
            db().execute(f"SELECT count(*) {sql}", args).fetchone()[0])


def csv_file(name, head, rows):
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(head)
    for r in rows:                                 # leading ' stops Excel running text as a formula
        w.writerow([f"'{v}" if isinstance(v, str) and v[:1] in ("=", "+", "-", "@") else v for v in r])
    return Response(out.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename={name}"})


def stamp(t):
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(t)) if t else ""


@app.get("/log")
def connections():
    rows, total = log_rows("connections", "started", ("engineer", "site"), 500)
    names = {c: [r[0] for r in db().execute(f"SELECT DISTINCT {c} FROM connections WHERE {c}<>'' ORDER BY {c}")]
             for c in ("engineer", "site")}
    return page("log", rows=rows, total=total, names=names)


@app.get("/log.csv")
def connections_csv():
    rows, _ = log_rows("connections", "started", ("engineer", "site"))
    return csv_file("connection-log.csv", ["Engineer", "Remote module", "From address", "Connected", "Disconnected", "Minutes"],
                    [(r["engineer"], r["site"], r["address"], stamp(r["started"]), stamp(r["ended"]),
                      (r["ended"] - r["started"]) // 60 if r["ended"] else "") for r in rows])


@app.get("/activity")
def activity():
    rows, total = log_rows("events", "ts", limit=500)
    return page("activity", rows=rows, total=total)


@app.get("/activity.csv")
def activity_csv():
    return csv_file("activity-log.csv", ["Time", "Activity"], [(stamp(r["ts"]), r["text"]) for r in log_rows("events", "ts")[0]])


@app.get("/manual")
def manual():
    return page("manual")


@app.get("/engineer-manual")
def engineer_manual():
    return page("engineer_manual")


@app.get("/reset-manual")
def reset_manual():
    return page("reset_manual")


@app.get("/data-manual")
def data_manual():
    return page("data_manual")


def asset(name):
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), name), "rb") as f:
        return f.read()


@app.get("/logo.png")
def logo():
    return Response(asset("logo.png"), mimetype="image/png", headers={"Cache-Control": "max-age=86400"})


@app.get("/favicon.ico")
def favicon():
    return Response(asset("logo.ico"), mimetype="image/x-icon", headers={"Cache-Control": "max-age=86400"})


@app.get("/cleanup")
def cleanup():
    return download(generators.cleanup_script(ENDPOINT), "nexgenSupportCleanup.bat")


@app.get("/export.csv")
def export():
    rows = db().execute("SELECT id,name,kind,grp AS 'group',client,location,contact,phone,plc,serial,sim,lan,lan_ip,"
                        "devices,enabled,online,notes FROM sites ORDER BY id").fetchall()
    return csv_file("remote-modules.csv", rows[0].keys() if rows else [], rows)


def groups():
    return [r[0] for r in db().execute("SELECT DISTINCT grp FROM sites WHERE grp<>'' ORDER BY grp")]


def read_site_form(old=None):
    name = field("name", 30)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{1,23}", name):
        raise ValueError("Remote module name: 2-24 letters, numbers or dashes, with no spaces.")
    kind = "pc" if field("kind") == "pc" else "rut"
    try:
        lan = ipaddress.ip_network(field("lan"))
    except ValueError:
        raise ValueError("PLC network must look like 192.168.0.0/24.") from None
    if lan.version != 4 or lan.prefixlen != 24 or not lan.is_private:
        raise ValueError("PLC network must be a private /24, such as 192.168.0.0/24.")
    if any(lan.overlaps(ipaddress.ip_network(n)) for n in ("10.50.0.0/16", "10.60.0.0/16")):
        raise ValueError("That PLC network is reserved for the VPN.")

    def host(text):
        try:
            ip = ipaddress.ip_address(text)
        except ValueError:
            raise ValueError(f"{text!r} is not a valid IP address.") from None
        if ip not in lan or ip in (lan.network_address, lan.broadcast_address):
            raise ValueError(f"{ip} is not inside {lan}.")
        return str(ip)

    devices = list(dict.fromkeys(host(d) for d in re.split(r"[\s,]+", field("devices", 2000)) if d))
    ports = list(dict.fromkeys(p for p in re.split(r"[\s,]+", field("ports")) if p)) or ["102"]
    if not all(p.isdecimal() and 0 < int(p) < 65536 for p in ports):
        raise ValueError("Ports must be numbers, such as 102, 4840.")
    lan_ip = ""
    if kind == "rut":
        serial = field("serial")
        if not re.fullmatch(r"[0-9]{10}", serial):
            raise ValueError("RUT200 serial: type the 10 digits next to SERIAL on its label.")
        same = db().execute("SELECT name FROM sites WHERE kind='rut' AND serial=? AND id IS NOT ?",
                            (serial, old and old["id"])).fetchone()
        if same:
            raise ValueError(f"RUT200 {serial} is already registered as {same['name']}.")
        lan_ip = host(field("lan_ip"))
        if lan_ip in devices:
            raise ValueError("The RUT200 address is also in the device list. It must be a free address.")
    elif not devices:
        raise ValueError("For a customer PC, list at least one PLC address.")
    return dict(name=name, kind=kind, lan=str(lan), lan_ip=lan_ip, devices=", ".join(devices),
                ports=", ".join(ports), notes=field("notes", 2000),
                **{k: field(k) for k in ("grp", "client", "location", "contact", "phone", "plc", "serial", "sim")})


def site_page(sid=None, typed=None):
    if sid is None:
        return page("site", s=None, v=typed, rows=[], groups=groups(), webui="")
    s = find("sites", sid)
    status = {r["ip"]: r["up"] for r in db().execute("SELECT * FROM devices WHERE site_id=?", (sid,))}
    rows = [(d, f"10.60.{sid}.{d.split('.')[-1]}", s["online"] if d == s["lan_ip"] else status.get(d)) for d in
            ([s["lan_ip"]] if s["lan_ip"] else []) + [d for d in (s["devices"] or "").split(", ") if d]]
    webui = f"http://10.60.{sid}.{s['lan_ip'].split('.')[-1]}" if s["kind"] == "rut" and s["lan_ip"] else ""
    return page("site", s=s, v=typed or s, rows=rows, groups=groups(), owner=s, pcs=pcs_of("sites", sid), webui=webui)


@app.route("/site/new", methods=["GET", "POST"])
@form_error
def site_new():
    if request.method == "GET":
        return site_page()
    data = read_site_form()
    data["id"] = next_id(db(), "sites")
    db().execute(f"INSERT INTO sites({','.join(data)}) VALUES({','.join('?' * len(data))})", list(data.values()))
    log(db(), f"Remote module {data['name']} created")
    db().commit()
    return redirect(url_for("site", sid=data["id"]))


@app.route("/site/<int:sid>", methods=["GET", "POST"])
@form_error
def site(sid):
    s = find("sites", sid)
    if request.method == "GET":
        return site_page(sid)
    data = read_site_form(s)
    data["enabled"] = int(bool(field("enabled")))
    db().execute(f"UPDATE sites SET {','.join(k + '=?' for k in data)} WHERE id=?", [*data.values(), sid])
    if data["kind"] == "rut":
        db().execute("DELETE FROM pcs WHERE owner='sites' AND owner_id=?", (sid,))
    log(db(), f"Remote module {data['name']} updated")
    db().commit()
    apply(db(), engineers_of(sid))
    used = ("kind", "lan", "lan_ip") + (("name", "devices", "ports") if data["kind"] == "pc" else ())
    changed = any(s[k] != data[k] for k in used)
    flash("Saved. Network details changed, so download the setup file and run it on the remote module again." if changed and s["pubkey"] else "Saved.")
    if data["kind"] == "rut" and s["pubkey"] and s["serial"] and s["serial"] != data["serial"]:
        flash("The serial number changed. If this is a different RUT200, click Replace with a new key and run the new file on it.")
    return redirect(url_for("site", sid=sid))


def need_serial(s):
    if not s["serial"]:
        raise ValueError("Type the RUT200's serial number and save, then create or download the file.")


@app.post("/site/<int:sid>/setup")
@form_error
def site_setup(sid):
    s = find("sites", sid)
    if s["kind"] != "rut":
        abort(404)                                 # a PC makes its own key
    need_serial(s)
    priv, pub = new_keys()
    db().execute("UPDATE sites SET pubkey=?, privkey=? WHERE id=?", (pub, priv, sid))
    log(db(), f"New setup file created for remote module {s['name']}")
    db().commit()
    apply(db())
    return redirect(url_for("site_file", sid=sid))


@app.get("/site/<int:sid>/file")
@form_error
def site_file(sid):
    s = find("sites", sid)
    server = public_key(server_key())
    if s["kind"] == "pc":
        text = generators.pc_script(s, server, ENDPOINT, PORT, DOMAIN, setup_token("sites", s))
        return download(text, f"nexgenSupportSetup-{s['name']}.bat")
    if not s["privkey"]:
        abort(404)
    need_serial(s)
    return download(generators.rut_script(s, s["privkey"], server, ENDPOINT, PORT, mgmt_pubkey()), f"setup-{s['name']}.sh")


@app.post("/site/<int:sid>/delete")
@form_error
def site_delete(sid):
    s, people = find("sites", sid), engineers_of(sid)
    db().execute("DELETE FROM sites WHERE id=?", (sid,))
    db().execute("DELETE FROM pcs WHERE owner='sites' AND owner_id=?", (sid,))
    db().execute("DELETE FROM access WHERE site_id=?", (sid,))
    db().execute("UPDATE engineers SET active_site=NULL WHERE active_site=?", (sid,))
    log(db(), f"Remote module {s['name']} deleted")
    db().commit()
    apply(db(), people)
    return redirect(url_for("home"))


def read_engineer_form():
    name = field("name", 60)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 ._-]{1,59}", name):
        raise ValueError("Engineer name: use letters, numbers, spaces, dots or dashes.")
    try:
        expires = dt.date.fromisoformat(field("expires")).isoformat()
    except ValueError:
        raise ValueError("Choose an expiry date.") from None
    sites = {r[0] for r in db().execute("SELECT id FROM sites")} & {int(x) for x in request.form.getlist("sites") if x.isdecimal()}
    active = int(field("active_site")) if field("active_site").isdecimal() else None
    if active not in sites:
        active = min(sites, default=None)
    return dict(name=name, email=field("email"), phone=field("phone"), expires=expires,
                active_site=active), sites


def real_addresses(eid):
    """Real device addresses at every site this engineer may use."""
    ips = set()
    for s in db().execute("SELECT s.* FROM sites s JOIN access a ON a.site_id=s.id WHERE a.engineer_id=?", (eid,)):
        ips.update(filter(None, [s["lan_ip"], *(s["devices"] or "").split(", ")]))
    return sorted(ips, key=ipaddress.ip_address)


def file_outdated(e):
    """True if the engineer's last file lacks an address they now need ('ranges' holds what it contained)."""
    nets = [ipaddress.ip_network(r) for r in e["ranges"].split(", ") if r]
    return bool(e["pubkey"]) and any(not any(ipaddress.ip_address(ip) in n for n in nets) for ip in real_addresses(e["id"]))


def save_access(eid, sites):
    db().execute("DELETE FROM access WHERE engineer_id=?", (eid,))
    db().executemany("INSERT INTO access VALUES(?, ?)", [(eid, s) for s in sites])


def engineer_page(e, typed=None):
    sites = db().execute("SELECT * FROM sites ORDER BY client, name").fetchall()
    allowed = {r[0] for r in db().execute("SELECT site_id FROM access WHERE engineer_id=?", (e["id"],))} if e else set()
    v = typed or e
    if typed:
        allowed = {int(x) for x in request.form.getlist("sites") if x.isdecimal()}
        v["active_site"] = int(v["active_site"]) if v.get("active_site", "").isdecimal() else None
    default = (dt.date.today() + dt.timedelta(days=90)).isoformat()
    return page("engineer", e=e, v=v, sites=sites, allowed=allowed, default=default,
                outdated=bool(e) and file_outdated(e),
                owner=e, pcs=pcs_of("engineers", e["id"]) if e else [])


@app.route("/engineer/new", methods=["GET", "POST"])
@form_error
def engineer_new():
    if request.method == "GET":
        return engineer_page(None)
    data, sites = read_engineer_form()
    data.update(id=next_id(db(), "engineers"), ranges="")
    db().execute(f"INSERT INTO engineers({','.join(data)}) VALUES({','.join('?' * len(data))})", list(data.values()))
    save_access(data["id"], sites)
    log(db(), f"Engineer {data['name']} created, access until {data['expires']}")
    db().commit()
    return redirect(url_for("engineer", eid=data["id"]))


@app.route("/engineer/<int:eid>", methods=["GET", "POST"])
@form_error
def engineer(eid):
    e = find("engineers", eid)
    if request.method == "GET":
        return engineer_page(e)
    data, sites = read_engineer_form()
    data["enabled"] = int(bool(field("enabled")))
    db().execute(f"UPDATE engineers SET {','.join(k + '=?' for k in data)} WHERE id=?", [*data.values(), eid])
    save_access(eid, sites)
    log(db(), f"Engineer {data['name']} updated: {'enabled' if data['enabled'] else 'BLOCKED'}, until {data['expires']}")
    db().commit()
    apply(db(), [eid])
    flash("Saved and applied.")
    return redirect(url_for("engineer", eid=eid))


@app.get("/engineer/<int:eid>/setup")
@form_error
def engineer_file(eid):
    e, ips = find("engineers", eid), real_addresses(eid)
    if not ips:
        raise ValueError("Tick at least one remote module under Allowed and save, then download the file.")
    token = setup_token("engineers", e)
    db().execute("UPDATE engineers SET ranges=? WHERE id=?", (", ".join(ips), eid))
    db().commit()
    text = generators.engineer_setup(e, ips, public_key(server_key()), ENDPOINT, PORT, DOMAIN, token)
    name = re.sub(r"[^A-Za-z0-9]+", "-", e["name"]).strip("-")[:24]
    return download(text, f"nexgenSupportSetup-{name}.bat")


@app.post("/engineer/<int:eid>/delete")
@form_error
def engineer_delete(eid):
    e = find("engineers", eid)
    db().execute("DELETE FROM engineers WHERE id=?", (eid,))
    db().execute("DELETE FROM pcs WHERE owner='engineers' AND owner_id=?", (eid,))
    db().execute("DELETE FROM access WHERE engineer_id=?", (eid,))
    log(db(), f"Engineer {e['name']} deleted")
    db().commit()
    apply(db(), [eid])
    return redirect(url_for("home"))


@app.route("/my", methods=["GET", "POST"])
@form_error
def my():
    """Page for engineers: choose which allocated site the real PLC addresses lead to."""
    e = engineer_by_ip()
    if not e:
        return redirect(url_for("login"))
    sites = db().execute("SELECT s.* FROM sites s JOIN access a ON a.site_id=s.id WHERE a.engineer_id=? AND s.enabled=1 "
                         "ORDER BY s.client, s.name", (e["id"],)).fetchall()
    if request.method == "POST":
        chosen = next((s for s in sites if str(s["id"]) == field("site")), None) or abort(403)
        db().execute("UPDATE engineers SET active_site=? WHERE id=?", (chosen["id"], e["id"]))
        log(db(), f"Engineer {e['name']} selected remote module {chosen['name']}")
        db().commit()
        apply(db(), [e["id"]])
        return redirect(url_for("my"))
    return page("my", e=e, sites=sites)


def sparkline(series):
    pts = [(r["ts"], r["value"]) for r in series if r["value"] is not None]
    if len(pts) < 2:
        return ""
    w, h = 640, 140
    ys = [v for _, v in pts]
    xs = [t for t, _ in pts]
    lo, hi = min(ys), max(ys)
    span = (hi - lo) or 1
    x0, dx = min(xs), (max(xs) - min(xs)) or 1
    def px(t):
        return round((t - x0) / dx * (w - 16) + 8, 1)
    def py(v):
        return round(h - 10 - (v - lo) / span * (h - 28), 1)
    d = " ".join(("M" if i == 0 else "L") + f"{px(t)},{py(v)}" for i, (t, v) in enumerate(pts))
    return (f'<svg viewBox="0 0 {w} {h}" preserveAspectRatio="none" style="width:100%;height:150px;'
            f'border:1px solid var(--line);border-radius:6px;background:#fff">'
            f'<path d="{d}" fill="none" stroke="var(--accent)" stroke-width="2"/></svg>')


@app.post("/ingest")
def ingest():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        body = request.form.to_dict()
    token = str(body.get("token", "")).strip()
    site = db().execute("SELECT * FROM sites WHERE token=?", (token,)).fetchone() if token else None
    if not site or not site["enabled"]:
        return {"error": "This data token is not valid."}, 403
    data = body.get("data")
    if isinstance(data, str):
        try:
            data = json.loads(data)
        except ValueError:
            data = None
    top_ts = int(body.get("ts") or time.time())
    samples = []                                   # normalise to a list of (timestamp, {name: value})
    if isinstance(data, dict) and data:
        samples = [(top_ts, data)]
    elif isinstance(data, list):                   # buffered high-speed data: many timestamped samples
        for item in data[:5000]:
            if not isinstance(item, dict) or not item:
                continue
            it = dict(item)
            raw = it.pop("ts", None)
            vals = it.pop("values", None)
            if not isinstance(vals, dict):
                vals = it                          # any remaining keys are name -> value
            try:
                sts = int(raw) if raw is not None else top_ts
            except (TypeError, ValueError):
                sts = top_ts
            if vals:
                samples.append((sts, vals))
    if not samples:
        return {"error": 'Send {"token":...,"machine":...,"data":{"name":value}} or a list of samples.'}, 400
    mname = (str(body.get("machine", "")).strip() or "default")[:60]
    m = db().execute("SELECT * FROM machines WHERE site_id=? AND name=?", (site["id"], mname)).fetchone()
    if not m:
        db().execute("INSERT INTO machines(site_id, name, created) VALUES(?,?,?)", (site["id"], mname, int(time.time())))
        m = db().execute("SELECT * FROM machines WHERE site_id=? AND name=?", (site["id"], mname)).fetchone()
        log(db(), f"Data: new machine {mname} at {site['name']}")
    tags = {}                                      # cache tag rows by name across samples
    stored = 0
    for sts, vals in samples:
        for name, val in list(vals.items())[:300]:
            name = str(name).strip()[:60]
            if not name:
                continue
            tag = tags.get(name)
            if not tag:
                tag = db().execute("SELECT * FROM tags WHERE machine_id=? AND name=?", (m["id"], name)).fetchone()
                if not tag:
                    db().execute("INSERT INTO tags(machine_id, name) VALUES(?,?)", (m["id"], name))
                    tag = db().execute("SELECT * FROM tags WHERE machine_id=? AND name=?", (m["id"], name)).fetchone()
                tags[name] = tag
            num, txt = None, None
            try:
                num = float(val)
            except (TypeError, ValueError):
                txt = str(val)[:120]
            db().execute("INSERT INTO readings(machine_id, tag_id, ts, value, txt) VALUES(?,?,?,?,?)",
                         (m["id"], tag["id"], sts, num, txt))
            stored += 1
    db().commit()
    return {"ok": True, "stored": stored}


@app.route("/machines", methods=["GET", "POST"])
@form_error
def machines():
    if request.method == "POST":
        site = db().execute("SELECT * FROM sites WHERE id=?", (int(field("site_id") or 0),)).fetchone() or abort(400)
        name = field("name", 60)
        if not name:
            raise ValueError("Type a machine name.")
        db().execute("INSERT INTO machines(site_id, name, endpoint, interval, created) VALUES(?,?,?,?,?)",
                     (site["id"], name, field("endpoint", 200), max(5, min(86400, int(field("interval") or 60))), int(time.time())))
        log(db(), f"Data: machine {name} added at {site['name']}")
        db().commit()
        return redirect(url_for("machines"))
    rows = db().execute(
        "SELECT m.*, s.name AS site, s.client, "
        "(SELECT COUNT(*) FROM tags t WHERE t.machine_id=m.id) AS tags, "
        "(SELECT MAX(ts) FROM readings r WHERE r.machine_id=m.id) AS last "
        "FROM machines m JOIN sites s ON s.id=m.site_id ORDER BY s.client, s.name, m.name").fetchall()
    sites = db().execute("SELECT id, name, client FROM sites ORDER BY client, name").fetchall()
    return page("machines", rows=rows, sites=sites)


@app.route("/machine/<int:mid>", methods=["GET", "POST"])
@form_error
def machine(mid):
    m = find("machines", mid)
    if request.method == "POST":
        db().execute("UPDATE machines SET name=?, endpoint=?, interval=?, enabled=? WHERE id=?",
                     (field("name", 60) or m["name"], field("endpoint", 200),
                      max(5, min(86400, int(field("interval") or m["interval"]))), 1 if field("enabled") else 0, mid))
        db().commit()
        return redirect(url_for("machine", mid=mid))
    site = find("sites", m["site_id"])
    tags = db().execute(
        "SELECT t.*, "
        "(SELECT value FROM readings r WHERE r.tag_id=t.id ORDER BY ts DESC LIMIT 1) AS last_value, "
        "(SELECT txt FROM readings r WHERE r.tag_id=t.id ORDER BY ts DESC LIMIT 1) AS last_txt, "
        "(SELECT MAX(ts) FROM readings r WHERE r.tag_id=t.id) AS last_ts "
        "FROM tags t WHERE t.machine_id=? ORDER BY t.name", (mid,)).fetchall()
    return page("machine", m=m, site=site, tags=tags, token=setup_token("sites", site),
                ingest_url=f"http://10.50.0.1:{WEB}/ingest")


@app.post("/machine/<int:mid>/tag")
@form_error
def add_tag(mid):
    find("machines", mid)
    name = field("name", 60)
    if not name:
        raise ValueError("Type a tag name.")
    db().execute("INSERT INTO tags(machine_id, name, node, unit) VALUES(?,?,?,?)",
                 (mid, name, field("node", 120), field("unit", 20)))
    db().commit()
    return redirect(url_for("machine", mid=mid))


@app.post("/tag/<int:tid>/delete")
@form_error
def del_tag(tid):
    t = find("tags", tid)
    db().execute("DELETE FROM tags WHERE id=?", (tid,))
    db().execute("DELETE FROM readings WHERE tag_id=?", (tid,))
    db().commit()
    return redirect(url_for("machine", mid=t["machine_id"]))


@app.post("/machine/<int:mid>/delete")
@form_error
def del_machine(mid):
    find("machines", mid)
    db().execute("DELETE FROM readings WHERE machine_id=?", (mid,))
    db().execute("DELETE FROM tags WHERE machine_id=?", (mid,))
    db().execute("DELETE FROM machines WHERE id=?", (mid,))
    db().commit()
    return redirect(url_for("machines"))


@app.get("/data")
def data():
    machine_list = db().execute(
        "SELECT m.id, m.name, s.name AS site, s.client FROM machines m JOIN sites s ON s.id=m.site_id "
        "ORDER BY s.client, s.name, m.name").fetchall()
    mid = request.args.get("m", type=int) or (machine_list[0]["id"] if machine_list else None)
    sel = next((x for x in machine_list if x["id"] == mid), None)
    tags, summary, series, tag_id = [], [], [], request.args.get("tag", type=int)
    if sel:
        tags = db().execute("SELECT * FROM tags WHERE machine_id=? ORDER BY name", (mid,)).fetchall()
        day = int(time.time()) - 86400
        for t in tags:
            r = db().execute("SELECT COUNT(value) n, MIN(value) lo, MAX(value) hi, AVG(value) avg "
                             "FROM readings WHERE tag_id=? AND ts>=?", (t["id"], day)).fetchone()
            last = db().execute("SELECT value, txt, ts FROM readings WHERE tag_id=? ORDER BY ts DESC LIMIT 1",
                                (t["id"],)).fetchone()
            summary.append((t, r, last))
        if not tag_id and tags:
            tag_id = tags[0]["id"]
        if tag_id:
            series = db().execute("SELECT ts, value FROM readings WHERE tag_id=? AND value IS NOT NULL "
                                  "ORDER BY ts DESC LIMIT 300", (tag_id,)).fetchall()[::-1]
    return page("data", machines=machine_list, sel=sel, tags=tags, summary=summary,
                tag_id=tag_id, series=series, spark=sparkline(series))


@app.get("/data/<int:mid>.csv")
def data_csv(mid):
    m = find("machines", mid)
    rows = db().execute("SELECT r.ts, t.name, r.value, r.txt FROM readings r JOIN tags t ON t.id=r.tag_id "
                        "WHERE r.machine_id=? ORDER BY r.ts DESC LIMIT 100000", (mid,)).fetchall()
    return csv_file(f"{m['name']}-data.csv", ["Time", "Tag", "Value", "Text"],
                    [(stamp(r["ts"]), r["name"], r["value"], r["txt"]) for r in rows])


def opc_tunnel_addr(site_id, ip):
    return f"10.60.{site_id}.{ip.split('.')[-1]}"


def opc_browse_endpoint(endpoint):
    """Connect to a PLC's OPC UA server from the VPS and return its address space as a tree."""
    import socket
    from urllib.parse import urlparse
    endpoint = (endpoint or "").strip()
    u = urlparse(endpoint if "://" in endpoint else "opc.tcp://" + endpoint)
    host, port = u.hostname, (u.port or 4840)
    if not host:
        return {"error": "Enter an address like opc.tcp://10.60.1.1:4840"}
    try:
        socket.create_connection((host, port), timeout=4).close()
    except OSError as e:
        return {"error": f"Cannot reach {host}:{port} over the tunnel. Check the PLC is on, that OPC UA is enabled on it, "
                         f"and that port {port} is open on the remote module. ({e})"}
    try:
        from asyncua.sync import Client
        from asyncua import ua
    except Exception:
        return {"error": "The OPC UA library is not installed on the server yet. Install it on the VPS "
                         "(apt-get install -y python3-asyncua, or pip3 install asyncua) and restart the portal."}
    kinds = {ua.NodeIdType.Numeric: "i", ua.NodeIdType.String: "s", ua.NodeIdType.Guid: "g", ua.NodeIdType.ByteString: "b"}

    def fmt(nid):
        return f"ns={nid.NamespaceIndex};{kinds.get(nid.NodeIdType, 's')}={nid.Identifier}"

    seen = [0]

    def walk(node, depth):
        if depth > 6 or seen[0] > 1500:
            return []
        out = []
        try:
            children = node.get_children()
        except Exception:
            return out
        for ch in children:
            if seen[0] > 1500:
                break
            seen[0] += 1
            try:
                cls = ch.read_node_class()
                name = ch.read_browse_name().Name
            except Exception:
                continue
            item = {"name": name, "node": fmt(ch.nodeid), "var": cls == ua.NodeClass.Variable, "children": []}
            if item["var"]:
                try:
                    item["value"] = str(ch.read_value())[:60]
                except Exception:
                    item["value"] = ""
            else:
                item["children"] = walk(ch, depth + 1)
            out.append(item)
        return out

    client = Client(url=u.geturl(), timeout=8)
    try:
        client.connect()
    except Exception as e:
        return {"error": f"Reached {host}:{port}, but the OPC UA handshake failed: {e}"}
    try:
        tree = walk(client.nodes.objects, 0)
    except Exception as e:
        return {"error": f"Connected, but reading the address space failed: {e}"}
    finally:
        try:
            client.disconnect()
        except Exception:
            pass
    return {"ok": True, "tree": tree, "endpoint": u.geturl(), "count": seen[0]}


@app.get("/opc-test")
def opc_test():
    sites = db().execute("SELECT id, name, client, devices, lan_ip FROM sites ORDER BY client, name").fetchall()
    smap = {}
    for s in sites:
        devs = ([s["lan_ip"]] if s["lan_ip"] else []) + [d for d in (s["devices"] or "").split(", ") if d]
        seen, uniq = set(), []
        for d in devs:
            if d not in seen:
                seen.add(d)
                uniq.append({"ip": d, "addr": opc_tunnel_addr(s["id"], d)})
        smap[s["id"]] = {"name": s["name"], "devices": uniq}
    machines = db().execute("SELECT m.id, m.name, s.name AS site FROM machines m JOIN sites s ON s.id=m.site_id "
                            "ORDER BY s.name, m.name").fetchall()
    return page("opc_test", sites=sites, machines=machines, smap=smap)


@app.post("/opc/browse")
def opc_browse():
    return opc_browse_endpoint(field("endpoint", 300))


@app.post("/machine/<int:mid>/tags")
def add_tags(mid):
    find("machines", mid)
    try:
        items = json.loads(field("tags", 50000) or "[]")
    except ValueError:
        return {"error": "Could not read the selected tags."}, 400
    if not isinstance(items, list):
        return {"error": "Could not read the selected tags."}, 400
    added = 0
    for it in items[:300]:
        if not isinstance(it, dict):
            continue
        node = str(it.get("node", "")).strip()[:120]
        name = (str(it.get("name", "")).strip() or node)[:60]
        if not name:
            continue
        cur = db().execute("INSERT OR IGNORE INTO tags(machine_id, name, node, unit) VALUES(?,?,?,?)",
                           (mid, name, node, str(it.get("unit", "")).strip()[:20]))
        added += cur.rowcount
    if added:
        log(db(), f"Data: {added} tag(s) added from OPC UA browse")
        db().commit()
    return {"ok": True, "added": added}


def ping_addr(addr):
    """ICMP-ping an address from the server. Returns {ok, ms}."""
    import subprocess
    import platform
    win = platform.system() == "Windows"
    cmd = ["ping", "-n" if win else "-c", "1", "-w", "2000" if win else "2", addr]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=6)
    except Exception as e:
        return {"ok": False, "error": str(e)}
    m = re.search(r"time[=<]\s*([\d.]+)\s*ms", r.stdout)
    return {"ok": r.returncode == 0 and "unreachable" not in r.stdout.lower(), "ms": m.group(1) if m else None}


def tcp_open(addr, port):
    import socket
    try:
        socket.create_connection((addr, port), timeout=3).close()
        return True
    except OSError:
        return False


@app.post("/site/<int:sid>/ping")
def site_ping(sid):
    find("sites", sid)
    ip = field("ip", 40)
    if ip.count(".") != 3 or any(not p.isdigit() or int(p) > 255 for p in ip.split(".")):
        return {"error": "Enter a device IP like 192.168.0.5"}
    addr = f"10.60.{sid}.{ip.split('.')[-1]}"
    out = {"ip": ip, "addr": addr, **ping_addr(addr)}
    port = field("port", 6)
    if port:
        if port.isdigit() and 1 <= int(port) <= 65535:
            out["port"], out["port_open"] = int(port), tcp_open(addr, int(port))
        else:
            out["port_error"] = "port must be 1-65535"
    return out


def rut_ssh(sid, remote_cmd, input_text=None, timeout=25):
    """Run a shell command on remote module <sid>'s RUT200 over the tunnel. Returns {ok, out, err, code}."""
    if DRY:
        DRY_LOG.append((("rut_ssh", int(sid), remote_cmd), input_text))
        return {"ok": True, "out": "(dry run)", "err": "", "code": 0}
    args = ["ssh", "-i", MGMTKEY, "-o", "IdentitiesOnly=yes", "-o", "StrictHostKeyChecking=accept-new",
            "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", f"root@10.50.1.{int(sid)}", remote_cmd]
    try:
        p = subprocess.run(args, input=input_text, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"ok": False, "out": "", "err": f"No reply from the RUT200 within {timeout}s. Is it online?", "code": -1}
    except Exception as e:
        return {"ok": False, "out": "", "err": str(e), "code": -1}
    return {"ok": p.returncode == 0, "out": p.stdout.strip(), "err": p.stderr.strip(), "code": p.returncode}


def opc_prepare(mid):
    """Collect everything needed to configure OPC collection on a RUT200, or return {'error': ...}."""
    from urllib.parse import urlparse
    m = find("machines", mid)
    site = find("sites", m["site_id"])
    if site["kind"] != "rut":
        return {"error": "This remote module is a customer PC, not a RUT200. Set up collection on the PC itself."}
    ep = (m["endpoint"] or "").strip()
    u = urlparse(ep if "://" in ep else "opc.tcp://" + ep)
    if not u.hostname:
        return {"error": "Set the machine's OPC UA address first, for example opc.tcp://192.168.0.1:4840."}
    rows = db().execute("SELECT name, node FROM tags WHERE machine_id=? AND node IS NOT NULL AND node!='' "
                        "ORDER BY name", (mid,)).fetchall()
    nodes = [(r["name"], r["node"]) for r in rows]
    if not nodes:
        return {"error": "Add at least one tag with an OPC UA node before pushing the config."}
    bad = [v for pair in nodes for v in pair] + [u.geturl(), m["name"]]
    if any(("'" in v or "\n" in v or "\r" in v or "\x00" in v) for v in bad):
        return {"error": "A tag name, node or address contains a character that is not allowed (a quote or line break). Fix it and try again."}
    token = setup_token("sites", site)
    ingest = f"http://10.50.0.1:{WEB}/ingest"
    script = generators.rut_opc_script(mid, u.geturl(), nodes, ingest, token, m["name"], m["interval"])
    return {"site": site, "machine": m, "script": script, "endpoint": u.geturl(), "ingest": ingest, "tags": len(nodes)}


@app.post("/machine/<int:mid>/opc/preview")
def opc_preview(mid):
    p = opc_prepare(mid)
    if "error" in p:
        return p
    return {"ok": True, "script": p["script"], "endpoint": p["endpoint"], "ingest": p["ingest"], "tags": p["tags"]}


@app.post("/machine/<int:mid>/opc/check")
def opc_check(mid):
    m = find("machines", mid)
    site = find("sites", m["site_id"])
    if site["kind"] != "rut":
        return {"error": "This remote module is a customer PC, not a RUT200."}
    if not site["online"]:
        return {"error": "The remote module is offline, so the RUT200 cannot be reached right now."}
    probe = ("echo '## installed packages (OPC / Data to Server) ##'; "
             "opkg list-installed 2>/dev/null | grep -iE 'opc|data.?sender|data.?to.?server|modbus' "
             "|| echo '(none found - the package may still need installing)'; "
             "echo; echo '## opcua_client config ##'; uci show opcua_client 2>/dev/null || echo '(no opcua_client config)'; "
             "echo; echo '## data_sender config ##'; uci show data_sender 2>/dev/null || echo '(no data_sender config)'")
    r = rut_ssh(site["id"], probe, timeout=25)
    return {"ok": r["ok"], "out": (r["out"] or r["err"] or "(no output)")}


@app.post("/machine/<int:mid>/opc/apply")
def opc_apply(mid):
    p = opc_prepare(mid)
    if "error" in p:
        return p
    if not p["site"]["online"]:
        return {"error": "The remote module is offline, so the RUT200 cannot be reached right now."}
    r = rut_ssh(p["site"]["id"], "sh -s", input_text=p["script"], timeout=40)
    applied = "NEXGEN_OPC_DONE" in r["out"]
    out = (r["out"] + (("\n" + r["err"]) if r["err"] else "")).strip()
    log(db(), f"Data: OPC config {'pushed to' if applied else 'push attempted on'} RUT200 for machine {p['machine']['name']}")
    db().commit()
    return {"ok": applied, "out": out or "(no output)"}


@app.post("/machine/<int:mid>/opc/remove")
def opc_remove(mid):
    m = find("machines", mid)
    site = find("sites", m["site_id"])
    if site["kind"] != "rut":
        return {"error": "This remote module is a customer PC, not a RUT200."}
    if not site["online"]:
        return {"error": "The remote module is offline, so the RUT200 cannot be reached right now."}
    name = f"nexgen_{mid}"
    script = "\n".join([f"uci -q delete opcua_client.{name}", f"uci -q delete data_sender.{name}_in",
                         f"uci -q delete data_sender.{name}", "uci commit opcua_client", "uci commit data_sender",
                         "/etc/init.d/opcua_client restart 2>/dev/null || true",
                         "/etc/init.d/data_sender restart 2>/dev/null || true", "echo NEXGEN_OPC_REMOVED"])
    r = rut_ssh(site["id"], "sh -s", input_text=script, timeout=30)
    ok = "NEXGEN_OPC_REMOVED" in r["out"]
    log(db(), f"Data: OPC config removed from RUT200 for machine {m['name']}")
    db().commit()
    return {"ok": ok, "out": (r["out"] or r["err"] or "(no output)")}


def download(text, filename):
    return Response(text, mimetype="application/octet-stream",
                    headers={"Content-Disposition": f"attachment; filename={filename}", "Cache-Control": "no-store"})


def setup_2fa():
    secret = base64.b32encode(secrets.token_bytes(20)).decode()
    link = f"otpauth://totp/Remote%20Modules:admin?secret={secret}&issuer=Remote%20Modules"
    print("Scan this with Google Authenticator or Microsoft Authenticator on your phone:")
    subprocess.run(["qrencode", "-t", "ANSIUTF8"], input=link, text=True, check=False)
    print("Or type this key into the app:", secret)
    while True:
        code = input("Enter the 6-digit code from the app: ").replace(" ", "").strip()
        now = int(time.time()) // 30               # read the clock after the code is typed
        offset = next((n for n in sorted(range(-240, 241), key=abs) if totp(secret, now + n) == code), None)
        if offset is not None and abs(offset) <= 1:
            break
        if offset is None:
            print("That code did not match. Check that you are using the newest 'Remote Modules' entry in the app.")
        else:
            print(f"The phone and server clocks differ by about {abs(offset) * 30} seconds. Set the phone's time to automatic.")
    con = connect()
    con.execute("INSERT OR REPLACE INTO meta VALUES('totp', ?)", (secret,))
    con.execute("DELETE FROM meta WHERE k='totp_last'")
    con.commit()
    print(chr(27) + "[2J" + chr(27) + "[3J" + chr(27) + "[H" + "Phone-code login is on.")   # clears the key from the screen


def main():
    init_db()
    if sys.argv[1:2] == ["rut"] and len(sys.argv) >= 3:   # run a command on a RUT200 over the tunnel, e.g. app.py rut 1 reboot
        os.execvp("ssh", ["ssh", "-i", MGMTKEY, "-o", "IdentitiesOnly=yes", "-o", "StrictHostKeyChecking=accept-new",
                          "-o", "ConnectTimeout=10", f"root@10.50.1.{int(sys.argv[2])}", *sys.argv[3:]])
    if sys.argv[1:] == ["has-2fa"]:
        sys.exit(0 if meta(connect(), "totp") else 1)
    if sys.argv[1:] == ["setup-2fa"]:
        return setup_2fa()
    if sys.argv[1:] == ["set-password"]:
        password = sys.stdin.readline().strip()
        if len(password) < 10:
            sys.exit("Use at least 10 characters.")
        con = connect()
        con.execute("INSERT OR REPLACE INTO meta VALUES('password', ?)", (generate_password_hash(password),))
        con.commit()
        print("Password saved.")
        return
    from waitress import serve
    threading.Thread(target=repeat, args=(poll_once, 30), daemon=True).start()
    threading.Thread(target=repeat, args=(check_devices, 60), daemon=True).start()
    serve(app, listen=f"127.0.0.1:{WEB} 10.50.0.1:{WEB} 10.10.10.254:{WEB}", threads=8)


if __name__ == "__main__":
    main()
