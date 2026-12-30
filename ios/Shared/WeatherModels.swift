import Foundation

struct WeatherPayload: Codable, Equatable {
    var generated: String?
    var generatedAk: String?
    var today: String?
    var location: LocationInfo?
    var current: CurrentConditions?
    var hourly: [HourForecast]?
    var daily: [DailyPeriod]?
    var alerts: [WeatherAlert]?
    var stations: [StationReading]?
    var communities: [CommunityReading]?
    var cams: [Webcam]?
    var aviation: AviationSummary?
    var homeStations: HomeStationsBlock?
    var airQuality: AirQuality?
    var aurora: AuroraForecast?
    var daylight: DaylightInfo?
    var climate: ClimateBlock?
    var widget: WidgetSnapshot?

    enum CodingKeys: String, CodingKey {
        case generated, today, location, current, hourly, daily, alerts, stations
        case communities, cams, aviation, aurora, daylight, climate, widget
        case generatedAk = "generated_ak"
        case homeStations = "home_stations"
        case airQuality = "air_quality"
    }
}

struct LocationInfo: Codable, Equatable {
    var name: String?
    var lat: Double?
    var lon: Double?
    var station: String?
}

struct CurrentConditions: Codable, Equatable {
    var time: String?
    var tempF: Double?
    var tempC: Double?
    var conditions: String?
    var icon: String?
    var night: Bool?
    var windDir: String?
    var windDeg: Double?
    var windMph: Double?
    var gustMph: Double?
    var windChillF: Double?
    var humidity: Double?
    var dewpointF: Double?
    var pressureInhg: Double?
    var visibilityMi: Double?
    var source: String?
    var station: String?

    enum CodingKeys: String, CodingKey {
        case time, conditions, icon, night, humidity, source, station
        case tempF = "temp_f"
        case tempC = "temp_c"
        case windDir = "wind_dir"
        case windDeg = "wind_deg"
        case windMph = "wind_mph"
        case gustMph = "gust_mph"
        case windChillF = "wind_chill_f"
        case dewpointF = "dewpoint_f"
        case pressureInhg = "pressure_inhg"
        case visibilityMi = "visibility_mi"
    }
}

struct HourForecast: Codable, Equatable, Identifiable {
    var t: String?
    var tempF: Double?
    var short: String?
    var icon: String?
    var night: Bool?
    var pop: Int?
    var wind: String?
    var rh: Double?
    var id: String { t ?? UUID().uuidString }

    enum CodingKeys: String, CodingKey {
        case t, short, icon, night, pop, wind, rh
        case tempF = "temp_f"
    }
}

struct DailyPeriod: Codable, Equatable, Identifiable {
    var name: String?
    var start: String?
    var day: Bool?
    var tempF: Double?
    var short: String?
    var detail: String?
    var icon: String?
    var pop: Int?
    var wind: String?
    var id: String { (name ?? "") + (start ?? "") }

    enum CodingKeys: String, CodingKey {
        case name, start, day, short, detail, icon, pop, wind
        case tempF = "temp_f"
    }
}

struct ForecastDay: Identifiable, Equatable {
    var id: String
    var label: String
    var short: String
    var icon: String?
    var highF: Double?
    var lowF: Double?
    var detail: String?
}

struct WeatherAlert: Codable, Equatable, Identifiable {
    var rawId: String?
    var event: String?
    var headline: String?
    var description: String?
    var descriptionText: String?
    var instruction: String?
    var instructionText: String?
    var severity: String?
    var sender: String?
    var areas: String?
    var areaDesc: String?
    var onset: String?
    var onsetAk: String?
    var ends: String?
    var endsAk: String?
    var expires: String?
    var expiresAk: String?
    var url: String?

    var id: String { rawId ?? (event ?? "alert") + (headline ?? "") }

    enum CodingKeys: String, CodingKey {
        case event, headline, description, instruction, severity, sender, areas, areaDesc
        case onset, ends, expires, url
        case rawId = "id"
        case descriptionText = "description_text"
        case instructionText = "instruction_text"
        case onsetAk = "onset_ak"
        case endsAk = "ends_ak"
        case expiresAk = "expires_ak"
    }

    var bodyText: String {
        if let descriptionText, !descriptionText.isEmpty { return descriptionText }
        return WeatherFormat.reflow(description)
    }

    var instructionBody: String {
        if let instructionText, !instructionText.isEmpty { return instructionText }
        return WeatherFormat.reflow(instruction)
    }
}

struct StationReading: Codable, Equatable, Identifiable {
    var rawId: String?
    var name: String?
    var time: String?
    var tempF: Double?
    var elevFt: Double?
    var lat: Double?
    var lon: Double?
    var community: String?
    var network: String?
    var source: String?
    var ageMin: Int?
    var kind: String?
    var id: String { rawId ?? name ?? UUID().uuidString }

    enum CodingKeys: String, CodingKey {
        case name, time, community, network, source, kind, lat, lon
        case rawId = "id"
        case tempF = "temp_f"
        case elevFt = "elev_ft"
        case ageMin = "age_min"
    }
}

struct CommunityEstimate: Codable, Equatable {
    var ok: Bool?
    var tempF: Double?
    var nUsed: Int?
    var nDropped: Int?
    var minF: Double?
    var maxF: Double?
    var sdF: Double?
    var medianF: Double?

    enum CodingKeys: String, CodingKey {
        case ok
        case tempF = "temp_f"
        case nUsed = "n_used"
        case nDropped = "n_dropped"
        case minF = "min_f"
        case maxF = "max_f"
        case sdF = "sd_f"
        case medianF = "median_f"
    }
}

struct CommunityStation: Codable, Equatable {
    var rawId: String?
    var name: String?
    var tempF: Double?
    var time: String?
    var elevFt: Double?
    var distanceMi: Double?
    var direction: String?
    var local: Bool?

    enum CodingKeys: String, CodingKey {
        case name, time, direction, local
        case rawId = "id"
        case tempF = "temp_f"
        case elevFt = "elev_ft"
        case distanceMi = "distance_mi"
    }
}

struct CommunityReading: Codable, Equatable, Identifiable {
    var rawId: String?
    var name: String?
    var lat: Double?
    var lon: Double?
    var station: CommunityStation?
    var estimate: CommunityEstimate?
    var noLocalStation: Bool?
    var estimateUnavailable: String?
    var elevFt: Double?
    var id: String { rawId ?? name ?? UUID().uuidString }

    enum CodingKeys: String, CodingKey {
        case name, lat, lon, station, estimate
        case rawId = "id"
        case noLocalStation = "no_local_station"
        case estimateUnavailable = "estimate_unavailable"
        case elevFt = "elev_ft"
    }
}

struct Webcam: Codable, Equatable, Identifiable {
    var rawId: String?
    var title: String?
    var credit: String?
    var page: String?
    var kind: String?
    var note: String?
    var local: String?
    var ok: Bool?
    var fetched: String?
    var taken: String?
    var id: String { rawId ?? title ?? UUID().uuidString }

    enum CodingKeys: String, CodingKey {
        case title, credit, page, kind, note, local, ok, fetched, taken
        case rawId = "id"
    }

    var stillURL: URL? {
        guard let local, !local.isEmpty, kind != "link", kind != "live-video" else { return nil }
        var comps = URLComponents(string: "https://akadventure.net/fairbanks-weather/" + local)
        if let fetched { comps?.queryItems = [URLQueryItem(name: "t", value: fetched)] }
        return comps?.url
    }
}

struct HomeStationsBlock: Codable, Equatable {
    var stations: [StationReading]?
    var source: String?
    var radiusMi: Double?
    var catalogCount: Int?

    enum CodingKeys: String, CodingKey {
        case stations, source
        case radiusMi = "radius_mi"
        case catalogCount = "catalog_count"
    }
}

struct AirQuality: Codable, Equatable {
    var sites: [AirSite]?
    var inversion: InversionInfo?
}

struct AirSite: Codable, Equatable, Identifiable {
    var rawId: String?
    var name: String?
    var aqi: Double?
    var category: String?
    var pm25: Double?
    var id: String { rawId ?? name ?? UUID().uuidString }

    enum CodingKeys: String, CodingKey {
        case name, aqi, category, pm25
        case rawId = "id"
    }
}

struct InversionInfo: Codable, Equatable {
    var strength: String?
    var diffF: Double?
    var t3mF: Double?
    var t23mF: Double?

    enum CodingKeys: String, CodingKey {
        case strength
        case diffF = "diff_f"
        case t3mF = "t3m_f"
        case t23mF = "t23m_f"
    }
}

struct AuroraForecast: Codable, Equatable {
    var kpNow: Double?
    var kpNowTime: String?
    var ovationProb: Int?
    var chance: String?
    var chanceNow: String?
    var peakKp: Double?
    var peakAt: String?
    var outlook: String?
    var periods: [AuroraPeriod]?

    enum CodingKeys: String, CodingKey {
        case chance, outlook, periods
        case kpNow = "kp_now"
        case kpNowTime = "kp_now_time"
        case ovationProb = "ovation_prob"
        case chanceNow = "chance_now"
        case peakKp = "peak_kp"
        case peakAt = "peak_at"
    }
}

struct AuroraPeriod: Codable, Equatable, Identifiable {
    var t: String?
    var tAk: String?
    var kp: Double?
    var kind: String?
    var id: String { t ?? tAk ?? UUID().uuidString }

    enum CodingKeys: String, CodingKey {
        case t, kp, kind
        case tAk = "t_ak"
    }
}

struct DaylightInfo: Codable, Equatable {
    var sunrise: String?
    var sunset: String?
    var min: Int?
    var calcMin: Int?
    var changeMin: Int?

    enum CodingKeys: String, CodingKey {
        case sunrise, sunset, min
        case calcMin = "calc_min"
        case changeMin = "change_min"
    }
}

struct ClimateBlock: Codable, Equatable {
    var today: ClimateToday?
}

struct ClimateToday: Codable, Equatable {
    var hdd: HDDBlock?
}

struct HDDBlock: Codable, Equatable {
    var day: HDDValue?
    var mtd: HDDValue?
    var season: HDDValue?
}

struct HDDValue: Codable, Equatable {
    var observed: Double?
    var normal: Double?
    var lastYear: Double?

    enum CodingKeys: String, CodingKey {
        case observed, normal
        case lastYear = "last_year"
    }
}

struct WidgetSnapshot: Codable, Equatable {
    var updated: String? = nil
    var updatedAk: String? = nil
    var tempF: Double? = nil
    var conditions: String? = nil
    var icon: String? = nil
    var windChillF: Double? = nil
    var obsTime: String? = nil
    var hourly: [HourForecast]? = nil
    var todayHighF: Double? = nil
    var todayLowF: Double? = nil
    var alerts: Int? = nil
    var alertList: [WidgetAlert]? = nil
    var kp: Double? = nil
    var auroraChance: String? = nil
    var auroraChanceNow: String? = nil
    var auroraPeakKp: Double? = nil
    var auroraPeakAt: String? = nil
    var auroraOutlook: String? = nil
    var ovationProb: Int? = nil

    enum CodingKeys: String, CodingKey {
        case updated, conditions, icon, hourly, alerts, kp
        case updatedAk = "updated_ak"
        case tempF = "temp_f"
        case windChillF = "wind_chill_f"
        case obsTime = "obs_time"
        case todayHighF = "today_high_f"
        case todayLowF = "today_low_f"
        case alertList = "alert_list"
        case auroraChance = "aurora_chance"
        case auroraChanceNow = "aurora_chance_now"
        case auroraPeakKp = "aurora_peak_kp"
        case auroraPeakAt = "aurora_peak_at"
        case auroraOutlook = "aurora_outlook"
        case ovationProb = "ovation_prob"
    }
}

struct WidgetAlert: Codable, Equatable, Identifiable {
    var i: Int?
    var rawId: String?
    var event: String?
    var severity: String?
    var until: String?
    var ends: String?
    var id: String { rawId ?? event ?? UUID().uuidString }

    enum CodingKeys: String, CodingKey {
        case i, event, severity, until, ends
        case rawId = "id"
    }
}

struct ColdestRow: Identifiable, Equatable {
    var id: String
    var name: String
    var tempF: Double
    var estimateStations: Int?
    var unofficial: Bool
    var networkLabel: String?
}

struct AviationSummary: Codable, Equatable {
    var icao: String?
    var name: String?
    var updated: String?
    var updatedAk: String?
    var category: String?
    var categoryName: String?
    var metar: MetarReport?
    var metarAgeMin: Int?
    var recent: [MetarReport]?
    var taf: TafReport?
    var notams: NotamBlock?
    var disclaimer: String?

    enum CodingKeys: String, CodingKey {
        case icao, name, updated, category, metar, recent, taf, notams, disclaimer
        case updatedAk = "updated_ak"
        case categoryName = "category_name"
        case metarAgeMin = "metar_age_min"
    }
}

struct MetarReport: Codable, Equatable {
    var raw: String?
    var type: String?
    var time: String?
    var timeAk: String?
    var timeAkFull: String?
    var category: String?
    var wind: String?
    var visibility: String?
    var ceiling: String?
    var sky: String?
    var weather: String?
    var tempF: Double?
    var dewpointF: Double?
    var altimeter: String?
    var altimeterInhg: Double?
    var summary: String?

    enum CodingKeys: String, CodingKey {
        case raw, type, time, category, wind, visibility, ceiling, sky, weather, altimeter, summary
        case timeAk = "time_ak"
        case timeAkFull = "time_ak_full"
        case tempF = "temp_f"
        case dewpointF = "dewpoint_f"
        case altimeterInhg = "altimeter_inhg"
    }
}

struct TafReport: Codable, Equatable {
    var raw: String?
    var issuedAk: String?
    var validAk: String?
    var summary: String?
    var periods: [TafPeriod]?

    enum CodingKeys: String, CodingKey {
        case raw, summary, periods
        case issuedAk = "issued_ak"
        case validAk = "valid_ak"
    }
}

struct TafPeriod: Codable, Equatable, Identifiable {
    var label: String?
    var change: String?
    var category: String?
    var wind: String?
    var visibility: String?
    var weather: String?
    var sky: String?
    var id: String { (label ?? "") + (change ?? "") }
}

struct NotamBlock: Codable, Equatable {
    var ok: Bool?
    var count: Int?
    var upcoming: Int?
    var closures: Int?
    var navOutages: Int?
    var items: [NotamItem]?

    enum CodingKeys: String, CodingKey {
        case ok, count, upcoming, closures, items
        case navOutages = "nav_outages"
    }
}

struct NotamItem: Codable, Equatable, Identifiable {
    var number: String?
    var text: String?
    var category: String?
    var flag: String?
    var startAk: String?
    var endAk: String?
    var upcoming: Bool?
    var id: String { (number ?? "") + (text ?? "") }

    enum CodingKeys: String, CodingKey {
        case number, text, category, flag, upcoming
        case startAk = "start_ak"
        case endAk = "end_ak"
    }
}

enum WeatherDecoder {
    static let decoder: JSONDecoder = {
        let d = JSONDecoder()
        return d
    }()

    static func payload(from data: Data) throws -> WeatherPayload {
        try decoder.decode(WeatherPayload.self, from: data)
    }

    static func widget(from data: Data) throws -> WidgetSnapshot {
        try decoder.decode(WidgetSnapshot.self, from: data)
    }
}

extension WeatherPayload {
    var forecastDays: [ForecastDay] {
        guard let daily, !daily.isEmpty else { return [] }
        var days: [ForecastDay] = []
        var i = 0
        while i < daily.count {
            let p = daily[i]
            let daytime = p.day ?? true
            var night: DailyPeriod?
            if daytime, i + 1 < daily.count, daily[i + 1].day == false {
                night = daily[i + 1]
            }
            let high = daytime ? p.tempF : nil
            let low: Double?
            if let night { low = night.tempF }
            else if !daytime { low = p.tempF }
            else { low = nil }
            days.append(ForecastDay(
                id: p.id,
                label: WeatherFormat.dayLabel(name: p.name, start: p.start),
                short: p.short ?? "",
                icon: p.icon,
                highF: high,
                lowF: low,
                detail: p.detail
            ))
            i += (daytime && night != nil) ? 2 : 1
        }
        return days
    }

    func coldestRows(includeHome: Bool) -> [ColdestRow] {
        var rows: [ColdestRow] = []
        var seen = Set<String>()
        for s in stations ?? [] {
            guard let t = s.tempF else { continue }
            rows.append(ColdestRow(id: s.id, name: s.name ?? s.id, tempF: t, estimateStations: nil, unofficial: false, networkLabel: nil))
            seen.insert(s.id)
        }
        for c in communities ?? [] {
            guard let est = c.estimate, let t = est.tempF else { continue }
            rows.append(ColdestRow(
                id: "est-" + c.id,
                name: c.name ?? c.id,
                tempF: t,
                estimateStations: est.nUsed,
                unofficial: false,
                networkLabel: nil
            ))
        }
        if includeHome {
            for s in homeStations?.stations ?? [] {
                guard let t = s.tempF, !seen.contains(s.id) else { continue }
                let net = s.network ?? "CWOP"
                let label = net == "Ambient" ? "Ambient" : (net == "APRS" ? "Amateur APRS" : "CWOP")
                rows.append(ColdestRow(id: s.id, name: s.name ?? s.id, tempF: t, estimateStations: nil, unofficial: true, networkLabel: label))
            }
        }
        return rows.sorted { $0.tempF < $1.tempF }
    }

    var widgetSnapshot: WidgetSnapshot {
        if var w = widget {
            if (w.hourly?.count ?? 0) < (hourly?.count ?? 0) { w.hourly = hourly }
            if w.alertList == nil {
                w.alertList = (alerts ?? []).enumerated().map { idx, a in
                    WidgetAlert(i: idx, rawId: a.rawId, event: a.event, severity: a.severity, until: a.endsAk, ends: a.ends)
                }
            }
            return w
        }
        return WidgetSnapshot(
            updated: generated,
            updatedAk: generatedAk,
            tempF: current?.tempF,
            conditions: current?.conditions,
            icon: current?.icon,
            windChillF: current?.windChillF,
            obsTime: current?.time,
            hourly: hourly,
            todayHighF: nil,
            todayLowF: nil,
            alerts: alerts?.count,
            alertList: (alerts ?? []).enumerated().map { idx, a in
                WidgetAlert(i: idx, rawId: a.rawId, event: a.event, severity: a.severity, until: a.endsAk, ends: a.ends)
            },
            kp: aurora?.kpNow,
            auroraChance: aurora?.chance,
            auroraChanceNow: aurora?.chanceNow,
            auroraPeakKp: aurora?.peakKp,
            auroraPeakAt: aurora?.peakAt,
            auroraOutlook: aurora?.outlook,
            ovationProb: aurora?.ovationProb
        )
    }
}
