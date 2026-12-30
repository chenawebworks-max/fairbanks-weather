# Data safety answers for Play Console

Use these answers for Fairbanks Weather 1.4.0. They match the Android app and `web/privacy/index.html`.

## Overview

- Does the app collect or share user data? **Yes** (limited, see below)
- Is all collected data encrypted in transit? **Yes** (HTTPS only; cleartext is disabled)
- Do you provide a way for users to request deletion? **Yes** — uninstall the app to remove on-device data. Server lookups are not tied to an account. Contact chenawebworks@gmail.com for questions.
- Independent security review: **No**
- Families / children: not designed for children

## Data collected

### Location — Approximate location and Precise location

- Collected: **Yes**, only if the user grants location and uses Near me on the station map
- Shared: **Yes**, with OpenStreetMap as map-tile requests for the area being viewed
- Processed ephemerally: tile requests are not stored by this app
- Required or optional: **Optional**
- Purpose: **App functionality**
- The native app uses location on the device to find the nearest station. It does not send coordinates to Chena Web Works and AI Solutions servers.

If you prefer a narrower declaration: on-device-only location use does not count as “collected.” The map WebView loads a first-party page that then requests OpenStreetMap tiles, which is why location is declared here.

### App activity — In-app search history

- Collected: **Yes**, when the user searches airports or builds a flight plan
- Shared: **No**
- Ephemeral: lookups are answered in real time; recent searches are also kept on the device
- Optional: **Yes** (user chooses to search)
- Purpose: **App functionality**

### Device or other IDs

- Collected: **Yes** — IP address on requests to akadventure.net (weather files, map page, aviation lookup, privacy page)
- Shared: **No**
- Ephemeral: aviation rate limiting keeps a short-lived hashed IP window; ordinary web logs may retain IP for operations
- Optional: **Yes** in the sense that using the app requires network; there is no advertising ID
- Purpose: **App functionality**, **Fraud prevention / security / compliance** (rate limiting)

## Data not collected

- Name, email, phone, address, user IDs
- Contacts, calendar, photos, videos, audio, files
- Messages
- Health, financial, browsing history of other sites
- Advertising ID
- Crash logs or analytics SDKs
- Background location

## Permissions and why

| Permission | Why |
| --- | --- |
| INTERNET | Download weather, maps, webcams, aviation lookups |
| ACCESS_NETWORK_STATE | Skip refresh work when offline |
| ACCESS_COARSE_LOCATION / ACCESS_FINE_LOCATION | Optional device location and map Near me |
| POST_NOTIFICATIONS | Optional NWS alert notices |
| RECEIVE_BOOT_COMPLETED | Reschedule widget and alert checks after reboot |
| REQUEST_INSTALL_PACKAGES | **Sideload APK only.** Not present in the Play build |

No exact-alarm permission. Alert checks use inexact repeating alarms. No foreground service. No background location.

## Background work

- WorkManager periodic refresh, minimum 15 minutes, network required, for widgets and cached weather
- Inexact alarm for NWS alert checks
- Boot receiver to restore those schedules
