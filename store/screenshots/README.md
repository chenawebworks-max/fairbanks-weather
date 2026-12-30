# Phone screenshots

Play listing screenshots must be captured from the running Android app on a phone emulator.

This Cloud Agent VM cannot start the Android emulator: the guest CPU does not expose VMX/SVM, `/dev/kvm` is missing, and the emulator exits with “x86_64 emulation currently requires hardware acceleration.”

Do not substitute website or iPhone captures. On a machine with an emulator:

1. Install the Play or sideload debug/release APK.
2. Open the app and wait for live weather to load.
3. Capture at least: main conditions, 7-day forecast, aurora/alerts, station map or Settings.
4. Save 9:16 PNG files here, for example `01-main.png`, `02-forecast.png`, `03-aurora-alerts.png`, `04-map.png`.
