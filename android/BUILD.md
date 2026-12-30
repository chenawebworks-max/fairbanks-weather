# Building the Android app

The published sideload APK in [Releases](https://github.com/chenawebworks-max/fairbanks-weather/releases) is the GitHub / akadventure.net channel. A separate `play` flavor is the Google Play build.

## Requirements

- JDK 17 or newer
- Android SDK with compile/target API 36
- A `local.properties` file in this `android/` folder with your SDK path, for example:

```
sdk.dir=/path/to/Android/sdk
```

Do not commit `local.properties`.

## Flavors

| Flavor | Output | Updates |
| --- | --- | --- |
| `sideload` (default) | APK | Existing in-app checker; downloads an APK only after the user taps Update |
| `play` | AAB | Google Play In-App Updates on every app start; no `REQUEST_INSTALL_PACKAGES` |

From this `android/` directory:

```bash
./gradlew :app:assembleSideloadRelease
./gradlew :app:bundlePlayRelease
./gradlew :app:testSideloadDebugUnitTest :app:testPlayDebugUnitTest
```

The sideload APK is written to `app/build/outputs/apk/sideload/release/`.
The Play bundle is written to `app/build/outputs/bundle/playRelease/`.

## Signing

This repository does not include a keystore or signing passwords.

Play App Signing uses a dedicated upload key. Copy `keystore.properties.example` to `keystore.properties` (gitignored) or set:

- `PLAY_UPLOAD_STORE_FILE`
- `PLAY_UPLOAD_STORE_PASSWORD`
- `PLAY_UPLOAD_KEY_ALIAS`
- `PLAY_UPLOAD_KEY_PASSWORD`

The original sideload certificate is separate. If you still have that key, set `sideloadStoreFile` / `SIDELOAD_STORE_FILE` and the matching password variables so updates install over existing sideload copies. Without that key, a newly signed sideload APK will not update phones that already have the old certificate.

Play release builds must be signed with the upload key before you upload the AAB. If Play signing properties are missing, Gradle falls back to the debug keystore so a local release build can still complete.
