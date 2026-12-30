import Foundation

struct AppStoreVersion: Equatable {
    var version: String
    var trackViewURL: URL
}

enum AppUpdateChecker {
    static let bundleId = "net.akadventure.fairbanksweather"
    static let lookupURL = URL(string: "https://itunes.apple.com/lookup?bundleId=\(bundleId)")!

    static func installedVersion() -> String {
        Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String ?? "0"
    }

    /// Compare dotted versions. Returns true when `store` is newer than `installed`.
    static func isNewer(_ store: String, than installed: String) -> Bool {
        let a = parts(store)
        let b = parts(installed)
        let n = max(a.count, b.count)
        for i in 0..<n {
            let l = i < a.count ? a[i] : 0
            let r = i < b.count ? b[i] : 0
            if l != r { return l > r }
        }
        return false
    }

    static func parts(_ version: String) -> [Int] {
        version.split(separator: ".").map { Int($0.filter(\.isNumber)) ?? 0 }
    }

    static func parseLookup(_ data: Data) -> AppStoreVersion? {
        guard
            let json = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
            let results = json["results"] as? [[String: Any]],
            let first = results.first,
            let version = first["version"] as? String,
            !version.isEmpty
        else { return nil }
        let urlString = (first["trackViewUrl"] as? String)
            ?? "https://apps.apple.com/app/id\(first["trackId"] ?? "")"
        guard let url = URL(string: urlString) else { return nil }
        return AppStoreVersion(version: version, trackViewURL: url)
    }

    /// Returns a newer App Store version, or nil when offline, unpublished, or already current.
    static func check() async -> AppStoreVersion? {
        do {
            var req = URLRequest(url: lookupURL, cachePolicy: .reloadIgnoringLocalCacheData, timeoutInterval: 12)
            req.setValue(WeatherAPI.userAgent, forHTTPHeaderField: "User-Agent")
            let (data, resp) = try await URLSession.shared.data(for: req)
            let code = (resp as? HTTPURLResponse)?.statusCode ?? 0
            guard (200..<300).contains(code) else { return nil }
            guard let info = parseLookup(data) else { return nil }
            return isNewer(info.version, than: installedVersion()) ? info : nil
        } catch {
            return nil
        }
    }
}
