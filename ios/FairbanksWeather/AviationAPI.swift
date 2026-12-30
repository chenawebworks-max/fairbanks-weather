import Foundation

struct AirportHit: Codable, Identifiable, Equatable {
    var rawId: String?
    var icao: String?
    var faa: String?
    var iata: String?
    var name: String?
    var city: String?
    var state: String?
    var lat: Double?
    var lon: Double?
    var elevFt: Double?
    var id: String { rawId ?? icao ?? faa ?? name ?? UUID().uuidString }

    enum CodingKeys: String, CodingKey {
        case icao, faa, iata, name, city, state, lat, lon
        case rawId = "id"
        case elevFt = "elev_ft"
    }

    var displayId: String { rawId ?? icao ?? faa ?? "" }
}

struct AirportSearchResponse: Codable {
    var ok: Bool?
    var error: String?
    var results: [AirportHit]?
}

struct AirportWeatherResponse: Codable {
    var ok: Bool?
    var error: String?
    var airport: AirportHit?
    var updatedAk: String?
    var category: String?
    var categoryName: String?
    var metar: MetarReport?
    var metarAgeMin: Int?
    var recent: [MetarReport]?
    var taf: TafReport?
    var notams: NotamBlock?
    var disclaimer: String?
    var tfrs: TFRBlock?
    var nws: NWSBlock?
    var pireps: PirepBlock?

    enum CodingKeys: String, CodingKey {
        case ok, error, airport, category, metar, recent, taf, notams, disclaimer, tfrs, nws, pireps
        case updatedAk = "updated_ak"
        case categoryName = "category_name"
        case metarAgeMin = "metar_age_min"
    }
}

struct TFRBlock: Codable, Equatable {
    var ok: Bool?
    var items: [TFRItem]?
    var totalListed: Int?

    enum CodingKeys: String, CodingKey {
        case ok, items
        case totalListed = "total_listed"
    }
}

struct TFRItem: Codable, Equatable, Identifiable {
    var rawId: String?
    var notam: String?
    var type: String?
    var title: String?
    var startAk: String?
    var endAk: String?
    var altitude: String?
    var altitudes: String?
    var area: String?
    var effectiveAk: String?
    var expiresAk: String?
    var id: String { rawId ?? notam ?? title ?? UUID().uuidString }

    enum CodingKeys: String, CodingKey {
        case type, title, altitude, altitudes, area, notam
        case rawId = "id"
        case startAk = "start_ak"
        case endAk = "end_ak"
        case effectiveAk = "effective_ak"
        case expiresAk = "expires_ak"
    }

    var whenText: String {
        let start = startAk ?? effectiveAk ?? ""
        let end = endAk ?? expiresAk ?? ""
        return [start, end].filter { !$0.isEmpty }.joined(separator: " – ")
    }

    var altitudeText: String { altitude ?? altitudes ?? "" }
}

struct NWSBlock: Codable, Equatable {
    var alerts: [WeatherAlert]?
    var items: [WeatherAlert]?
}

struct PirepBlock: Codable, Equatable {
    var items: [PirepItem]?

    enum CodingKeys: String, CodingKey { case items }

    init(from decoder: Decoder) throws {
        if let arr = try? decoder.singleValueContainer().decode([PirepItem].self) {
            items = arr
            return
        }
        let c = try decoder.container(keyedBy: CodingKeys.self)
        items = try c.decodeIfPresent([PirepItem].self, forKey: .items)
    }

    func encode(to encoder: Encoder) throws {
        var c = encoder.container(keyedBy: CodingKeys.self)
        try c.encodeIfPresent(items, forKey: .items)
    }
}

struct PirepItem: Codable, Equatable, Identifiable {
    var raw: String?
    var id: String { raw ?? UUID().uuidString }
}

struct FlightPlanResponse: Codable {
    var ok: Bool?
    var error: String?
    var updatedAk: String?
    var route: [PlanFix]?
    var path: [[Double]]?
    var distanceNm: Double?
    var distanceSm: Double?
    var bearing: Double?
    var compass: String?
    var speedKt: Double?
    var eteMin: Double?
    var departAk: String?
    var arriveAk: String?
    var overall: PlanOverall?
    var ends: [PlanEnd]?
    var tfrs: TFRBlock?
    var disclaimer: String?

    enum CodingKeys: String, CodingKey {
        case ok, error, route, path, bearing, compass, overall, ends, tfrs, disclaimer
        case updatedAk = "updated_ak"
        case distanceNm = "distance_nm"
        case distanceSm = "distance_sm"
        case speedKt = "speed_kt"
        case eteMin = "ete_min"
        case departAk = "depart_ak"
        case arriveAk = "arrive_ak"
    }
}

struct PlanFix: Codable, Equatable, Identifiable {
    var rawId: String?
    var name: String?
    var lat: Double?
    var lon: Double?
    var id: String { rawId ?? name ?? UUID().uuidString }

    enum CodingKeys: String, CodingKey {
        case name, lat, lon
        case rawId = "id"
    }
}

struct PlanOverall: Codable, Equatable {
    var level: String?
    var headline: String?
    var reasons: [String]?
}

struct PlanEnd: Codable, Equatable, Identifiable {
    var label: String?
    var airport: AirportHit?
    var whenAk: String?
    var level: String?
    var reasons: [String]?
    var category: String?
    var metar: MetarReport?
    var id: String { (label ?? "") + (airport?.id ?? "") }

    enum CodingKeys: String, CodingKey {
        case label, airport, level, reasons, category, metar
        case whenAk = "when_ak"
    }
}

enum AviationAPI {
    static let base = "https://akadventure.net/fairbanks-weather/api/av.php"

    static func search(_ query: String) async throws -> [AirportHit] {
        let q = query.addingPercentEncoding(withAllowedCharacters: .urlQueryAllowed) ?? query
        let data = try await WeatherAPI.get(URL(string: "\(base)?a=search&q=\(q)")!)
        let decoded = try JSONDecoder().decode(AirportSearchResponse.self, from: data)
        if decoded.ok == false { throw APIError.message(decoded.error ?? "Search failed.") }
        return decoded.results ?? []
    }

    static func weather(id: String) async throws -> AirportWeatherResponse {
        let enc = id.addingPercentEncoding(withAllowedCharacters: .urlQueryAllowed) ?? id
        let data = try await WeatherAPI.get(URL(string: "\(base)?a=wx&id=\(enc)")!)
        let decoded = try JSONDecoder().decode(AirportWeatherResponse.self, from: data)
        if decoded.ok == false { throw APIError.message(decoded.error ?? "Lookup failed.") }
        return decoded
    }

    static func plan(from: String, to: String, via: String, speed: Double) async throws -> FlightPlanResponse {
        var comps = URLComponents(string: base)!
        comps.queryItems = [
            URLQueryItem(name: "a", value: "plan"),
            URLQueryItem(name: "from", value: from),
            URLQueryItem(name: "to", value: to),
            URLQueryItem(name: "speed", value: String(Int(speed)))
        ]
        if !via.trimmingCharacters(in: .whitespaces).isEmpty {
            comps.queryItems?.append(URLQueryItem(name: "via", value: via))
        }
        let data = try await WeatherAPI.get(comps.url!)
        let decoded = try JSONDecoder().decode(FlightPlanResponse.self, from: data)
        if decoded.ok == false { throw APIError.message(decoded.error ?? "Flight plan failed.") }
        return decoded
    }

    enum APIError: LocalizedError {
        case message(String)
        var errorDescription: String? {
            switch self { case .message(let s): return s }
        }
    }
}
