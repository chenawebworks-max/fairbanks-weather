import SwiftUI
import MapKit
import CoreLocation

struct MapStation: Identifiable, Hashable {
    var id: String
    var name: String
    var tempF: Double
    var lat: Double
    var lon: Double
    var official: Bool
    var detail: String
}

struct StationMapView: View {
    @EnvironmentObject var store: WeatherStore
    @StateObject private var locator = LocationFinder()
    @State private var position: MapCameraPosition = .region(
        MKCoordinateRegion(
            center: CLLocationCoordinate2D(latitude: 64.84, longitude: -147.72),
            span: MKCoordinateSpan(latitudeDelta: 1.3, longitudeDelta: 1.8)
        )
    )
    @State private var selected: MapStation?

    var body: some View {
        ZStack(alignment: .bottom) {
            Map(position: $position, selection: $selected) {
                ForEach(pins) { pin in
                    Annotation(pin.name, coordinate: CLLocationCoordinate2D(latitude: pin.lat, longitude: pin.lon)) {
                        MapPinLabel(pin: pin, celsius: store.celsius)
                    }
                    .tag(pin)
                }
                if locator.coordinate != nil {
                    UserAnnotation()
                }
            }
            .mapStyle(.standard(elevation: .flat))
            VStack(alignment: .leading, spacing: 8) {
                if let selected {
                    VStack(alignment: .leading, spacing: 4) {
                        Text(selected.name).font(.headline)
                        Text(WeatherFormat.tempUnit(selected.tempF, celsius: store.celsius))
                        Text(selected.official ? "Official" : "Unofficial")
                            .font(.caption)
                        Text(selected.detail).font(.caption).foregroundStyle(WXTheme.muted)
                    }
                    .padding(12)
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .background(WXTheme.card)
                    .clipShape(RoundedRectangle(cornerRadius: 14))
                }
                HStack {
                    legend
                    Spacer()
                    Button("Near me") { locator.request() }
                        .buttonStyle(.borderedProminent)
                        .tint(WXTheme.accent)
                }
                .padding(10)
                .background(.ultraThinMaterial)
                .clipShape(RoundedRectangle(cornerRadius: 12))
            }
            .padding(12)
        }
        .navigationTitle("Station map")
        .navigationBarTitleDisplayMode(.inline)
        .onChange(of: locator.coordinate?.latitude) { _, _ in
            if let c = locator.coordinate {
                position = .region(MKCoordinateRegion(center: c, span: MKCoordinateSpan(latitudeDelta: 0.25, longitudeDelta: 0.35)))
            }
        }
    }

    private var pins: [MapStation] {
        var out: [MapStation] = []
        for s in store.payload?.stations ?? [] {
            guard let t = s.tempF, let lat = s.lat, let lon = s.lon else { continue }
            out.append(MapStation(id: "off-" + s.id, name: s.name ?? s.id, tempF: t, lat: lat, lon: lon, official: true, detail: s.rawId ?? ""))
        }
        for s in store.payload?.homeStations?.stations ?? [] {
            guard let t = s.tempF, let lat = s.lat, let lon = s.lon else { continue }
            out.append(MapStation(
                id: "home-" + s.id,
                name: s.name ?? s.id,
                tempF: t,
                lat: lat,
                lon: lon,
                official: false,
                detail: "\(s.source ?? s.network ?? "Unofficial") · \(s.ageMin.map { "\($0) min ago" } ?? "")"
            ))
        }
        return out
    }

    private var legend: some View {
        HStack(spacing: 8) {
            Capsule().stroke(style: StrokeStyle(lineWidth: 1, dash: [3, 2])).frame(width: 18, height: 12)
            Text("Home").font(.caption2)
            RoundedRectangle(cornerRadius: 2).frame(width: 12, height: 12)
            Text("Official").font(.caption2)
        }
        .foregroundStyle(WXTheme.text)
    }

}

private struct MapPinLabel: View {
    var pin: MapStation
    var celsius: Bool

    var body: some View {
        Text(WeatherFormat.temp(pin.tempF, celsius: celsius))
            .font(.caption2.bold())
            .padding(.horizontal, 6)
            .padding(.vertical, 4)
            .background(tempColor(pin.tempF))
            .foregroundStyle(.black)
            .clipShape(RoundedRectangle(cornerRadius: pin.official ? 4 : 10))
            .overlay(
                RoundedRectangle(cornerRadius: pin.official ? 4 : 10)
                    .stroke(Color.white, style: StrokeStyle(lineWidth: 1, dash: pin.official ? [] : [3, 2]))
            )
    }

    private func tempColor(_ f: Double) -> Color {
        if f <= -30 { return Color(red: 0.45, green: 0.75, blue: 1) }
        if f <= -15 { return Color(red: 0.55, green: 0.85, blue: 0.95) }
        if f <= 0 { return Color(red: 0.7, green: 0.9, blue: 0.7) }
        if f <= 32 { return Color(red: 0.95, green: 0.9, blue: 0.45) }
        return Color(red: 1, green: 0.7, blue: 0.4)
    }
}

final class LocationFinder: NSObject, ObservableObject, CLLocationManagerDelegate {
    @Published var coordinate: CLLocationCoordinate2D?
    private let manager = CLLocationManager()

    override init() {
        super.init()
        manager.delegate = self
        manager.desiredAccuracy = kCLLocationAccuracyHundredMeters
    }

    func request() {
        manager.requestWhenInUseAuthorization()
        manager.requestLocation()
    }

    func locationManager(_ manager: CLLocationManager, didUpdateLocations locations: [CLLocation]) {
        coordinate = locations.last?.coordinate
    }

    func locationManager(_ manager: CLLocationManager, didFailWithError error: Error) {}
}
