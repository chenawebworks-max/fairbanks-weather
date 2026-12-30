import SwiftUI

struct SettingsView: View {
    @EnvironmentObject var store: WeatherStore
    @State private var updateMessage = "Checks the App Store for a newer version of this app."
    @State private var storeURL: URL?

    var body: some View {
        Form {
            Section("Temperature units") {
                Picker("Units", selection: $store.celsius) {
                    Text("°F").tag(false)
                    Text("°C").tag(true)
                }
                .pickerStyle(.segmented)
            }
            Section("Display") {
                Toggle("Show aviation section (PAFA weather, airport search, flight plan)", isOn: $store.showAviation)
                Toggle("Show home stations (unofficial)", isOn: $store.showHomeStations)
            }
            Section("App updates") {
                Text(updateMessage).font(.subheadline).foregroundStyle(.secondary)
                Button("Check for updates") {
                    Task { await check() }
                }
                if let storeURL {
                    Link("Open App Store", destination: storeURL)
                }
            }
            Section("Privacy") {
                Link("Privacy policy", destination: URL(string: "https://akadventure.net/fairbanks-weather/privacy/")!)
                Text("No accounts, no ads, and no tracking. Location is optional and used only when you tap Near me on the station map.")
                    .font(.footnote)
                    .foregroundStyle(.secondary)
            }
            Section("About") {
                Text("Fairbanks Weather \(AppUpdateChecker.installedVersion()) (\(Bundle.main.object(forInfoDictionaryKey: "CFBundleVersion") as? String ?? "1"))")
                Text("by Chena Web Works and AI Solutions, Fairbanks, AK")
                Link("chenawebworks.com", destination: URL(string: "https://chenawebworks.com")!)
                Link("akadventure.net/fairbanks-weather", destination: URL(string: "https://akadventure.net/fairbanks-weather/")!)
                Text("Data from the National Weather Service and other public sources. Observations are preliminary.")
                    .font(.footnote)
                    .foregroundStyle(.secondary)
            }
        }
        .navigationTitle("Settings")
        .navigationBarTitleDisplayMode(.inline)
        .scrollContentBackground(.hidden)
        .background(WXTheme.night)
    }

    private func check() async {
        updateMessage = "Checking the App Store…"
        storeURL = nil
        if let newer = await AppUpdateChecker.check() {
            updateMessage = "Version \(newer.version) is available."
            storeURL = newer.trackViewURL
        } else {
            updateMessage = "You have the latest version, or the App Store listing is not available yet."
        }
    }
}
