# App Store privacy labels — Fairbanks Weather iOS 1.4.0

Privacy policy: https://akadventure.net/fairbanks-weather/privacy/

## Tracking

No. The app does not track users across apps or websites, and it does not use the Advertising Identifier.

## Data collected

**None**, for App Store privacy-label purposes, if “collect” means transmitting data off the device to the developer or a partner.

Details for the questionnaire:

| Data type | Collected? | Notes |
| --- | --- | --- |
| Location | No | Used on device only when the user taps **Near me** on the station map. The app does not send coordinates to akadventure.net. Apple MapKit may receive map-tile requests from the device, which is Apple’s service. |
| Contact info, identifiers, usage, diagnostics | No | No accounts, analytics SDK, ads, or crash reporter. |
| User content | No | Recent airport searches stay in on-device UserDefaults. |

The app does contact:

- `akadventure.net` for `data.json`, `widget.json`, webcam stills, and the aviation lookup API. Those requests carry a User-Agent and the airport id or search text the user typed. They do not include a device identifier from this app.
- `itunes.apple.com` on launch to read the App Store version for this bundle ID. The request sends the bundle ID only.
- Apple MapKit for the station map and flight-plan route.

## PrivacyInfo.xcprivacy

- `NSPrivacyTracking`: false
- Required-reason APIs: UserDefaults (`CA92.1`, app preferences and cached settings) and file timestamps (`C617.1`, webcam cache files inside the app container)

## iOS-specific notes for the shared privacy page

A separate change is adding `https://akadventure.net/fairbanks-weather/privacy/` for the Android release. The iOS app links to that same URL. The page should also say, for iPhone:

- The iPhone app may ask for location when you tap **Near me** on the station map. Location stays on the iPhone and is used only to center the map.
- On launch, the iPhone app asks Apple’s App Store (`itunes.apple.com`) whether a newer version of Fairbanks Weather is listed. That check sends the app’s bundle ID, not your name or location. If the phone is offline or the app is not yet on the App Store, the check is skipped.
- Home Screen and Lock Screen widgets download the same public weather JSON as the app.
- The station map uses Apple Maps.
