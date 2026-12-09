#!/usr/bin/env bash
# Publish a Fairbanks Weather Android release.
#   tools/publish-release.sh <version> <apk path> [changelog file]
# Steps: GitHub release (+APK asset), stable and versioned APKs on akadventure.net, and apps/latest.json
# (the version manifest the in-app update checker reads). latest.json is written LAST and only after the
# server copies of the APK match the local SHA-256, so the manifest never points at a missing or half-written APK.
# Needs GITHUB_TOKEN in the environment (never printed). Run from anywhere.
set -euo pipefail
VER="${1:?version, e.g. 1.3.11}"; APK="${2:?path to signed apk}"; CL="${3:-}"
REPO="chenawebworks-max/fairbanks-weather"
KEY=/home/box/.ssh/satphone_ed25519
SSH="ssh -i $KEY -o IdentitiesOnly=yes -o BatchMode=yes"
SCP="scp -i $KEY -o IdentitiesOnly=yes -o BatchMode=yes"
BT="$HOME/android/sdk/build-tools/36.0.0"

SHA=$(sha256sum "$APK" | cut -d' ' -f1)
SIZE=$(stat -c %s "$APK")
BADGE=$("$BT/aapt2" dump badging "$APK" | sed -n 1p)
CODE=$(sed -n "s/.*versionCode='\([0-9]*\)'.*/\1/p" <<<"$BADGE")
NAME=$(sed -n "s/.*versionName='\([^']*\)'.*/\1/p" <<<"$BADGE")
[ "$NAME" = "$VER" ] || { echo "APK versionName ($NAME) does not match $VER"; exit 1; }
echo "APK $NAME (versionCode $CODE) sha256 $SHA size $SIZE"

# 1) GitHub release with the APK
NOTES=$(mktemp)
if [ -n "$CL" ]; then cp "$CL" "$NOTES"; else echo "Fairbanks Weather $VER" > "$NOTES"; fi
python3 - "$VER" "$APK" "$NOTES" <<'PY'
import os, sys, json, urllib.request
ver, apk, notes = sys.argv[1:4]
T = os.environ["GITHUB_TOKEN"]; R = "chenawebworks-max/fairbanks-weather"
def call(url, data=None, method=None, ctype=None):
    h = {"Authorization": "Bearer " + T, "Accept": "application/vnd.github+json", "User-Agent": "cwwk"}
    if ctype: h["Content-Type"] = ctype
    return json.load(urllib.request.urlopen(urllib.request.Request(url, data=data, method=method, headers=h)))
try:
    rel = call(f"https://api.github.com/repos/{R}/releases/tags/v{ver}")
except Exception:
    rel = call(f"https://api.github.com/repos/{R}/releases", json.dumps({"tag_name": f"v{ver}", "target_commitish": "main", "name": f"Fairbanks Weather {ver}", "body": open(notes).read()}).encode(), "POST", "application/json")
name = f"fairbanks-weather-{ver}.apk"
if not any(a["name"] == name for a in rel.get("assets", [])):
    call(f"https://uploads.github.com/repos/{R}/releases/{rel['id']}/assets?name={name}", open(apk, "rb").read(), "POST", "application/vnd.android.package-archive")
print("GitHub release:", rel["html_url"])
PY
rm -f "$NOTES"

# 2) stable + versioned APK on the server (atomic rename), then verify
$SCP -q "$APK" root@107.174.244.72:/srv/www/akadventure/apps/.fw-new-a.tmp
$SSH root@107.174.244.72 "cd /srv/www/akadventure/apps && cp .fw-new-a.tmp .fw-new-b.tmp && chown www-data:www-data .fw-new-a.tmp .fw-new-b.tmp && chmod 644 .fw-new-a.tmp .fw-new-b.tmp && mv .fw-new-a.tmp fairbanks-weather-$VER.apk && mv .fw-new-b.tmp fairbanks-weather.apk"
for u in fairbanks-weather.apk "fairbanks-weather-$VER.apk"; do
  got=$(curl -sL "https://akadventure.net/apps/$u" | sha256sum | cut -d' ' -f1)
  [ "$got" = "$SHA" ] || { echo "server copy $u differs ($got); latest.json NOT updated"; exit 1; }
done
echo "server APKs verified"

# 3) latest.json (written last, atomically)
MF=$(mktemp)
python3 - "$VER" "$CODE" "$SHA" "$SIZE" "${CL:-}" > "$MF" <<'PY'
import json, sys, datetime as dt
ver, code, sha, size, cl = sys.argv[1:6]
items = []
if cl:
    for line in open(cl, encoding="utf-8"):
        t = line.strip()
        if t.startswith(("- ", "* ", "• ")): items.append(t[2:].strip())
json.dump({
    "app": "Fairbanks Weather", "package": "net.akadventure.fairbanksweather",
    "versionCode": int(code), "versionName": ver,
    "apkUrl": "https://akadventure.net/apps/fairbanks-weather.apk",
    "versionedApkUrl": f"https://akadventure.net/apps/fairbanks-weather-{ver}.apk",
    "sha256": sha, "sizeBytes": int(size),
    "releasePage": f"https://github.com/chenawebworks-max/fairbanks-weather/releases/tag/v{ver}",
    "released": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
    "changelog": items,
}, sys.stdout, indent=2, ensure_ascii=False)
print()
PY
$SCP -q "$MF" root@107.174.244.72:/srv/www/akadventure/apps/.latest.tmp
$SSH root@107.174.244.72 'cd /srv/www/akadventure/apps && chown www-data:www-data .latest.tmp && chmod 644 .latest.tmp && mv .latest.tmp latest.json'
rm -f "$MF"
echo "latest.json:"; curl -sL https://akadventure.net/apps/latest.json
