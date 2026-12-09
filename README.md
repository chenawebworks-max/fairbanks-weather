# Fairbanks Weather

**by [Chena Web Works](https://chenawebworks.com)**

Fairbanks, Alaska weather for Android (app and home-screen widgets) and iPhone (home-screen web app). Current conditions, the hourly and 7-day forecast, NWS alerts, and an aurora outlook built for Interior Alaska — including nights when a modest Kp is already worth a look.

Live site: [akadventure.net/fairbanks-weather](https://akadventure.net/fairbanks-weather/)

## Screenshots

### App

<img src="screenshots/app-main-1.3.1.png" alt="Fairbanks Weather app: current conditions, aurora forecast, and next hours" width="360" />

<img src="screenshots/app-7day-1.3.1.png" alt="Seven-day forecast with weather icons and aligned high and low temperatures" width="360" />

<img src="screenshots/iphone-app.png" alt="Fairbanks Weather on an iPhone home screen" width="360" />

### Widgets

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
- **Coldest spots** around the Fairbanks area
- **Home stations** from CWOP (optional, off by default)
- **Air quality**
- **Daylight**
- **Webcams**
- **Android widgets** in small, medium, large, and 4×1 sizes
- **iPhone home-screen app** via Safari (Add to Home Screen)

## Download

### Android

**What's new in 1.3.10:** **Estimated temperatures for outlying areas** (Fox, Ester, Salcha, Two Rivers, Chena Hot Springs Rd, Chena Ridge, Harding Lake) that have no live station of their own. For each area the publisher averages nearby official and personal (CWOP, APRS, Ambient) stations after removing bad ones: stations within 8 mi (widening to 12, then 15 mi until at least 3 usable stations are found), readings older than 2 hours dropped, stations whose known elevation differs from the area's by more than 400 ft dropped (ridges sit above the winter inversion), then outliers dropped by modified z-score (MAD, |z| > 3.5, with a 1 F MAD floor). The estimate is the mean of what remains, shown as "~-0.3°F (est. from 21 nearby stations)" with the station count, number dropped, range, spread and a confidence hint. With fewer than 3 usable stations the area keeps the nearest-station display. Estimates appear in the Coldest list and the area cards on the web page, the iPhone web app (which also gets an Around Fairbanks card) and the Android app. The algorithm is in `generator/regional.py`.

**What's new in 1.3.9:** an **Other airports & flight plan** card (web page, iPhone web app and Android app) under the PAFA card. Search any US airport by ICAO or FAA id (PAFA, FAI, PANC, 2AK) or by name or city, with autocomplete and recent searches kept on the device. The airport view shows the flight category, decoded and raw METAR, TAF, active NOTAMs (closures and nav outages flagged), NWS alerts and nearby pilot reports; airports without a METAR or TAF fall back to the nearest reporting station. **Create flight plan** takes an origin, a destination, optional waypoints, a departure time and a cruise speed, and returns the great-circle distance, course and time en route, a route map, weather and NOTAMs at both ends (with the TAF for the departure and arrival times), NWS alerts at each airport, SIGMETs, CWAs and G-AIRMETs near the route, and a green/yellow/red summary. **Not for flight planning; get an official briefing (1-800-WX-BRIEF / 1800wxbrief.com).** Lookups go through a small cached, rate-limited server endpoint (`web/api/av.php` + `generator/avapi.py`). Alaska SIGMET and AIRMET outlines are not in the Aviation Weather Center feed, so for Alaska the plan says AIRMETs are active and points to the Alaska Aviation Weather Unit. Airport list: OurAirports (public domain); NOTAMs: FreeFlightMap; weather: NOAA Aviation Weather Center; alerts: NWS.

**What's new in 1.3.8:** a **Map** button in the Home stations section (web page, iPhone web app and Android app) opens an interactive map of the home stations and the official stations. Each marker shows the temperature, color-coded from cold to warm; home stations are dashed circles and official stations are squares. Tap a marker for its name, temperature, source and the age of its last report, with an Unofficial or Official label. **Near me** centers the map on your location, and the default view covers the 44-mile radius around Fairbanks. The map uses Leaflet (self-hosted) with OpenStreetMap tiles.

**1.3.7:** the **Home stations** option now lists every public personal weather station within about 44 miles of downtown Fairbanks (about 90 instead of 3): CWOP and amateur-radio APRS stations plus public Ambient Weather Network stations, each labeled unofficial with its source and the age of its last report. Readings older than 2 hours and obviously bad readings are left out. The Coldest right now card shows the 15 coldest and a tap opens the full list. The web page and iPhone web app got the same update.

**1.3.6:** a **PAFA aviation card** near the top of the app (and on the web page and iPhone web app): flight category (VFR, MVFR, IFR or LIFR), decoded METAR, a TAF summary and the active NOTAM count with closure and outage flags. Tap it for the raw and decoded METAR, recent observations, the full TAF by period, and every active PAFA NOTAM. METAR and TAF come from the NOAA Aviation Weather Center; NOTAMs come from FreeFlightMap (FAA NOTAM data). Not for flight planning; use official sources.

**1.3.5:** the Android app now has a **Live webcams** card with the same camera stills as the website (FAA WeatherCams for Fairbanks Intl and Eielson, and the Poker Flat all-sky camera). Tap a picture to enlarge it; the link under each picture opens the official camera. The explore.org aurora cam and Alaska 511 road cameras are listed as links. Frames are cached, so the last saved image shows if you are offline.

Install the signed APK from the latest GitHub Release (v1.3.10):

- [fairbanks-weather-1.3.10.apk](https://github.com/chenawebworks-max/fairbanks-weather/releases/download/v1.3.10/fairbanks-weather-1.3.10.apk)
- Mirror: [akadventure.net/apps/fairbanks-weather.apk](https://akadventure.net/apps/fairbanks-weather.apk)
- Release page: [v1.3.10](https://github.com/chenawebworks-max/fairbanks-weather/releases/tag/v1.3.10)

**SHA-256** of `fairbanks-weather-1.3.10.apk`:

```
b375057fcfc0fbc63e004965e49c50c9690a2951e9774c3cc811d7ca6972158c
```

**Signing certificate SHA-256:**

```
4793a611cfa51303a2cd035206aa844be175a6261b7c4ead2855c34b134f0cb8
```

> **Updating from 1.3.1 or earlier: uninstall the old app first.** Versions 1.1 through 1.3.1 have a bug that can make widgets request weather data over and over. 1.3.2 and later fix it, but they are signed with a new certificate, so Android won't install them over an older version. Uninstall Fairbanks Weather, install 1.3.3, then add your widgets again. 1.3.3 installs over 1.3.2, 1.3.4 installs over 1.3.3, 1.3.5 installs over 1.3.4, 1.3.6 installs over 1.3.5, 1.3.7 installs over 1.3.6, 1.3.8 installs over 1.3.7, 1.3.9 installs over 1.3.8, and 1.3.10 installs over 1.3.9.

#### Sideload steps

1. Download the APK on your Android phone.
2. Open the file. If Android asks, allow this source to install unknown apps (often under Settings → Apps → Special app access → Install unknown apps).
3. Confirm the install, then open Fairbanks Weather.
4. To add a widget, long-press the home screen, choose Widgets, and pick a Fairbanks Weather size: small, medium, large, or 4×1.

The app is not listed on Google Play. From 1.3.2 on, it is signed with the certificate above so future updates install over it.

### iPhone

1. Open [https://akadventure.net/fairbanks-weather/app/](https://akadventure.net/fairbanks-weather/app/) in **Safari** (not Chrome or in-app browsers).
2. Tap the Share button.
3. Tap **Add to Home Screen**, then Add.
4. Open the new icon. The app runs full screen and can show the last update when you are offline.

### Web

The full Fairbanks weather page is at [https://akadventure.net/fairbanks-weather/](https://akadventure.net/fairbanks-weather/).

## Data sources and credits

Conditions, forecasts, and alerts come from public sources. This project is not affiliated with the agencies below.

- [National Weather Service](https://www.weather.gov/) / [api.weather.gov](https://api.weather.gov/)
- NOAA [Space Weather Prediction Center](https://www.swpc.noaa.gov/) (Kp and OVATION aurora guidance)
- NOAA [Aviation Weather Center](https://aviationweather.gov/) (METARs)
- NOAA Regional Climate Centers [ACIS](http://www.rcc-acis.org/)
- [Alaska Department of Environmental Conservation](https://dec.alaska.gov/) air quality
- [CWOP](https://www.wxqa.com/) / NOAA MADIS and [APRS-IS](https://www.aprs-is.net/) citizen and amateur-radio weather stations (unofficial)
- [Ambient Weather Network](https://ambientweather.net/) public stations (unofficial; locations rounded to about 1 km)
- FAA and University of Alaska Fairbanks webcams

A wider community station list is also maintained by [Swingley Development](https://swingleydev.com/weather/local_weather.php); this app fetches weather from the sources above, not from that page.

## Privacy

No accounts, no ads, and no tracking. The Android app does not require a login. Optional location in Settings is used only to label a nearby CWOP home station if you turn that feature on.

## What’s in this repository

- `android/` — native Android app and widget source (`net.akadventure.fairbanksweather`)
- `generator/` — Python that builds the website, widget JSON, and iPhone web app
- `screenshots/` — current app and widget renders

See [android/BUILD.md](android/BUILD.md) if you want to compile the app yourself. Signing keys are not included.

## License

This project is licensed under the [MIT License](LICENSE). Copyright © 2026 Chena Web Works.

[chenawebworks.com](https://chenawebworks.com)
