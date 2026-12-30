# Fairbanks Weather

**by [Chena Web Works](https://chenawebworks.com)**

Fairbanks, Alaska weather for Android (app and home-screen widgets) and iPhone (home-screen web app). Current conditions, the hourly and 7-day forecast, NWS alerts, and an aurora outlook built for Interior Alaska — including nights when a modest Kp is already worth a look.

Live site: [akadventure.net/fairbanks-weather](https://akadventure.net/fairbanks-weather/)

## Screenshots

Screenshots are mobile-sized captures of the live web page and iPhone web app (v1.3.11), which share the app's layout and features. The Android home-screen widgets are shown further down.

### Main screen and forecast

<img src="screenshots/images/app-main-1.3.11.png" alt="Fairbanks Weather: current conditions at Fairbanks Intl Airport with the hourly strip and the start of Coldest right now" width="300" />

<img src="screenshots/images/app-forecast-1.3.11.png" alt="7-day forecast with weather icons and period details" width="300" />

<img src="screenshots/images/iphone-app-1.3.11.png" alt="iPhone home-screen web app: current conditions, aurora forecast, next hours and an NWS alert" width="300" />

### Coldest spots and estimated temperatures for outlying areas

<img src="screenshots/images/estimates-coldest-1.3.11.png" alt="Coldest right now list with rows marked Estimate, such as Two Rivers, Fox and Ester, each with its station count and range" width="300" />

<img src="screenshots/images/estimates-areas-1.3.11.png" alt="Around Fairbanks area cards: Fox shows an estimate from 19 nearby stations with dropped stations, range, spread and confidence" width="300" />

### Home stations and station map

<img src="screenshots/images/home-stations-1.3.11.png" alt="Home stations list turned on, with public personal weather stations labeled unofficial with their source and age, and a Map button" width="300" />

<img src="screenshots/images/station-map-1.3.11.png" alt="Station map with color-coded temperature markers for home and official stations, a legend, and a Near me button" width="300" />

### Live webcams

<img src="screenshots/images/webcams-1.3.11.png" alt="Live webcams card with the FAA WeatherCam still for Fairbanks Intl, looking northeast" width="300" />

### Aviation: PAFA card, airport search, flight plan and TFRs

<img src="screenshots/images/aviation-section-1.3.11.png" alt="Aviation section (in v1.3.11 it sat after the webcams; from v1.3.12 it is just below the 7-day forecast): the PAFA aviation card with flight category, METAR, TAF and NOTAM flags, and the Other airports and flight plan card" width="300" />

<img src="screenshots/images/airport-search-1.3.11.png" alt="Airport search autocomplete for the text anchor, listing PANC, PAMR, PAED and other airports" width="300" />

<img src="screenshots/images/airport-weather-tfr-1.3.11.png" alt="Airport weather for Nenana (PANN) with METAR, TAF summary, NOTAMs, NWS alerts, Alaska AIRMETs, a TFR flag and PIREPs" width="300" />

<img src="screenshots/images/flight-plan-1.3.11.png" alt="Flight plan PANN to PAFA: distance, course, time en route, and the route map with the route line and a TFR outline" width="300" />

<img src="screenshots/images/flight-plan-tfr-1.3.11.png" alt="Flight plan Along the route section listing a security TFR near the origin and along the route, with effective times and altitudes" width="300" />

<img src="screenshots/images/aviation-toggle-1.3.11.png" alt="Display options at the bottom of the page with the Show aviation section switch" width="300" />

### Android widgets

<img src="screenshots/widget-small.png" alt="Small home-screen widget" width="200" />

<img src="screenshots/widget-aurora-strong.png" alt="Medium widget on a strong aurora night, with Kp dial and viewing chance" width="360" />

<img src="screenshots/widget-aurora-quiet.png" alt="Medium widget on a quieter night" width="360" />

<img src="screenshots/widget-large.png" alt="Large widget with current conditions, hourly strip, and 7-day forecast" width="400" />

<img src="screenshots/widget-4x1-aurora-strong.png" alt="4x1 wide widget with temperature, Kp, and aurora outlook" width="480" />

## Features

- **Current conditions** from Fairbanks International Airport (PAFA)
- **Hourly forecast**
- **7-day forecast** with weather icons and aligned high and low temperatures
- **NWS alerts**
- **Aurora** Kp dial and Fairbanks viewing chance (Low, Fair, Good, Great)
- **Coldest spots** around the Fairbanks area, including estimated temperatures for outlying areas
- **Estimated temperatures for outlying areas** (v1.3.10): Fox, Ester, Salcha, Two Rivers, Chena Hot Springs Rd, Chena Ridge and Harding Lake have no live station of their own, so the app averages nearby official and personal stations. It looks within 8 miles (widening to 12, then 15) and needs at least 3 usable stations. It drops readings older than 2 hours, stations more than 400 ft above or below the area's elevation (ridges sit above the winter inversion), and outliers (modified z-score using the median absolute deviation). The result is shown as an estimate with a station count, such as "~-0.6°F (est. from 19 nearby stations)", with the number dropped, range, spread and a confidence hint. With fewer than 3 usable stations the area shows the nearest station instead.
- **Home stations** (v1.3.7, optional, off by default): about 87 public personal weather stations within about 44 miles of Fairbanks from CWOP, amateur-radio APRS and the Ambient Weather Network, each labeled unofficial with its source and the age of its last report
- **Station map** (v1.3.8): an interactive map of home and official stations with color-coded temperature markers (home stations are dashed circles, official stations are squares). Tap a marker for details, or use **Near me**. Built with Leaflet and OpenStreetMap.
- **Live webcams** (v1.3.5): FAA WeatherCams for Fairbanks Intl and Eielson and the Poker Flat all-sky camera. Tap a picture to enlarge it. Frames are cached, so the last saved image shows if you are offline.
- **Aviation** (v1.3.6, v1.3.9, v1.3.11, v1.3.12), just below the 7-day forecast, with a switch to show or hide it (on by default):
  - **PAFA aviation card**: flight category (VFR, MVFR, IFR or LIFR), decoded METAR, TAF summary and active NOTAM count with closure and outage flags; tap for details
  - **Airport search**: any US airport by ICAO or FAA id, name or city, with autocomplete and recent searches. Shows the flight category, METAR, TAF, NOTAMs, PIREPs, NWS alerts and TFRs near the airport
  - **Simple flight plan**: origin, destination, optional waypoints, departure time and cruise speed. Returns the great-circle distance, course and time en route, a route map, weather and NOTAMs at both ends, and alerts along the route, with a green/yellow/red summary
  - **TFRs**: active and upcoming Temporary Flight Restrictions within 30 nm of an airport, and at the origin, destination and within 20 nm of a flight plan route, drawn on the route map, with NOTAM id, type, times (Alaska time), altitude range and area
  - Not for flight planning; get an official briefing (1-800-WX-BRIEF / 1800wxbrief.com)
- **In-app update checker** (v1.3.11, sideload Android APK): the sideload app checks `https://akadventure.net/apps/latest.json` on launch (at most once a day) and in Settings, shows an "Update available" banner, and Settings has **Check for updates** and **Update now**. Update now downloads the new APK with a progress bar, checks its SHA-256 and signing certificate, and opens the Android installer for you to confirm. Nothing installs by itself.
- **Google Play updates** (v1.4.0, Play build): the Play flavor checks for updates on every app start with the Google Play In-App Updates API. Normal updates use the flexible flow; high-priority updates (Play priority 4 or 5) use the immediate flow. The Play build does not download or install APKs and does not request `REQUEST_INSTALL_PACKAGES`.
- **Air quality**
- **Daylight**
- **Android widgets** in small, medium, large, and 4×1 sizes
- **iPhone home-screen app** via Safari (Add to Home Screen)

## Download

### Android

**What's new in 1.3.12:** the **aviation section** (PAFA METAR/TAF/NOTAM card and "Other airports & flight plan") now sits **just below the 7-day forecast** in the Android app, on the web page and in the iPhone web app. The "Show aviation section" switch works as before (on by default, and your saved choice is kept).

<img src="screenshots/images/aviation-below-7day-1.3.12.png" alt="iPhone web app: the end of the 7-day forecast followed directly by the PAFA aviation card and Other airports and flight plan" width="300" />

**What's new in 1.3.11:** an **update checker** in the Android app (the app is sideloaded, not on Google Play). On launch (at most once a day) and whenever Settings is opened, the app reads `https://akadventure.net/apps/latest.json` and compares `versionCode` with the installed build. If a newer version exists, a small dismissible banner on the main screen says "Update available: vX", and Settings shows an **Update now** button. Settings and the update screen also have **Check for updates** and a link to the GitHub releases page as a manual fallback. Update now downloads the APK with a progress bar, checks its SHA-256 against the manifest and checks that it is signed with the same certificate, then opens the Android installer. Android asks you to confirm the install; nothing installs by itself. If the phone has not allowed this app to install apps, the app explains and opens that setting (returning after allowing it continues), and it offers the browser download page if the installer cannot be opened. The manifest is generated by `tools/publish-release.sh`.

Also in 1.3.11: the aviation section (PAFA card, airport search and flight plan) moved lower, after the webcams, and a switch turns it on or off (default on): at the bottom of the web page and iPhone web app under Display options, and in the Android app's Settings. **TFRs:** the airport view lists active and upcoming Temporary Flight Restrictions within 30 nm of the airport, and the flight plan flags TFRs at the origin, destination and within 20 nm of the route, adds them to the red/yellow/green summary and draws their outlines on the route map. Each TFR shows its NOTAM id, type, effective and expiry times (Alaska time), altitude range and area. Source: FAA TFR data (tfr.faa.gov list and per-TFR XML), cached server-side.

**What's new in 1.3.10:** **Estimated temperatures for outlying areas** (Fox, Ester, Salcha, Two Rivers, Chena Hot Springs Rd, Chena Ridge, Harding Lake) that have no live station of their own. For each area the publisher averages nearby official and personal (CWOP, APRS, Ambient) stations after removing bad ones: stations within 8 mi (widening to 12, then 15 mi until at least 3 usable stations are found), readings older than 2 hours dropped, stations whose known elevation differs from the area's by more than 400 ft dropped (ridges sit above the winter inversion), then outliers dropped by modified z-score (MAD, |z| > 3.5, with a 1 F MAD floor). The estimate is the mean of what remains, shown as "~-0.3°F (est. from 21 nearby stations)" with the station count, number dropped, range, spread and a confidence hint. With fewer than 3 usable stations the area keeps the nearest-station display. Estimates appear in the Coldest list and the area cards on the web page, the iPhone web app (which also gets an Around Fairbanks card) and the Android app. The algorithm is in `generator/regional.py`.

**What's new in 1.3.9:** an **Other airports & flight plan** card (web page, iPhone web app and Android app) under the PAFA card. Search any US airport by ICAO or FAA id (PAFA, FAI, PANC, 2AK) or by name or city, with autocomplete and recent searches kept on the device. The airport view shows the flight category, decoded and raw METAR, TAF, active NOTAMs (closures and nav outages flagged), NWS alerts and nearby pilot reports; airports without a METAR or TAF fall back to the nearest reporting station. **Create flight plan** takes an origin, a destination, optional waypoints, a departure time and a cruise speed, and returns the great-circle distance, course and time en route, a route map, weather and NOTAMs at both ends (with the TAF for the departure and arrival times), NWS alerts at each airport, SIGMETs, CWAs and G-AIRMETs near the route, and a green/yellow/red summary. **Not for flight planning; get an official briefing (1-800-WX-BRIEF / 1800wxbrief.com).** Lookups go through a small cached, rate-limited server endpoint (`web/api/av.php` + `generator/avapi.py`). Alaska SIGMET and AIRMET outlines are not in the Aviation Weather Center feed, so for Alaska the plan says AIRMETs are active and points to the Alaska Aviation Weather Unit. Airport list: OurAirports (public domain); NOTAMs: FreeFlightMap; weather: NOAA Aviation Weather Center; alerts: NWS.

**What's new in 1.3.8:** a **Map** button in the Home stations section (web page, iPhone web app and Android app) opens an interactive map of the home stations and the official stations. Each marker shows the temperature, color-coded from cold to warm; home stations are dashed circles and official stations are squares. Tap a marker for its name, temperature, source and the age of its last report, with an Unofficial or Official label. **Near me** centers the map on your location, and the default view covers the 44-mile radius around Fairbanks. The map uses Leaflet (self-hosted) with OpenStreetMap tiles.

**1.3.7:** the **Home stations** option now lists every public personal weather station within about 44 miles of downtown Fairbanks (about 90 instead of 3): CWOP and amateur-radio APRS stations plus public Ambient Weather Network stations, each labeled unofficial with its source and the age of its last report. Readings older than 2 hours and obviously bad readings are left out. The Coldest right now card shows the 15 coldest and a tap opens the full list. The web page and iPhone web app got the same update.

**1.3.6:** a **PAFA aviation card** near the top of the app (and on the web page and iPhone web app): flight category (VFR, MVFR, IFR or LIFR), decoded METAR, a TAF summary and the active NOTAM count with closure and outage flags. Tap it for the raw and decoded METAR, recent observations, the full TAF by period, and every active PAFA NOTAM. METAR and TAF come from the NOAA Aviation Weather Center; NOTAMs come from FreeFlightMap (FAA NOTAM data). Not for flight planning; use official sources.

**1.3.5:** the Android app now has a **Live webcams** card with the same camera stills as the website (FAA WeatherCams for Fairbanks Intl and Eielson, and the Poker Flat all-sky camera). Tap a picture to enlarge it; the link under each picture opens the official camera. The explore.org aurora cam and Alaska 511 road cameras are listed as links. Frames are cached, so the last saved image shows if you are offline.

Install the signed APK from the latest GitHub Release (v1.3.12):

- [fairbanks-weather-1.3.12.apk](https://github.com/chenawebworks-max/fairbanks-weather/releases/download/v1.3.12/fairbanks-weather-1.3.12.apk)
- Mirror: [akadventure.net/apps/fairbanks-weather.apk](https://akadventure.net/apps/fairbanks-weather.apk)
- Release page: [v1.3.12](https://github.com/chenawebworks-max/fairbanks-weather/releases/tag/v1.3.12)

**SHA-256** of `fairbanks-weather-1.3.12.apk`:

```
20bc1cd5a8196c4d06cc8791079e744c012863e4b47abddf2611d7082664bbda
```

**Signing certificate SHA-256:**

```
4793a611cfa51303a2cd035206aa844be175a6261b7c4ead2855c34b134f0cb8
```

> **Updating from 1.3.1 or earlier: uninstall the old app first.** Versions 1.1 through 1.3.1 have a bug that can make widgets request weather data over and over. 1.3.2 and later fix it, but they are signed with a new certificate, so Android won't install them over an older version. Uninstall Fairbanks Weather, install 1.3.3, then add your widgets again. 1.3.3 installs over 1.3.2, 1.3.4 installs over 1.3.3, 1.3.5 installs over 1.3.4, 1.3.6 installs over 1.3.5, 1.3.7 installs over 1.3.6, 1.3.8 installs over 1.3.7, 1.3.9 installs over 1.3.8, 1.3.10 installs over 1.3.9, and 1.3.11 installs over 1.3.10, and 1.3.12 installs over 1.3.11.

#### Sideload steps

1. Download the APK on your Android phone.
2. Open the file. If Android asks, allow this source to install unknown apps (often under Settings → Apps → Special app access → Install unknown apps).
3. Confirm the install, then open Fairbanks Weather.
4. To add a widget, long-press the home screen, choose Widgets, and pick a Fairbanks Weather size: small, medium, large, or 4×1.

The sideload APK remains available from GitHub and akadventure.net. A Google Play listing is prepared separately; Play installs update through Google Play. From 1.3.2 on, the sideload APK is signed with the certificate above so future sideload updates install over it.

### iPhone

1. Open [https://akadventure.net/fairbanks-weather/app/](https://akadventure.net/fairbanks-weather/app/) in **Safari** (not Chrome or in-app browsers).
2. Tap the Share button.
3. Tap **Add to Home Screen**, then Add.
4. Open the new icon. The app runs full screen and can show the last update when you are offline.

### Web

The full Fairbanks weather page is at [https://akadventure.net/fairbanks-weather/](https://akadventure.net/fairbanks-weather/).

## Releasing a new Android version

1. Bump `versionCode` and `versionName` in `android/app/build.gradle` and the "Version x" strings in `MainActivity.java` and `SettingsActivity.java`; update the banner link in `generator/render.py` and the service-worker cache name in `generator/pwa.py`.
2. Build the sideload APK: `cd android && ./gradlew :app:assembleSideloadRelease`. Sign with the original sideload key if you have it, then check the certificate SHA-256 is `4793a611…f0cb8`. Build the Play bundle with `./gradlew :app:bundlePlayRelease` using the Play upload key from gitignored `keystore.properties` or the `PLAY_UPLOAD_*` environment variables. See [android/BUILD.md](android/BUILD.md).
3. Write the release notes as Markdown with the changelog as `- ` bullet lines (they become the changelog in the manifest).
4. Publish everything with one command, which creates the GitHub release and uploads the APK, copies the stable and versioned APKs to akadventure.net, verifies their SHA-256, and **regenerates `https://akadventure.net/apps/latest.json`** (written last, only after the APK copies match):

   ```
   tools/publish-release.sh 1.3.11 /workspace/share/fairbanks-weather-android/fairbanks-weather-1.3.11.apk notes.md
   ```

5. Check `curl -s https://akadventure.net/apps/latest.json` shows the new versionCode, versionName and SHA-256. The in-app update checker reads this file.

## Data sources and credits

Conditions, forecasts, and alerts come from public sources. This project is not affiliated with the agencies and services below.

- [National Weather Service](https://www.weather.gov/) / [api.weather.gov](https://api.weather.gov/) (observations, forecasts, alerts)
- NOAA [Space Weather Prediction Center](https://www.swpc.noaa.gov/) (Kp and OVATION aurora guidance)
- NOAA [Aviation Weather Center](https://aviationweather.gov/) (METAR, TAF, PIREP, SIGMET, AIRMET, G-AIRMET and CWA)
- [FreeFlightMap](https://freeflightmap.com/) NOTAMs (from FAA NOTAM data)
- [FAA Temporary Flight Restrictions](https://tfr.faa.gov/) (TFR list and per-TFR details)
- [OurAirports](https://ourairports.com/data/) airport list (public domain), used for airport search
- NOAA Regional Climate Centers [ACIS](http://www.rcc-acis.org/)
- [Alaska Department of Environmental Conservation](https://dec.alaska.gov/) air quality
- [CWOP](https://www.wxqa.com/) / NOAA MADIS and [APRS-IS](https://www.aprs-is.net/) citizen and amateur-radio weather stations (unofficial)
- [Ambient Weather Network](https://ambientweather.net/) public stations (unofficial; locations rounded to about 1 km)
- [FAA WeatherCams](https://weathercams.faa.gov/) and University of Alaska Fairbanks webcams (Poker Flat all-sky camera); explore.org aurora cam and Alaska 511 road cameras as links
- [Leaflet](https://leafletjs.com/) and [OpenStreetMap](https://www.openstreetmap.org/copyright) map tiles for the station map and the flight plan route map

A wider community station list is also maintained by [Swingley Development](https://swingleydev.com/weather/local_weather.php); this app fetches weather from the sources above, not from that page.

## Privacy

No accounts, no ads, and no tracking. The Android app does not require a login. Location is optional and only used when you ask: **Use device location** picks the nearest official station on the phone, and **Near me** centers the station map. Coordinates are not sent to the publisher’s servers. Privacy policy: [akadventure.net/fairbanks-weather/privacy](https://akadventure.net/fairbanks-weather/privacy/). The sideload update checker downloads the version list from akadventure.net; it sends no personal information. The Play build updates through Google Play.

## What’s in this repository

- `android/` — native Android app and widget source (`net.akadventure.fairbanksweather`)
- `generator/` — Python that builds the website, widget JSON, and iPhone web app
- `screenshots/` — Android widget renders; `screenshots/images/` — mobile screenshots of the web page and iPhone web app

See [android/BUILD.md](android/BUILD.md) if you want to compile the app yourself. Signing keys are not included.

## License

This project is licensed under the [MIT License](LICENSE). Copyright © 2026 Chena Web Works.

[chenawebworks.com](https://chenawebworks.com)
