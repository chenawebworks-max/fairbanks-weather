import Foundation
import SwiftUI
import WidgetKit

@MainActor
final class WeatherStore: ObservableObject {
    @Published var payload: WeatherPayload?
    @Published var isLoading = false
    @Published var errorMessage: String?
    @Published var lastFetched: Date?

    @AppStorage("celsius") var celsius = false
    @AppStorage("showAviation") var showAviation = true
    @AppStorage("showHomeStations") var showHomeStations = false

    func loadCached() {
        if let data = WeatherAPI.loadCache(name: "data.json"),
           let decoded = try? WeatherDecoder.payload(from: data) {
            payload = decoded
        }
        let ts = UserDefaults.standard.double(forKey: "wx.fetched")
        if ts > 0 { lastFetched = Date(timeIntervalSince1970: ts) }
    }

    func refresh() async {
        isLoading = true
        errorMessage = nil
        defer { isLoading = false }
        do {
            let (decoded, raw) = try await WeatherAPI.fetchData()
            payload = decoded
            WeatherAPI.saveCache(raw, name: "data.json")
            lastFetched = Date()
            WidgetCenter.shared.reloadAllTimelines()
        } catch {
            if payload == nil {
                errorMessage = "Could not load Fairbanks weather. Pull to try again."
            }
        }
    }
}
