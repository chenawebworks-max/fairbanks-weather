import SwiftUI

struct StationsView: View {
    @EnvironmentObject var store: WeatherStore

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 12) {
                Text("Fairbanks-area communities. If a place has no live station, the nearest reporting station is named. Estimated temperatures average nearby stations after dropping stale, elevation-mismatched, and outlier readings.")
                    .font(.caption)
                    .foregroundStyle(WXTheme.dim)
                ForEach(store.payload?.communities ?? []) { c in
                    communityCard(c)
                }
                Toggle("Show home stations (unofficial)", isOn: $store.showHomeStations)
                    .tint(WXTheme.accent)
                    .foregroundStyle(WXTheme.text)
                NavigationLink("Map of home and official stations", value: Route.map)
                Text("Personal weather stations around Fairbanks: citizen (CWOP) and amateur-radio APRS stations, plus public Ambient Weather Network stations (locations rounded to about 1 km). Readings older than 2 hours and obvious bad readings are left out. Not quality-controlled like official stations.")
                    .font(.caption)
                    .foregroundStyle(WXTheme.dim)
                if store.showHomeStations {
                    ForEach(store.payload?.homeStations?.stations ?? []) { s in
                        stationRow(s, unofficial: true)
                    }
                }
                SectionTitle(text: "All live stations")
                ForEach(store.payload?.stations ?? []) { s in
                    stationRow(s, unofficial: false)
                }
            }
            .padding(16)
        }
        .background(WXTheme.night.ignoresSafeArea())
        .navigationTitle("Stations")
        .navigationBarTitleDisplayMode(.inline)
    }

    private func communityCard(_ c: CommunityReading) -> some View {
        VStack(alignment: .leading, spacing: 6) {
            Text(c.name ?? "").font(.headline).foregroundStyle(WXTheme.accent)
            if let est = c.estimate, let t = est.tempF {
                Text("~\(WeatherFormat.tempUnit(t, celsius: store.celsius))  est. from \(est.nUsed ?? 0) nearby stations")
                    .foregroundStyle(WXTheme.estimate)
                if let dropped = est.nDropped {
                    Text("Dropped \(dropped)  ·  range \(WeatherFormat.tempUnit(est.minF, celsius: store.celsius)) to \(WeatherFormat.tempUnit(est.maxF, celsius: store.celsius))")
                        .font(.caption)
                        .foregroundStyle(WXTheme.muted)
                }
            } else if c.noLocalStation == true {
                if let reason = c.estimateUnavailable, !reason.isEmpty {
                    Text("No regional estimate: \(reason).").foregroundStyle(WXTheme.muted)
                }
                if let st = c.station {
                    Text("No live station in \(c.name ?? "this area"). Nearest reporting: \(st.name ?? "") (\(st.rawId ?? "")), \(st.distanceMi.map { String(format: "%.1f mi", $0) } ?? ""), \(WeatherFormat.tempUnit(st.tempF, celsius: store.celsius))")
                        .foregroundStyle(WXTheme.text)
                } else {
                    Text("No live observing station right now.").foregroundStyle(WXTheme.muted)
                }
            } else if let st = c.station {
                Text("\(st.name ?? "") (\(st.rawId ?? ""))  \(WeatherFormat.tempUnit(st.tempF, celsius: store.celsius))")
                    .foregroundStyle(WXTheme.text)
            } else {
                Text("No observation right now.").foregroundStyle(WXTheme.muted)
            }
        }
        .wxCard()
    }

    private func stationRow(_ s: StationReading, unofficial: Bool) -> some View {
        HStack {
            VStack(alignment: .leading) {
                Text(s.name ?? s.id).foregroundStyle(unofficial ? WXTheme.unofficial : WXTheme.text)
                Text(unofficial ? "Unofficial · \(s.network ?? s.source ?? "") · \(s.ageMin.map { "\($0) min ago" } ?? "")" : (s.rawId ?? ""))
                    .font(.caption)
                    .foregroundStyle(WXTheme.dim)
            }
            Spacer()
            Text(WeatherFormat.tempUnit(s.tempF, celsius: store.celsius)).foregroundStyle(WXTheme.accent)
        }
        .padding(.vertical, 4)
    }
}
