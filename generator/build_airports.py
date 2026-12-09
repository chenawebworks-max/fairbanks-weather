"""Build the compact airport list used by the airport search (OurAirports, public domain)."""
import csv, json, sys
src, out = sys.argv[1], sys.argv[2]
rows = []
for x in csv.DictReader(open(src, encoding="utf-8")):
    c, t = x["iso_country"], x["type"]
    if t not in ("large_airport", "medium_airport", "small_airport", "seaplane_base"):
        continue
    if c == "CA" and t not in ("large_airport", "medium_airport"):
        continue
    if c not in ("US", "CA"):
        continue
    gps = (x["gps_code"] or x["icao_code"] or "").strip().upper()
    local = (x["local_code"] or "").strip().upper()
    ident = (x["ident"] or "").strip().upper()
    icao = gps if len(gps) == 4 and gps.isalpha() else (x["icao_code"].strip().upper() if len(x["icao_code"].strip()) == 4 else "")
    faa = local or (ident if c == "US" else "")
    iata = (x["iata_code"] or "").strip().upper()
    if not (icao or faa):
        continue
    reg = x["iso_region"].split("-")[-1]
    rows.append([icao, faa, iata, x["name"].strip(), x["municipality"].strip(), reg, round(float(x["latitude_deg"]), 4),
                 round(float(x["longitude_deg"]), 4), int(float(x["elevation_ft"])) if x["elevation_ft"] else None,
                 {"large_airport": 3, "medium_airport": 2, "small_airport": 1, "seaplane_base": 0}[t], 1 if x["scheduled_service"] == "yes" else 0])
rows.sort(key=lambda r: (-r[10], -r[9], r[0] or r[1]))
json.dump({"fields": ["icao", "faa", "iata", "name", "city", "state", "lat", "lon", "elev", "size", "sched"], "rows": rows,
           "source": "OurAirports (public domain), ourairports.com"}, open(out, "w"), separators=(",", ":"), ensure_ascii=False)
print(len(rows))
