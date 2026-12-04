# Building the Android app

The published APK in [Releases](https://github.com/chenawebworks-max/fairbanks-weather/releases) is already signed. You only need these steps if you want to compile from source.

## Requirements

- JDK 17
- Android SDK with compile/target API 36
- A `local.properties` file in this `android/` folder with your SDK path, for example:

```
sdk.dir=/path/to/Android/sdk
```

Do not commit `local.properties`.

## Unsigned release build

From this `android/` directory:

```bash
./gradlew :app:assembleRelease
```

The unsigned APK is written to `app/build/outputs/apk/release/`. Sign it with your own upload key using `apksigner` (Android build-tools) before installing or distributing it. This repository does not include a keystore or signing passwords.
