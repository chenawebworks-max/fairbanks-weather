import SwiftUI

struct HomeView: View {
    @EnvironmentObject var store: WeatherStore
    @Binding var pendingAlertId: String?
    @State private var expandedAlerts: Set<String> = []

    var body: some View {
        ScrollViewReader { proxy in
            ScrollView {
                VStack(alignment: .leading, spacing: 12) {
                    if let payload = store.payload {
                        content(payload)
                    } else if store.isLoading {
                        ProgressView("Loading Fairbanks weather…")
                            .tint(WXTheme.accent)
                            .foregroundStyle(WXTheme.muted)
                            .frame(maxWidth: .infinity, minHeight: 240)
                    } else {
                        Text(store.errorMessage ?? "Loading Fairbanks weather…")
                            .foregroundStyle(WXTheme.muted)
                    }
                }
                .padding(.horizontal, 16)
                .padding(.bottom, 32)
            }
            .refreshable { await store.refresh() }
            .onChange(of: pendingAlertId) { _, id in
                guard let id else { return }
                expandedAlerts.insert(id)
                DispatchQueue.main.asyncAfter(deadline: .now() + 0.3) {
                    withAnimation { proxy.scrollTo(id, anchor: .top) }
                    pendingAlertId = nil
                }
            }
        }
        .background(WXTheme.night.ignoresSafeArea())
        .navigationTitle("Fairbanks Weather")
        .navigationBarTitleDisplayMode(.inline)
        .toolbar {
            ToolbarItem(placement: .topBarTrailing) {
                NavigationLink(value: Route.settings) {
                    Image(systemName: "gearshape")
                }
            }
            ToolbarItem(placement: .topBarTrailing) {
                Button {
                    Task { await store.refresh() }
                } label: {
                    Image(systemName: "arrow.clockwise")
                }
            }
        }
        .toolbarBackground(WXTheme.night, for: .navigationBar)
    }

    @ViewBuilder
    private func content(_ d: WeatherPayload) -> some View {
        Text(d.current?.station ?? "Fairbanks, Alaska")
            .font(.subheadline)
            .foregroundStyle(WXTheme.muted)

        currentCard(d)
        if d.aurora != nil { auroraCard(d) }
        let hourly = upcomingHours(d.hourly ?? [])
        if !hourly.isEmpty { hourlyStrip(hourly) }
        ForEach(d.alerts ?? []) { alert in
            alertCard(alert)
                .id(alert.id)
        }
        coldestCard(d)
        if !d.forecastDays.isEmpty { forecastCard(d) }
        if store.showAviation {
            if d.aviation != nil {
                NavigationLink(value: Route.aviation) { aviationCard(d) }
                    .buttonStyle(.plain)
            }
            airportSearchCard
        }
        daylightCard(d)
        climateCard(d)
        airQualityCard(d)
        CamsCard(cams: d.cams ?? [])
        if let chill = d.current?.windChillF {
            VStack(alignment: .leading, spacing: 6) {
                SectionTitle(text: "Wind chill")
                Text("\(WeatherFormat.temp(chill, celsius: store.celsius))  (air \(WeatherFormat.temp(d.current?.tempF, celsius: store.celsius)))")
                    .foregroundStyle(WXTheme.text)
            }
            .wxCard()
        }
        Text("Sources: National Weather Service and other public feeds listed on the Fairbanks Weather page. Observations are preliminary.")
            .font(.caption)
            .foregroundStyle(WXTheme.dim)
        Link("by Chena Web Works", destination: URL(string: "https://chenawebworks.com")!)
            .font(.caption)
            .foregroundStyle(WXTheme.dim)
    }

    private func upcomingHours(_ hours: [HourForecast]) -> [HourForecast] {
        let now = Date()
        return hours.filter { hour in
            guard let start = WeatherFormat.parseISO(hour.t) else { return true }
            return start.addingTimeInterval(3600) > now
        }
    }

    private func currentCard(_ d: WeatherPayload) -> some View {
        let cur = d.current
        return VStack(alignment: .leading, spacing: 8) {
            HStack(alignment: .center, spacing: 10) {
                WeatherIconView(icon: cur?.icon, size: 72)
                Text(WeatherFormat.temp(cur?.tempF, celsius: store.celsius))
                    .font(.system(size: 58, weight: .bold))
                    .foregroundStyle(WeatherFormat.isVeryCold(cur?.tempF) ? WXTheme.cold : .white)
            }
            Text(cur?.conditions ?? "")
                .font(.title3)
                .foregroundStyle(.white)
            if let hi = d.widget?.todayHighF, let lo = d.widget?.todayLowF {
                Text("H:\(WeatherFormat.temp(hi, celsius: store.celsius))   L:\(WeatherFormat.temp(lo, celsius: store.celsius))")
                    .foregroundStyle(WXTheme.text)
            }
            Text(metaLine(cur))
                .font(.subheadline)
                .foregroundStyle(WXTheme.muted)
            Text("Updated \(d.generatedAk ?? WeatherFormat.timeLabel(cur?.time))")
                .font(.caption)
                .foregroundStyle(WXTheme.dim)
        }
        .wxCard()
    }

    private func metaLine(_ cur: CurrentConditions?) -> String {
        var parts: [String] = []
        if let chill = cur?.windChillF, chill != cur?.tempF {
            parts.append("Feels \(WeatherFormat.temp(chill, celsius: store.celsius))")
        }
        if (cur?.windMph ?? 0) == 0 {
            parts.append("Calm")
        } else {
            parts.append("Wind \(cur?.windDir ?? "") \(Int((cur?.windMph ?? 0).rounded())) mph")
        }
        if let h = cur?.humidity { parts.append("Humidity \(Int(h.rounded()))%") }
        if let p = cur?.pressureInhg { parts.append(String(format: "%.2f inHg", p)) }
        return parts.joined(separator: "   ")
    }

    private func auroraCard(_ d: WeatherPayload) -> some View {
        let au = d.aurora!
        let chance = au.chance?.isEmpty == false ? au.chance! : (KpScale.chance(au.kpNow) ?? "")
        return VStack(alignment: .leading, spacing: 8) {
            SectionTitle(text: "Aurora forecast")
            HStack(alignment: .center, spacing: 12) {
                KpDialView(kp: au.kpNow, size: 96)
                VStack(alignment: .leading, spacing: 4) {
                    Text(chance.isEmpty ? "Kp \(KpScale.format(au.kpNow))" : "\(chance) viewing")
                        .font(.title3.bold())
                        .foregroundStyle(KpScale.chanceColor(chance))
                    if let outlook = au.outlook, !outlook.isEmpty {
                        Text("\(outlook)  ·  now \(KpScale.format(au.kpNow))")
                            .font(.subheadline)
                            .foregroundStyle(WXTheme.text)
                    }
                    if let p = au.ovationProb {
                        Text("\(p)% chance overhead (OVATION)")
                            .font(.caption)
                            .foregroundStyle(WXTheme.muted)
                    }
                }
            }
            if let periods = au.periods, !periods.isEmpty {
                HStack {
                    ForEach(Array(periods.prefix(6))) { pr in
                        VStack {
                            Text(pr.tAk ?? "")
                            Text(KpScale.format(pr.kp))
                        }
                        .font(.caption.bold())
                        .foregroundStyle(KpScale.bandColor(pr.kp ?? 0))
                        .frame(maxWidth: .infinity)
                    }
                }
            }
            Text("Fairbanks sits under the auroral oval, so Kp 2–3 is often enough on a dark, clear night. Source: NOAA SWPC.")
                .font(.caption)
                .foregroundStyle(WXTheme.dim)
        }
        .wxCard()
    }

    private func hourlyStrip(_ hourly: [HourForecast]) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            SectionTitle(text: "Next hours")
            ScrollView(.horizontal, showsIndicators: false) {
                HStack(spacing: 8) {
                    ForEach(Array(hourly.prefix(48))) { h in
                        VStack(spacing: 4) {
                            Text(WeatherFormat.hourLabel(h.t)).font(.caption).foregroundStyle(WXTheme.muted)
                            WeatherIconView(icon: h.icon, size: 36)
                            Text(WeatherFormat.temp(h.tempF, celsius: store.celsius))
                                .font(.headline)
                                .foregroundStyle(.white)
                            if let pop = h.pop, pop >= 10 {
                                Text("\(pop)%").font(.caption2).foregroundStyle(WXTheme.pop)
                            }
                            if WeatherFormat.isSnowy(icon: h.icon, short: h.short) {
                                Text("Snow")
                                    .font(.caption2.bold())
                                    .padding(.horizontal, 8)
                                    .padding(.vertical, 2)
                                    .background(Color(red: 220/255, green: 243/255, blue: 1).opacity(0.9))
                                    .foregroundStyle(Color(red: 10/255, green: 50/255, blue: 80/255))
                                    .clipShape(Capsule())
                            }
                        }
                        .padding(8)
                        .background(Color.black.opacity(0.28))
                        .clipShape(RoundedRectangle(cornerRadius: 14, style: .continuous))
                    }
                }
            }
        }
        .wxCard()
    }

    private func alertCard(_ alert: WeatherAlert) -> some View {
        let open = expandedAlerts.contains(alert.id)
        return VStack(alignment: .leading, spacing: 6) {
            Text(alert.event ?? "Alert")
                .font(.headline)
                .foregroundStyle(WXTheme.alertTitle)
            Text(alert.headline ?? alert.description ?? "")
                .font(.subheadline)
                .foregroundStyle(WXTheme.text)
                .lineLimit(open ? nil : 4)
            if let ends = alert.endsAk, !ends.isEmpty {
                Text("Until \(ends)").font(.caption).foregroundStyle(Color(red: 242/255, green: 201/255, blue: 160/255))
            }
            if open {
                Text(alert.bodyText).font(.subheadline).foregroundStyle(WXTheme.text)
                if !alert.instructionBody.isEmpty {
                    Text("What to do").font(.subheadline.bold()).foregroundStyle(WXTheme.alertTitle)
                    Text(alert.instructionBody).font(.subheadline).foregroundStyle(WXTheme.text)
                }
                if let url = alert.url, let link = URL(string: url) {
                    Link("Full alert on weather.gov", destination: link)
                }
            }
            Text(open ? "Hide details ▴" : "Tap for details ▾")
                .font(.caption)
                .foregroundStyle(WXTheme.alertTitle)
        }
        .padding(14)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(WXTheme.alert)
        .clipShape(RoundedRectangle(cornerRadius: 18, style: .continuous))
        .onTapGesture {
            if open { expandedAlerts.remove(alert.id) } else { expandedAlerts.insert(alert.id) }
        }
    }

    private func coldestCard(_ d: WeatherPayload) -> some View {
        let rows = d.coldestRows(includeHome: store.showHomeStations)
        let shown = store.showHomeStations ? Array(rows.prefix(15)) : rows
        return VStack(alignment: .leading, spacing: 8) {
            HStack {
                SectionTitle(text: "Coldest right now")
                Spacer()
                NavigationLink("Stations", value: Route.stations)
                    .font(.caption)
                NavigationLink("Map", value: Route.map)
                    .font(.caption)
            }
            Text("Live air temperatures from Fairbanks-area stations, coldest first. Rows marked Estimate average nearby stations for areas with no live station of their own.")
                .font(.caption)
                .foregroundStyle(WXTheme.dim)
            ForEach(shown) { row in
                HStack {
                    VStack(alignment: .leading, spacing: 2) {
                        Text(row.name)
                            .foregroundStyle(row.estimateStations != nil ? WXTheme.estimate : (row.unofficial ? WXTheme.unofficial : WXTheme.text))
                        if let n = row.estimateStations {
                            Text("Estimate · \(n) stations").font(.caption2).foregroundStyle(WXTheme.estimate)
                        } else if row.unofficial, let net = row.networkLabel {
                            Text("Unofficial · \(net)").font(.caption2).foregroundStyle(WXTheme.unofficial)
                        }
                    }
                    Spacer()
                    Text((row.estimateStations != nil ? "~" : "") + WeatherFormat.tempUnit(row.tempF, celsius: store.celsius))
                        .foregroundStyle(WXTheme.accent)
                        .italic(row.estimateStations != nil)
                }
                .font(.subheadline)
            }
            if store.showHomeStations && rows.count > 15 {
                NavigationLink("+\(rows.count - 15) more stations · tap for all", value: Route.stations)
                    .font(.caption)
            }
        }
        .wxCard()
    }

    private func forecastCard(_ d: WeatherPayload) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            SectionTitle(text: "7-day forecast")
            HStack {
                Spacer()
                Text("High").font(.caption).foregroundStyle(WXTheme.dim).frame(width: 44, alignment: .trailing)
                Text("Low").font(.caption).foregroundStyle(WXTheme.dim).frame(width: 44, alignment: .trailing)
            }
            ForEach(d.forecastDays) { day in
                HStack {
                    VStack(alignment: .leading) {
                        Text(day.label).font(.headline).foregroundStyle(WXTheme.text)
                        Text(day.short).font(.caption).foregroundStyle(WXTheme.dim).lineLimit(1)
                    }
                    Spacer()
                    WeatherIconView(icon: day.icon, size: 36)
                    Text(day.highF == nil ? "" : WeatherFormat.temp(day.highF, celsius: store.celsius))
                        .font(.headline)
                        .frame(width: 44, alignment: .trailing)
                    Text(day.lowF == nil ? "" : WeatherFormat.temp(day.lowF, celsius: store.celsius))
                        .foregroundStyle(WXTheme.muted)
                        .frame(width: 44, alignment: .trailing)
                }
            }
        }
        .wxCard()
    }

    private func aviationCard(_ d: WeatherPayload) -> some View {
        let av = d.aviation!
        return VStack(alignment: .leading, spacing: 8) {
            HStack {
                SectionTitle(text: "PAFA aviation")
                Text(av.category ?? "—")
                    .font(.caption.bold())
                    .padding(.horizontal, 10)
                    .padding(.vertical, 3)
                    .background(FlightCategory.color(av.category))
                    .foregroundStyle(.white)
                    .clipShape(Capsule())
            }
            Text("Fairbanks Intl · METAR \(av.metar?.timeAk ?? "") · \(av.categoryName ?? "")")
                .font(.caption)
                .foregroundStyle(WXTheme.dim)
            if let m = av.metar {
                HStack {
                    avCell("Wind", m.wind)
                    avCell("Visibility", m.visibility)
                }
                HStack {
                    avCell("Ceiling", m.ceiling)
                    avCell("Temp / dew point", "\(m.tempF.map { "\(Int($0.rounded()))°F" } ?? "—") / \(m.dewpointF.map { "\(Int($0.rounded()))°F" } ?? "—")")
                }
            }
            Text("TAF  \(av.taf?.summary ?? "unavailable right now")")
                .font(.subheadline)
                .foregroundStyle(WXTheme.text)
            if let n = av.notams {
                Text("NOTAMs  \(n.count ?? 0) active" + ((n.closures ?? 0) > 0 ? "  ·  \(n.closures!) closure" : ""))
                    .font(.subheadline)
                    .foregroundStyle(WXTheme.text)
            }
            Text("Tap for METAR, TAF and every NOTAM ›")
                .font(.caption)
                .foregroundStyle(WXTheme.pop)
        }
        .wxCard()
    }

    private func avCell(_ k: String, _ v: String?) -> some View {
        VStack(alignment: .leading) {
            Text(k.uppercased()).font(.caption2).foregroundStyle(WXTheme.dim)
            Text(v ?? "—").font(.subheadline.bold()).foregroundStyle(WXTheme.text)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }

    private var airportSearchCard: some View {
        AirportSearchCard()
    }

    @ViewBuilder
    private func daylightCard(_ d: WeatherPayload) -> some View {
        if let dl = d.daylight {
            VStack(alignment: .leading, spacing: 6) {
                SectionTitle(text: "Daylight")
                Text("Sunrise \(dl.sunrise ?? "—")  ·  Sunset \(dl.sunset ?? "—")")
                    .foregroundStyle(WXTheme.text)
                let mins = dl.min ?? dl.calcMin ?? 0
                let change = dl.changeMin.map { "  ·  \(abs($0)) min \($0 < 0 ? "less" : "more") than yesterday" } ?? ""
                Text("Daylight \(WeatherFormat.minutes(mins))\(change)")
                    .foregroundStyle(WXTheme.text)
            }
            .wxCard()
        }
    }

    @ViewBuilder
    private func climateCard(_ d: WeatherPayload) -> some View {
        if let hdd = d.climate?.today?.hdd {
            VStack(alignment: .leading, spacing: 6) {
                SectionTitle(text: "Heating degree days")
                Text("Base 65°F at Fairbanks Intl.").foregroundStyle(WXTheme.muted)
                if let day = hdd.day { Text("Today \(hddLine(day))") }
                if let mtd = hdd.mtd { Text("Month to date \(hddLine(mtd))") }
                if let season = hdd.season { Text("Since July 1 \(hddLine(season))") }
            }
            .foregroundStyle(WXTheme.text)
            .wxCard()
        }
    }

    private func hddLine(_ v: HDDValue) -> String {
        var s = v.observed.map { String(format: "%.0f", $0) } ?? "—"
        if let n = v.normal { s += "  (normal \(Int(n.rounded())))" }
        if let y = v.lastYear { s += "  last season \(Int(y.rounded()))" }
        return s
    }

    @ViewBuilder
    private func airQualityCard(_ d: WeatherPayload) -> some View {
        if let aq = d.airQuality {
            VStack(alignment: .leading, spacing: 6) {
                SectionTitle(text: "Air quality and inversion")
                ForEach(aq.sites ?? []) { site in
                    Text("\(site.name ?? "")  AQI \(site.aqi.map { String(Int($0.rounded())) } ?? "—") \(site.category ?? "")")
                        .foregroundStyle(WXTheme.text)
                }
                if let inv = aq.inversion {
                    Text("\(inv.strength ?? "")  \(inv.diffF.map { String(format: "%.0f°F", $0) } ?? "") (3 m \(inv.t3mF.map { String(format: "%.0f°", $0) } ?? "") / 23 m \(inv.t23mF.map { String(format: "%.0f°", $0) } ?? ""))")
                        .foregroundStyle(WXTheme.text)
                }
            }
            .wxCard()
        }
    }
}
