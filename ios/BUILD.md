# Building the iPhone app

The Xcode project is generated from `project.yml` with [XcodeGen](https://github.com/yonaskolb/XcodeGen). Signing keys and App Store Connect API keys are **not** in this repository.

- Bundle ID: `net.akadventure.fairbanksweather`
- Display name: Fairbanks Weather
- Version: 1.4.0 (build 1)
- Minimum iOS: 17.0
- Widget extension: `net.akadventure.fairbanksweather.widgets`
- App Group (enable after enrollment): `group.net.akadventure.fairbanksweather`

## Simulator (no Apple Developer account)

```bash
cd ios
xcodegen generate
xcodebuild -scheme FairbanksWeather -destination 'platform=iOS Simulator,name=iPhone 27.2' -configuration Debug -derivedDataPath build/DerivedData CODE_SIGNING_ALLOWED=NO build
xcodebuild -scheme FairbanksWeather -destination 'platform=iOS Simulator,name=iPhone 27.2' -configuration Debug -derivedDataPath build/DerivedData CODE_SIGNING_ALLOWED=NO test
```

Use any installed iPhone simulator name from `xcrun simctl list devices available`.

Install and launch:

```bash
xcrun simctl install booted "build/DerivedData/Build/Products/Debug-iphonesimulator/Fairbanks Weather.app"
xcrun simctl launch booted net.akadventure.fairbanksweather
```

The checked-in `FairbanksWeather.xcodeproj` can be opened in Xcode. Re-run `xcodegen generate` after editing `project.yml`.

## After the owner enrolls in the Apple Developer Program

These steps need the paid account. Nothing here can be finished until then.

1. Enroll at [developer.apple.com/programs](https://developer.apple.com/programs/) as Chena Web Works and AI Solutions. Note the **Team ID**.
2. In Certificates, Identifiers & Profiles, register:
   - App ID `net.akadventure.fairbanksweather` with App Groups and WidgetKit
   - App ID `net.akadventure.fairbanksweather.widgets` with App Groups
   - App Group `group.net.akadventure.fairbanksweather` assigned to both IDs
3. In App Store Connect, create the app **Fairbanks Weather** with that bundle ID, SKU `fairbanksweather`, primary language English (U.S.).
4. Create an App Store Connect API key (Users and Access → Integrations → App Store Connect API) with App Manager access. Download the `.p8` once. Store it outside the repo.
5. Copy `ExportOptions.plist.example` to `ExportOptions.plist` and put the Team ID in `teamID`. Do not commit the filled file if it ever contains secrets (the example has none).
6. Archive and upload with environment variables only:

```bash
export DEVELOPMENT_TEAM=YOURTEAMID
export APP_STORE_CONNECT_KEY_ID=XXXXXXXXXX
export APP_STORE_CONNECT_ISSUER_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
export APP_STORE_CONNECT_KEY_PATH="$HOME/private/AuthKey_XXXXXXXXXX.p8"

cd ios
xcodegen generate
./scripts/archive-and-upload.sh
```

`scripts/archive-and-upload.sh` reads those variables, archives a signed Release build, exports an App Store IPA, and uploads with `xcrun altool` or `xcrun iTMSTransporter`. Fastlane is optional: `bundle exec fastlane ios beta` uses the same variables (`ios/fastlane/Fastfile`).

7. In App Store Connect, fill the listing from `store/ios/` (icon, screenshots, name, subtitle, description, keywords, privacy policy URL `https://akadventure.net/fairbanks-weather/privacy/`). Complete the privacy questionnaire using `store/ios/privacy-labels.md`. Submit for review after TestFlight.

## Privacy

See `PrivacyInfo.xcprivacy` in the app and widget targets, and `store/ios/privacy-labels.md`.
