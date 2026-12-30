# Play Console steps only the owner can do

These steps need the paid Play developer account **Chena Web Works and AI Solutions** (contact chenawebworks@gmail.com). They cannot be completed from this repository.

1. Publish the privacy page at https://akadventure.net/fairbanks-weather/privacy/ from `web/privacy/index.html`. Play requires a public HTTPS privacy policy.
2. In Play Console, create the app **Fairbanks Weather** if it does not already exist. Default language English (United States). App, free, Weather category.
3. Enroll in **Play App Signing**. Upload `fairbanks-weather-play-upload.jks` as the upload key (password is in the separate artifact, not in git). Keep that keystore and password in a password manager. The upload certificate SHA-256 is `52:36:89:15:CB:30:E1:CB:DA:4B:02:31:50:F4:C5:B6:36:B6:6D:75:87:1D:1F:9B:61:91:87:CD:8A:A5:E3:11`.
4. Upload `fairbanks-weather-1.4.0-play.aab` to an internal testing track first, then production.
5. Complete the store listing with `store/listing.md`, `store/icon-512.png`, `store/feature-graphic-1024x500.png`, and the phone screenshots in `store/screenshots/`.
6. Complete **App content**: privacy policy URL, ads declaration (no ads), content rating questionnaire (notes in `store/listing.md`), target audience (not children), news app declaration (no), Data safety (`store/DATA_SAFETY.md`), government apps (no).
7. Declare location permission use: optional, used only when the user chooses device location or taps Near me on the station map. No background location.
8. If you later set a high-priority Play update, set `inAppUpdatePriority` to 4 or 5 when rolling out that release. The app then uses the immediate in-app update flow.
9. The original sideload signing key was not available for this release. Keep distributing the existing sideload APK channel with that original certificate if you still have it. A Play install and a sideload install of the same package name cannot update each other unless they share a signing identity. Tell existing sideload users which channel they are on.

Do not upload the sideload APK to Play. Play requires the AAB.
