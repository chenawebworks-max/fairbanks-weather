import SwiftUI

struct RootView: View {
    @EnvironmentObject var store: WeatherStore
    @State private var update: AppStoreVersion?
    @State private var showUpdate = false
    @State private var path = NavigationPath()
    @State private var pendingAlertId: String?

    var body: some View {
        NavigationStack(path: $path) {
            HomeView(pendingAlertId: $pendingAlertId)
                .navigationDestination(for: Route.self) { route in
                    switch route {
                    case .settings: SettingsView()
                    case .stations: StationsView()
                    case .map: StationMapView()
                    case .aviation: AviationDetailView()
                    case .airport(let id): AirportWeatherView(airportId: id)
                    case .plan: FlightPlanView()
                    }
                }
        }
        .tint(WXTheme.accent)
        .task {
            store.loadCached()
            await store.refresh()
            if let newer = await AppUpdateChecker.check() {
                update = newer
                showUpdate = true
            }
        }
        .alert("Update available", isPresented: $showUpdate, presenting: update) { info in
            Button("Update") {
                UIApplication.shared.open(info.trackViewURL)
            }
            Button("Later", role: .cancel) {}
        } message: { info in
            Text("Fairbanks Weather \(info.version) is on the App Store. You have \(AppUpdateChecker.installedVersion()).")
        }
        .onOpenURL { url in
            guard url.scheme == "fairbanksweather" else { return }
            if url.host == "alert" {
                pendingAlertId = URLComponents(url: url, resolvingAgainstBaseURL: false)?
                    .queryItems?.first(where: { $0.name == "id" })?.value
            }
        }
    }
}

enum Route: Hashable {
    case settings
    case stations
    case map
    case aviation
    case airport(String)
    case plan
}
