import math, datetime as dt
from zoneinfo import ZoneInfo
AK = ZoneInfo("America/Anchorage")
def _jd(d):
    y, m = d.year, d.month
    if m <= 2: y -= 1; m += 12
    A = y // 100; B = 2 - A + A // 4
    return int(365.25 * (y + 4716)) + int(30.6001 * (m + 1)) + d.day + B - 1524.5

def sun(lat, lon, day):
    """NOAA sunrise/sunset equations for a local calendar date. Times returned in AK time."""
    T = (_jd(day) - 2451545.0) / 36525.0
    L0 = (280.46646 + T * (36000.76983 + T * 0.0003032)) % 360
    M = 357.52911 + T * (35999.05029 - 0.0001537 * T)
    e = 0.016708634 - T * (0.000042037 + 0.0000001267 * T)
    Mr = math.radians(M)
    C = (math.sin(Mr) * (1.914602 - T * (0.004817 + 0.000014 * T)) + math.sin(2 * Mr) * (0.019993 - 0.000101 * T)
         + math.sin(3 * Mr) * 0.000289)
    omega = 125.04 - 1934.136 * T
    lam = L0 + C - 0.00569 - 0.00478 * math.sin(math.radians(omega))
    eps0 = 23 + (26 + (21.448 - T * (46.815 + T * (0.00059 - T * 0.001813))) / 60) / 60
    eps = eps0 + 0.00256 * math.cos(math.radians(omega))
    decl = math.degrees(math.asin(math.sin(math.radians(eps)) * math.sin(math.radians(lam))))
    y = math.tan(math.radians(eps / 2)) ** 2
    L0r = math.radians(L0)
    eqt = 4 * math.degrees(y * math.sin(2 * L0r) - 2 * e * math.sin(Mr) + 4 * e * y * math.sin(Mr) * math.cos(2 * L0r)
                           - 0.5 * y * y * math.sin(4 * L0r) - 1.25 * e * e * math.sin(2 * Mr))
    latr = math.radians(lat); dr = math.radians(decl)
    cosH = math.cos(math.radians(90.833)) / (math.cos(latr) * math.cos(dr)) - math.tan(latr) * math.tan(dr)
    base = dt.datetime(day.year, day.month, day.day, tzinfo=dt.timezone.utc)
    noon = base + dt.timedelta(minutes=720 - 4 * lon - eqt)
    if cosH > 1: return {"polar": "night"}
    if cosH < -1: return {"polar": "day"}
    H = math.degrees(math.acos(cosH))
    rise = (noon - dt.timedelta(minutes=4 * H)).astimezone(AK)
    sset = (noon + dt.timedelta(minutes=4 * H)).astimezone(AK)
    # astro dawn/dusk (-18 deg)
    out = {"sunrise": rise, "sunset": sset, "daylight_min": (sset - rise).total_seconds() / 60}
    for name, zen in (("astro", 108.0),):
        c = math.cos(math.radians(zen)) / (math.cos(latr) * math.cos(dr)) - math.tan(latr) * math.tan(dr)
        if -1 <= c <= 1:
            h = math.degrees(math.acos(c))
            out[name + "_dawn"] = (noon - dt.timedelta(minutes=4 * h)).astimezone(AK)
            out[name + "_dusk"] = (noon + dt.timedelta(minutes=4 * h)).astimezone(AK)
    return out
