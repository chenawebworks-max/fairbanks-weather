import Foundation

enum WeatherAPI {
    static let dataURL = URL(string: "https://akadventure.net/fairbanks-weather/data.json")!
    static let widgetURL = URL(string: "https://akadventure.net/fairbanks-weather/widget.json")!
    static let userAgent = "FairbanksWeather/1.4.0 (https://akadventure.net/fairbanks-weather/; iOS)"
    static let appGroup = "group.net.akadventure.fairbanksweather"

    static func fetchData() async throws -> (WeatherPayload, Data) {
        let data = try await get(dataURL)
        return (try WeatherDecoder.payload(from: data), data)
    }

    static func fetchWidget() async throws -> WidgetSnapshot {
        let data = try await get(widgetURL)
        return try WeatherDecoder.widget(from: data)
    }

    static func get(_ url: URL) async throws -> Data {
        var req = URLRequest(url: url, cachePolicy: .reloadIgnoringLocalCacheData, timeoutInterval: 20)
        req.setValue(userAgent, forHTTPHeaderField: "User-Agent")
        req.setValue("application/json", forHTTPHeaderField: "Accept")
        let (data, resp) = try await URLSession.shared.data(for: req)
        let code = (resp as? HTTPURLResponse)?.statusCode ?? 0
        guard (200..<300).contains(code) else {
            throw URLError(.badServerResponse)
        }
        return data
    }

    static var cacheDirectory: URL {
        if let group = FileManager.default.containerURL(forSecurityApplicationGroupIdentifier: appGroup) {
            return group
        }
        return FileManager.default.urls(for: .cachesDirectory, in: .userDomainMask)[0]
    }

    static func saveCache(_ data: Data, name: String) {
        let url = cacheDirectory.appendingPathComponent(name)
        try? data.write(to: url, options: .atomic)
        UserDefaults.standard.set(Date().timeIntervalSince1970, forKey: "wx.fetched")
        UserDefaults(suiteName: appGroup)?.set(Date().timeIntervalSince1970, forKey: "wx.fetched")
    }

    static func loadCache(name: String) -> Data? {
        let url = cacheDirectory.appendingPathComponent(name)
        return try? Data(contentsOf: url)
    }
}
