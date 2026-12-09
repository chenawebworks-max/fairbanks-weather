#!/usr/bin/env python3
"""Read-only APRS-IS listener for personal / citizen weather stations near Fairbanks.

Connects (read-only, passcode -1, as a normal receive-only client) to
  - the CWOP network's own server (cwop.aprs.net), which carries Citizen Weather Observer
    Program stations, and
  - the public APRS-IS core network (noam.aprs2.net), which carries amateur-radio APRS
    weather stations,
each with a server-side radius filter (r/lat/lon/km) so only local packets are sent.
It keeps the latest weather report per station and writes STATE/aprs-wx.json every 60 s.
refresh.py reads that file every 15 minutes. One persistent connection per network is the
polite way to use APRS-IS (no polling, no repeated logins).
"""
import json, math, os, re, socket, sys, threading, time

STATE = os.environ.get("FBXW_STATE", "/opt/fbx-weather/state")
OUTFILE = os.path.join(STATE, "aprs-wx.json")
CENTER = (64.8378, -147.7164)
RADIUS_KM = 72
KEEP_S = 6 * 3600
HOSTS = [("cwop", "cwop.aprs.net", 14580), ("aprsis", "noam.aprs2.net", 14580)]
LOGIN = "user N0CALL pass -1 vers fbxweather-fairbanks 1.0 filter r/%.4f/%.4f/%d\r\n" % (CENTER[0], CENTER[1], RADIUS_KM)

lock = threading.Lock()
stations = {}      # id -> dict

def miles(a1, o1, a2, o2):
    p1, p2 = math.radians(a1), math.radians(a2)
    dl = math.radians(o2 - o1)
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 3958.8 * math.asin(math.sqrt(h))

POS = re.compile(r"^(\d{2})(\d{2}\.\d{2})([NS])(.)(\d{3})(\d{2}\.\d{2})([EW])(.)(.*)$", re.S)

def _b91(s):
    v = 0
    for ch in s: v = v * 91 + (ord(ch) - 33)
    return v

def parse_position(body):
    """body begins right after the data-type char (and timestamp, if any). Returns lat, lon, sym, rest."""
    m = POS.match(body)
    if m:
        lat = int(m.group(1)) + float(m.group(2)) / 60.0
        lon = int(m.group(5)) + float(m.group(6)) / 60.0
        if m.group(3) == "S": lat = -lat
        if m.group(7) == "W": lon = -lon
        return lat, lon, m.group(8), m.group(9)
    if len(body) >= 13 and not body[0].isdigit():       # compressed
        try:
            lat = 90 - _b91(body[1:5]) / 380926.0
            lon = -180 + _b91(body[5:9]) / 190463.0
            return lat, lon, body[9], body[12:]
        except Exception:
            return None
    return None

def wx_fields(rest):
    d = {}
    m = re.match(r"^(\d{3}|\.{3}|\s{3})/(\d{3}|\.{3}|\s{3})", rest)
    if m:
        if m.group(1).isdigit(): d["wind_dir"] = int(m.group(1))
        if m.group(2).isdigit(): d["wind_mph"] = int(m.group(2))
        rest = rest[m.end():]
    for key, pat, conv in (("gust_mph", r"g(\d{3})", int), ("temp_f", r"t(-\d{2}|\d{3})", int),
                           ("humidity", r"h(\d{2})", int), ("pressure_mb", r"b(\d{5})", lambda v: int(v) / 10.0)):
        m = re.search(pat, rest)
        if m:
            d[key] = conv(m.group(1))
    if d.get("humidity") == 0: d["humidity"] = 100    # APRS: h00 means 100 %
    return d

def handle(line, net):
    if not line or line[0] == "#": return
    try:
        head, payload = line.split(":", 1)
        src = head.split(">", 1)[0].strip().upper()
    except ValueError:
        return
    if not payload or not src: return
    dt = payload[0]
    if dt in "!=":
        pos = parse_position(payload[1:])
    elif dt in "/@":
        pos = parse_position(payload[8:])
    else:
        return
    if not pos: return
    lat, lon, sym, rest = pos
    if sym != "_": return                    # only weather-station symbol
    wx = wx_fields(rest)
    if "temp_f" not in wx and not wx: return
    if miles(CENTER[0], CENTER[1], lat, lon) > RADIUS_KM / 1.609 + 3: return
    now = time.time()
    with lock:
        r = stations.setdefault(src, {"id": src, "first": now})
        r.update({"lat": round(lat, 5), "lon": round(lon, 5), "seen": now, "net": net, "reports": r.get("reports", 0) + 1})
        for k, v in wx.items(): r[k] = v
        if "temp_f" in wx: r["temp_time"] = now
        elif "temp_time" in r and now - r["temp_time"] > 1800:
            r.pop("temp_f", None)            # a report without temperature: don't keep an old value forever

def save():
    now = time.time()
    with lock:
        for k in [k for k, v in stations.items() if now - v.get("seen", 0) > KEEP_S]:
            del stations[k]
        out = {"written": now, "stations": list(stations.values())}
    os.makedirs(STATE, exist_ok=True)
    tmp = OUTFILE + ".tmp"
    json.dump(out, open(tmp, "w"))
    os.replace(tmp, OUTFILE)

def load():
    try:
        j = json.load(open(OUTFILE))
        with lock:
            for r in j.get("stations", []): stations[r["id"]] = r
    except Exception:
        pass

def listen(net, host, port):
    backoff = 5
    while True:
        try:
            s = socket.create_connection((host, port), timeout=20)
            s.settimeout(90)
            s.recv(256)
            s.sendall(LOGIN.encode())
            print(time.strftime("%F %T"), net, "connected", host, flush=True)
            backoff = 5
            buf = b""
            while True:
                d = s.recv(8192)
                if not d: break
                buf += d
                while b"\n" in buf:
                    ln, buf = buf.split(b"\n", 1)
                    try: handle(ln.decode("latin1").strip(), net)
                    except Exception as e: print("parse", repr(e), flush=True)
        except Exception as e:
            print(time.strftime("%F %T"), net, "disconnected:", repr(e), flush=True)
        time.sleep(backoff)
        backoff = min(backoff * 2, 300)

def ensure_running(app_dir, state_dir, log=print):
    """Called from refresh.py (cron, every 15 min): start the listener if it is not running."""
    import subprocess
    pidf = os.path.join(state_dir, "aprs-listener.pid")
    try:
        pid = int(open(pidf).read().strip())
        with open("/proc/%d/cmdline" % pid, "rb") as f:
            if b"aprs_listener" in f.read():
                return pid
    except Exception:
        pass
    logf = os.path.join(state_dir, "aprs-listener.log")
    try:
        if os.path.getsize(logf) > 200_000: os.replace(logf, logf + ".1")
    except OSError:
        pass
    out = open(logf, "ab")
    p = subprocess.Popen([sys.executable, os.path.join(app_dir, "aprs_listener.py")], stdin=subprocess.DEVNULL,
                         stdout=out, stderr=subprocess.STDOUT, start_new_session=True, close_fds=True,
                         env=dict(os.environ, FBXW_STATE=state_dir))
    open(pidf, "w").write(str(p.pid))
    log("aprs_listener started pid", p.pid)
    return p.pid

def main():
    load()
    for net, host, port in HOSTS:
        threading.Thread(target=listen, args=(net, host, port), daemon=True).start()
    while True:
        time.sleep(60)
        try: save()
        except Exception as e: print("save", repr(e), flush=True)

if __name__ == "__main__":
    main()
