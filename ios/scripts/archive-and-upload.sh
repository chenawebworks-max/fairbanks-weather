#!/bin/bash
# Archive, export, and upload Fairbanks Weather. Secrets come from the environment only.
set -euo pipefail
cd "$(dirname "$0")/.."

: "${DEVELOPMENT_TEAM:?Set DEVELOPMENT_TEAM to the Apple Team ID}"
: "${APP_STORE_CONNECT_KEY_ID:?Set APP_STORE_CONNECT_KEY_ID}"
: "${APP_STORE_CONNECT_ISSUER_ID:?Set APP_STORE_CONNECT_ISSUER_ID}"
: "${APP_STORE_CONNECT_KEY_PATH:?Set APP_STORE_CONNECT_KEY_PATH to the AuthKey .p8 file}"

if [[ ! -f "$APP_STORE_CONNECT_KEY_PATH" ]]; then
  echo "API key file not found: $APP_STORE_CONNECT_KEY_PATH" >&2
  exit 1
fi

if command -v xcodegen >/dev/null; then
  xcodegen generate
fi

ARCHIVE="$PWD/build/FairbanksWeather.xcarchive"
EXPORT="$PWD/build/export"
OPTS="$PWD/build/ExportOptions.plist"

sed "s/TEAMID_FROM_ENV/${DEVELOPMENT_TEAM}/" ExportOptions.plist.example > "$OPTS"

xcodebuild -scheme FairbanksWeather -configuration Release \
  -destination 'generic/platform=iOS' \
  -archivePath "$ARCHIVE" \
  DEVELOPMENT_TEAM="$DEVELOPMENT_TEAM" \
  CODE_SIGNING_ALLOWED=YES \
  CODE_SIGNING_REQUIRED=YES \
  CODE_SIGN_STYLE=Automatic \
  archive

xcodebuild -exportArchive \
  -archivePath "$ARCHIVE" \
  -exportPath "$EXPORT" \
  -exportOptionsPlist "$OPTS" \
  -allowProvisioningUpdates \
  -authenticationKeyPath "$APP_STORE_CONNECT_KEY_PATH" \
  -authenticationKeyID "$APP_STORE_CONNECT_KEY_ID" \
  -authenticationKeyIssuerID "$APP_STORE_CONNECT_ISSUER_ID"

IPA=$(ls "$EXPORT"/*.ipa | head -n 1)
xcrun altool --upload-app --type ios --file "$IPA" \
  --api-key "$APP_STORE_CONNECT_KEY_ID" \
  --api-issuer "$APP_STORE_CONNECT_ISSUER_ID" \
  --p8-file-path "$APP_STORE_CONNECT_KEY_PATH"

echo "Uploaded $IPA"
