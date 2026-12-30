import SwiftUI
import MapKit

struct AviationDetailView: View {
    @EnvironmentObject var store: WeatherStore

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 12) {
                if let av = store.payload?.aviation {
                    header(av)
                    if let m = av.metar { metarBlock(m) }
                    if let recent = av.recent, !recent.isEmpty {
                        SectionTitle(text: "Recent observations")
                        ForEach(Array(recent.enumerated()), id: \.offset) { _, m in
                            Text(m.raw ?? "").font(.caption.monospaced()).foregroundStyle(WXTheme.muted)
                        }
                    }
                    if let taf = av.taf { tafBlock(taf) }
                    if let n = av.notams { notamBlock(n) }
                    Text(av.disclaimer ?? "Not for flight planning; use official sources.")
                        .font(.caption)
                        .foregroundStyle(WXTheme.warn)
                } else {
                    Text("Aviation data is not loaded yet.").foregroundStyle(WXTheme.muted)
                }
            }
            .padding(16)
        }
        .background(WXTheme.night.ignoresSafeArea())
        .navigationTitle("PAFA aviation")
        .navigationBarTitleDisplayMode(.inline)
    }

    private func header(_ av: AviationSummary) -> some View {
        HStack {
            VStack(alignment: .leading) {
                Text(av.name ?? "Fairbanks International").font(.headline).foregroundStyle(WXTheme.text)
                Text(av.updatedAk ?? "").font(.caption).foregroundStyle(WXTheme.dim)
            }
            Spacer()
            Text(av.category ?? "—")
                .font(.caption.bold())
                .padding(.horizontal, 10)
                .padding(.vertical, 4)
                .background(FlightCategory.color(av.category))
                .clipShape(Capsule())
        }
        .wxCard()
    }

    private func metarBlock(_ m: MetarReport) -> some View {
        VStack(alignment: .leading, spacing: 6) {
            SectionTitle(text: "METAR")
            Text(m.timeAkFull ?? m.timeAk ?? "").font(.caption).foregroundStyle(WXTheme.dim)
            Text(m.summary ?? "").foregroundStyle(WXTheme.text)
            Text("Wind \(m.wind ?? "—")")
            Text("Visibility \(m.visibility ?? "—")")
            Text("Ceiling \(m.ceiling ?? "—")")
            Text("Sky \(m.sky ?? "—")")
            Text("Weather \(m.weather ?? "—")")
            Text("Altimeter \(m.altimeter ?? "—")")
            Text(m.raw ?? "").font(.caption.monospaced()).foregroundStyle(WXTheme.muted)
        }
        .foregroundStyle(WXTheme.text)
        .wxCard()
    }

    private func tafBlock(_ taf: TafReport) -> some View {
        VStack(alignment: .leading, spacing: 6) {
            SectionTitle(text: "TAF")
            Text(taf.summary ?? "").foregroundStyle(WXTheme.text)
            Text(taf.validAk ?? "").font(.caption).foregroundStyle(WXTheme.dim)
            ForEach(taf.periods ?? []) { p in
                VStack(alignment: .leading, spacing: 2) {
                    Text("\(p.change ?? "") · \(p.label ?? "")").font(.subheadline.bold())
                    Text("\(p.category ?? "") · \(p.wind ?? "") · \(p.visibility ?? "") · \(p.weather ?? "")")
                        .font(.caption)
                    Text(p.sky ?? "").font(.caption).foregroundStyle(WXTheme.muted)
                }
                .foregroundStyle(WXTheme.text)
            }
            Text(taf.raw ?? "").font(.caption.monospaced()).foregroundStyle(WXTheme.muted)
        }
        .wxCard()
    }

    private func notamBlock(_ n: NotamBlock) -> some View {
        VStack(alignment: .leading, spacing: 6) {
            SectionTitle(text: "NOTAMs")
            Text("\(n.count ?? 0) active · \(n.closures ?? 0) closures · \(n.navOutages ?? 0) nav outages")
                .foregroundStyle(WXTheme.text)
            ForEach(n.items ?? []) { item in
                VStack(alignment: .leading, spacing: 2) {
                    Text("\(item.number ?? "")  \(item.category ?? "")")
                        .font(.caption.bold())
                        .foregroundStyle(item.flag == "closure" ? Color.red : WXTheme.accent)
                    Text(item.text ?? "").font(.caption).foregroundStyle(WXTheme.text)
                    Text("\(item.startAk ?? "") – \(item.endAk ?? "")").font(.caption2).foregroundStyle(WXTheme.dim)
                }
            }
        }
        .wxCard()
    }
}

struct AirportSearchCard: View {
    @State private var query = ""
    @State private var hits: [AirportHit] = []
    @State private var recents: [String] = UserDefaults.standard.stringArray(forKey: "av.recents") ?? []
    @State private var searching = false

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            SectionTitle(text: "Other airports & flight plan")
            Text("Weather, TAF and NOTAMs for any US airport, plus a simple flight plan with weather alerts at both ends.")
                .font(.caption)
                .foregroundStyle(WXTheme.dim)
            TextField("PAFA, FAI, PANC, 2AK, Anchorage…", text: $query)
                .textInputAutocapitalization(.characters)
                .autocorrectionDisabled()
                .padding(10)
                .background(Color(red: 15/255, green: 34/255, blue: 48/255))
                .clipShape(RoundedRectangle(cornerRadius: 10))
                .foregroundStyle(WXTheme.text)
                .onChange(of: query) { _, q in
                    Task { await suggest(q) }
                }
            if searching { ProgressView().tint(WXTheme.accent) }
            ForEach(hits.prefix(6)) { hit in
                NavigationLink(value: Route.airport(hit.displayId)) {
                    VStack(alignment: .leading) {
                        Text("\(hit.displayId)  \(hit.name ?? "")").foregroundStyle(WXTheme.text)
                        Text("\(hit.city ?? ""), \(hit.state ?? "")").font(.caption).foregroundStyle(WXTheme.dim)
                    }
                }
            }
            HStack {
                NavigationLink("Search", value: Route.airport(query.trimmingCharacters(in: .whitespaces)))
                    .disabled(query.trimmingCharacters(in: .whitespaces).isEmpty)
                Spacer()
                NavigationLink("Flight plan", value: Route.plan)
            }
            if !recents.isEmpty {
                Text("Recent").font(.caption).foregroundStyle(WXTheme.dim)
                ForEach(recents, id: \.self) { id in
                    NavigationLink(id, value: Route.airport(id)).font(.caption)
                }
            }
            Text("Not for flight planning; get an official briefing (1-800-WX-BRIEF / 1800wxbrief.com).")
                .font(.caption)
                .foregroundStyle(WXTheme.warn)
        }
        .wxCard()
    }

    private func suggest(_ q: String) async {
        let trimmed = q.trimmingCharacters(in: .whitespaces)
        guard trimmed.count >= 2 else { hits = []; return }
        searching = true
        defer { searching = false }
        hits = (try? await AviationAPI.search(trimmed)) ?? []
    }
}

struct AirportWeatherView: View {
    var airportId: String
    @State private var data: AirportWeatherResponse?
    @State private var error: String?
    @State private var loading = true

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 12) {
                if loading { ProgressView("Loading airport weather…").tint(WXTheme.accent) }
                if let error { Text(error).foregroundStyle(WXTheme.warn) }
                if let data {
                    airportBody(data)
                }
            }
            .padding(16)
        }
        .background(WXTheme.night.ignoresSafeArea())
        .navigationTitle(airportId.uppercased())
        .navigationBarTitleDisplayMode(.inline)
        .task { await load() }
    }

    @ViewBuilder
    private func airportBody(_ data: AirportWeatherResponse) -> some View {
        HStack {
            VStack(alignment: .leading) {
                Text(data.airport?.name ?? airportId).font(.headline).foregroundStyle(WXTheme.text)
                Text(data.updatedAk ?? "").font(.caption).foregroundStyle(WXTheme.dim)
            }
            Spacer()
            Text(data.category ?? "—")
                .font(.caption.bold())
                .padding(.horizontal, 10)
                .padding(.vertical, 4)
                .background(FlightCategory.color(data.category))
                .clipShape(Capsule())
        }
        .wxCard()
        if let m = data.metar {
            VStack(alignment: .leading, spacing: 6) {
                SectionTitle(text: "METAR")
                Text(m.summary ?? "").foregroundStyle(WXTheme.text)
                Text(m.raw ?? "").font(.caption.monospaced()).foregroundStyle(WXTheme.muted)
            }
            .wxCard()
        }
        if let taf = data.taf {
            VStack(alignment: .leading, spacing: 6) {
                SectionTitle(text: "TAF")
                Text(taf.summary ?? "").foregroundStyle(WXTheme.text)
                Text(taf.raw ?? "").font(.caption.monospaced()).foregroundStyle(WXTheme.muted)
            }
            .wxCard()
        }
        if let n = data.notams {
            VStack(alignment: .leading, spacing: 6) {
                SectionTitle(text: "NOTAMs")
                Text("\(n.count ?? 0) active").foregroundStyle(WXTheme.text)
                ForEach(n.items ?? []) { item in
                    Text("\(item.number ?? ""): \(item.text ?? "")")
                        .font(.caption)
                        .foregroundStyle(WXTheme.text)
                }
            }
            .wxCard()
        }
        if let tfrs = data.tfrs?.items, !tfrs.isEmpty {
            VStack(alignment: .leading, spacing: 6) {
                SectionTitle(text: "TFRs within 30 nm")
                ForEach(tfrs) { t in
                    Text("\(t.notam ?? t.title ?? "TFR") · \(t.type ?? "")")
                        .foregroundStyle(WXTheme.text)
                    Text("\(t.whenText) \(t.altitudeText)")
                        .font(.caption)
                        .foregroundStyle(WXTheme.muted)
                }
            }
            .wxCard()
        }
        Text(data.disclaimer ?? "Not for flight planning; use official sources.")
            .font(.caption)
            .foregroundStyle(WXTheme.warn)
    }

    private func load() async {
        loading = true
        defer { loading = false }
        do {
            data = try await AviationAPI.weather(id: airportId)
            var recents = UserDefaults.standard.stringArray(forKey: "av.recents") ?? []
            let id = airportId.uppercased()
            recents.removeAll { $0 == id }
            recents.insert(id, at: 0)
            UserDefaults.standard.set(Array(recents.prefix(8)), forKey: "av.recents")
        } catch {
            self.error = error.localizedDescription
        }
    }
}

struct FlightPlanView: View {
    @State private var origin = "PAFA"
    @State private var dest = ""
    @State private var via = ""
    @State private var speed = 120.0
    @State private var plan: FlightPlanResponse?
    @State private var error: String?
    @State private var loading = false

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 12) {
                TextField("Origin", text: $origin).textInputAutocapitalization(.characters)
                TextField("Destination", text: $dest).textInputAutocapitalization(.characters)
                TextField("Waypoints (optional, separated by ;)", text: $via).textInputAutocapitalization(.characters)
                Stepper("Cruise \(Int(speed)) kt", value: $speed, in: 60...250, step: 5)
                Button("Create flight plan") { Task { await run() } }
                    .buttonStyle(.borderedProminent)
                    .tint(WXTheme.accent)
                    .disabled(origin.isEmpty || dest.isEmpty || loading)
                if loading { ProgressView().tint(WXTheme.accent) }
                if let error { Text(error).foregroundStyle(WXTheme.warn) }
                if let plan { planBody(plan) }
                Text("Not for flight planning; get an official briefing (1-800-WX-BRIEF / 1800wxbrief.com).")
                    .font(.caption)
                    .foregroundStyle(WXTheme.warn)
            }
            .padding(16)
            .textFieldStyle(.roundedBorder)
        }
        .background(WXTheme.night.ignoresSafeArea())
        .navigationTitle("Flight plan")
        .navigationBarTitleDisplayMode(.inline)
    }

    @ViewBuilder
    private func planBody(_ plan: FlightPlanResponse) -> some View {
        VStack(alignment: .leading, spacing: 6) {
            Text(plan.overall?.headline ?? "Route").font(.headline).foregroundStyle(WXTheme.text)
            Text("\(plan.distanceNm.map { String(format: "%.1f nm", $0) } ?? "")  ·  \(plan.compass ?? "")  ·  \(plan.eteMin.map { "\(Int($0.rounded())) min" } ?? "")")
                .foregroundStyle(WXTheme.muted)
            Text("Depart \(plan.departAk ?? "")  ·  Arrive \(plan.arriveAk ?? "")")
                .font(.caption)
                .foregroundStyle(WXTheme.dim)
            ForEach(plan.overall?.reasons ?? [], id: \.self) { Text($0).font(.caption).foregroundStyle(WXTheme.text) }
        }
        .wxCard()
        if let path = plan.path, path.count >= 2 {
            Map {
                MapPolyline(coordinates: path.compactMap { pair in
                    guard pair.count >= 2 else { return nil }
                    return CLLocationCoordinate2D(latitude: pair[0], longitude: pair[1])
                })
                .stroke(WXTheme.accent, lineWidth: 3)
                ForEach(plan.route ?? []) { fix in
                    if let lat = fix.lat, let lon = fix.lon {
                        Marker(fix.rawId ?? fix.name ?? "", coordinate: CLLocationCoordinate2D(latitude: lat, longitude: lon))
                    }
                }
            }
            .frame(height: 240)
            .clipShape(RoundedRectangle(cornerRadius: 16))
        }
        ForEach(plan.ends ?? []) { end in
            VStack(alignment: .leading, spacing: 4) {
                Text("\(end.label ?? "") \(end.airport?.displayId ?? "")").font(.headline).foregroundStyle(WXTheme.accent)
                Text(end.whenAk ?? "").font(.caption).foregroundStyle(WXTheme.dim)
                Text(end.metar?.summary ?? end.category ?? "").foregroundStyle(WXTheme.text)
                ForEach(end.reasons ?? [], id: \.self) { Text($0).font(.caption).foregroundStyle(WXTheme.muted) }
            }
            .wxCard()
        }
        if let tfrs = plan.tfrs?.items, !tfrs.isEmpty {
            VStack(alignment: .leading, spacing: 6) {
                SectionTitle(text: "Along the route")
                ForEach(tfrs) { t in
                    Text("\(t.notam ?? t.title ?? "TFR") · \(t.type ?? "")").foregroundStyle(WXTheme.text)
                    Text(t.whenText).font(.caption).foregroundStyle(WXTheme.muted)
                }
            }
            .wxCard()
        }
    }

    private func run() async {
        loading = true
        error = nil
        defer { loading = false }
        do {
            plan = try await AviationAPI.plan(from: origin, to: dest, via: via, speed: speed)
        } catch {
            self.error = error.localizedDescription
        }
    }
}
