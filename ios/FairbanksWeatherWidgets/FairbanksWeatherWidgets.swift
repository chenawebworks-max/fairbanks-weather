import WidgetKit
import SwiftUI

struct WeatherEntry: TimelineEntry {
    let date: Date
    let snapshot: WidgetSnapshot?
}

struct WeatherProvider: TimelineProvider {
    func placeholder(in context: Context) -> WeatherEntry {
        WeatherEntry(date: Date(), snapshot: sample)
    }

    func getSnapshot(in context: Context, completion: @escaping (WeatherEntry) -> Void) {
        Task {
            completion(WeatherEntry(date: Date(), snapshot: await load()))
        }
    }

    func getTimeline(in context: Context, completion: @escaping (Timeline<WeatherEntry>) -> Void) {
        Task {
            let snap = await load()
            let entry = WeatherEntry(date: Date(), snapshot: snap)
            // WidgetKit budgets refreshes; 15 minutes is as often as iOS typically allows.
            let next = Date().addingTimeInterval(15 * 60)
            completion(Timeline(entries: [entry], policy: .after(next)))
        }
    }

    private func load() async -> WidgetSnapshot? {
        if let live = try? await WeatherAPI.fetchWidget() {
            if let data = try? JSONEncoder().encode(live) {
                WeatherAPI.saveCache(data, name: "widget.json")
            }
            return live
        }
        if let cached = WeatherAPI.loadCache(name: "widget.json"),
           let snap = try? WeatherDecoder.widget(from: cached) {
            return snap
        }
        if let data = WeatherAPI.loadCache(name: "data.json"),
           let payload = try? WeatherDecoder.payload(from: data) {
            return payload.widgetSnapshot
        }
        return nil
    }

    private var sample: WidgetSnapshot {
        WidgetSnapshot(updatedAk: "Fairbanks", tempF: -12, conditions: "Partly Cloudy", icon: "night/sct", todayHighF: 3, todayLowF: -18, alerts: 0, kp: 3, auroraChance: "Fair", auroraOutlook: "Quiet night")
    }
}

struct SmallWidgetView: View {
    var entry: WeatherEntry
    var body: some View {
        let s = entry.snapshot
        VStack(alignment: .leading, spacing: 4) {
            alertBanner(s)
            Text("Fairbanks, AK").font(.caption.bold()).foregroundStyle(WXTheme.muted)
            HStack {
                WeatherIconView(icon: s?.icon, size: 36)
                Text(WeatherFormat.temp(s?.tempF, celsius: false))
                    .font(.system(size: 36, weight: .bold))
                    .foregroundStyle(.white)
            }
            Text(s?.conditions ?? "Loading").font(.caption.bold()).foregroundStyle(.white).lineLimit(1)
            Text("H:\(WeatherFormat.temp(s?.todayHighF, celsius: false))  L:\(WeatherFormat.temp(s?.todayLowF, celsius: false))")
                .font(.caption.bold())
                .foregroundStyle(WXTheme.text)
            Spacer(minLength: 0)
            Text(s?.updatedAk ?? "Open app").font(.caption2).foregroundStyle(WXTheme.dim).lineLimit(1)
        }
        .padding(4)
    }
}

struct MediumWidgetView: View {
    var entry: WeatherEntry
    var body: some View {
        let s = entry.snapshot
        VStack(alignment: .leading, spacing: 6) {
            alertBanner(s)
            HStack(alignment: .top, spacing: 8) {
                VStack(alignment: .leading, spacing: 2) {
                    Text("Fairbanks, AK").font(.caption.bold()).foregroundStyle(WXTheme.muted)
                    HStack {
                        WeatherIconView(icon: s?.icon, size: 36)
                        Text(WeatherFormat.temp(s?.tempF, celsius: false))
                            .font(.system(size: 34, weight: .bold))
                            .foregroundStyle(.white)
                    }
                    Text(s?.conditions ?? "").font(.caption.bold()).foregroundStyle(.white).lineLimit(1)
                    Text("H:\(WeatherFormat.temp(s?.todayHighF, celsius: false))  L:\(WeatherFormat.temp(s?.todayLowF, celsius: false))")
                        .font(.caption.bold())
                }
                Spacer()
                HStack(spacing: 6) {
                    ForEach(Array(upcoming(s?.hourly ?? []).prefix(4))) { h in
                        VStack(spacing: 2) {
                            Text(WeatherFormat.hourLabel(h.t)).font(.caption2).foregroundStyle(WXTheme.muted)
                            WeatherIconView(icon: h.icon, size: 22)
                            Text(WeatherFormat.temp(h.tempF, celsius: false)).font(.caption.bold()).foregroundStyle(.white)
                        }
                        .frame(maxWidth: .infinity)
                    }
                }
            }
            HStack {
                KpDialView(kp: s?.kp, size: 40)
                VStack(alignment: .leading) {
                    Text((s?.auroraChance ?? KpScale.chance(s?.kp) ?? "Aurora") + " viewing")
                        .font(.caption.bold())
                        .foregroundStyle(KpScale.chanceColor(s?.auroraChance ?? KpScale.chance(s?.kp)))
                    Text(s?.auroraOutlook ?? "").font(.caption2).foregroundStyle(WXTheme.muted).lineLimit(1)
                }
                Spacer()
            }
        }
    }
}

struct AccessoryWidgetView: View {
    var entry: WeatherEntry
    @Environment(\.widgetFamily) var family

    var body: some View {
        let s = entry.snapshot
        switch family {
        case .accessoryCircular:
            VStack(spacing: 0) {
                Text(WeatherFormat.temp(s?.tempF, celsius: false)).font(.headline)
                Text("FAI").font(.caption2)
            }
        case .accessoryInline:
            Text("Fairbanks \(WeatherFormat.temp(s?.tempF, celsius: false)) \(s?.conditions ?? "")")
        default:
            VStack(alignment: .leading) {
                Text("Fairbanks \(WeatherFormat.temp(s?.tempF, celsius: false))")
                    .font(.headline)
                Text(alertText(s) ?? (s?.conditions ?? "Weather"))
                    .font(.caption)
                    .lineLimit(1)
            }
        }
    }
}

@ViewBuilder
func alertBanner(_ s: WidgetSnapshot?) -> some View {
    if let text = alertText(s) {
        let severe = (s?.alertList?.first?.severity ?? "").lowercased().contains("severe")
            || (s?.alertList?.first?.severity ?? "").lowercased().contains("extreme")
        Link(destination: alertURL(s)) {
            Text(text)
                .font(.caption2.bold())
                .foregroundStyle(.white)
                .lineLimit(1)
                .padding(.horizontal, 8)
                .padding(.vertical, 2)
                .frame(maxWidth: .infinity, alignment: .leading)
                .background(severe ? Color.red.opacity(0.85) : Color.orange.opacity(0.9))
                .clipShape(RoundedRectangle(cornerRadius: 6))
        }
    }
}

func upcoming(_ hours: [HourForecast]) -> [HourForecast] {
    let now = Date()
    return hours.filter { hour in
        guard let start = WeatherFormat.parseISO(hour.t) else { return true }
        return start.addingTimeInterval(3600) > now
    }
}

func alertText(_ s: WidgetSnapshot?) -> String? {
    guard let first = s?.alertList?.first else {
        if let n = s?.alerts, n > 0 { return n == 1 ? "1 NWS alert" : "\(n) NWS alerts" }
        return nil
    }
    let extra = (s?.alertList?.count ?? 1) - 1
    return extra > 0 ? "\(first.event ?? "Alert") +\(extra)" : (first.event ?? "Alert")
}

func alertURL(_ s: WidgetSnapshot?) -> URL {
    let id = s?.alertList?.first?.rawId ?? ""
    var comps = URLComponents(string: "fairbanksweather://alert")!
    if !id.isEmpty { comps.queryItems = [URLQueryItem(name: "id", value: id)] }
    return comps.url!
}

struct FairbanksSmallWidget: Widget {
    var body: some WidgetConfiguration {
        StaticConfiguration(kind: "FairbanksSmall", provider: WeatherProvider()) { entry in
            SmallWidgetView(entry: entry)
                .containerBackground(for: .widget) { WXTheme.night }
                .widgetURL(URL(string: "fairbanksweather://home"))
        }
        .configurationDisplayName("Fairbanks Weather")
        .description("Current temperature, conditions, and NWS alerts.")
        .supportedFamilies([.systemSmall])
    }
}

struct FairbanksMediumWidget: Widget {
    var body: some WidgetConfiguration {
        StaticConfiguration(kind: "FairbanksMedium", provider: WeatherProvider()) { entry in
            MediumWidgetView(entry: entry)
                .containerBackground(for: .widget) { WXTheme.night }
                .widgetURL(URL(string: "fairbanksweather://home"))
        }
        .configurationDisplayName("Fairbanks Weather")
        .description("Current conditions, next hours, aurora, and NWS alerts.")
        .supportedFamilies([.systemMedium])
    }
}

struct FairbanksAccessoryWidget: Widget {
    var body: some WidgetConfiguration {
        StaticConfiguration(kind: "FairbanksAccessory", provider: WeatherProvider()) { entry in
            AccessoryWidgetView(entry: entry)
                .containerBackground(for: .widget) { Color.clear }
                .widgetURL(URL(string: "fairbanksweather://home"))
        }
        .configurationDisplayName("Fairbanks Lock Screen")
        .description("Temperature and alerts on the Lock Screen.")
        .supportedFamilies([.accessoryCircular, .accessoryRectangular, .accessoryInline])
    }
}

@main
struct FairbanksWeatherWidgets: WidgetBundle {
    var body: some Widget {
        FairbanksSmallWidget()
        FairbanksMediumWidget()
        FairbanksAccessoryWidget()
    }
}
