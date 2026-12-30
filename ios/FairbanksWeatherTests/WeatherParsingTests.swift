import XCTest
@testable import Fairbanks_Weather

final class WeatherParsingTests: XCTestCase {
    func fixture(_ name: String) throws -> Data {
        let bundle = Bundle(for: WeatherParsingTests.self)
        let url = bundle.url(forResource: name, withExtension: "json", subdirectory: "Fixtures")
            ?? bundle.url(forResource: name, withExtension: "json")
        guard let url else {
            throw XCTSkip("Missing fixture \(name).json")
        }
        return try Data(contentsOf: url)
    }

    func testParsesLiveDataShape() throws {
        let payload = try WeatherDecoder.payload(from: fixture("data"))
        XCTAssertEqual(payload.current?.station?.contains("Fairbanks"), true)
        XCTAssertNotNil(payload.current?.tempF)
        XCTAssertFalse(payload.hourly?.isEmpty ?? true)
        XCTAssertFalse(payload.forecastDays.isEmpty)
        XCTAssertFalse(payload.stations?.isEmpty ?? true)
        XCTAssertNotNil(payload.aurora?.kpNow)
        XCTAssertNotNil(payload.aviation?.metar?.raw)
        XCTAssertFalse(payload.cams?.isEmpty ?? true)
        let cold = payload.coldestRows(includeHome: false)
        XCTAssertFalse(cold.isEmpty)
        XCTAssertEqual(cold, cold.sorted { $0.tempF < $1.tempF })
        XCTAssertTrue(cold.contains { $0.estimateStations != nil })
    }

    func testParsesWidgetSnapshot() throws {
        let snap = try WeatherDecoder.widget(from: fixture("widget"))
        XCTAssertNotNil(snap.tempF)
        XCTAssertFalse(snap.hourly?.isEmpty ?? true)
        XCTAssertNotNil(snap.kp)
    }

    func testTemperatureConversion() {
        XCTAssertEqual(WeatherFormat.temp(-40, celsius: true), "-40°")
        XCTAssertEqual(WeatherFormat.temp(32, celsius: true), "0°")
        XCTAssertEqual(WeatherFormat.temp(-27, celsius: false), "-27°")
        XCTAssertTrue(WeatherFormat.isVeryCold(-1))
        XCTAssertFalse(WeatherFormat.isVeryCold(1))
    }

    func testIconSlug() {
        XCTAssertEqual(WeatherFormat.iconName("night/fog"), "wx_night_fog")
        XCTAssertEqual(WeatherFormat.iconName("day/snow,50/snow,80"), "wx_day_snow")
        XCTAssertEqual(WeatherFormat.iconName(nil), "wx_default")
    }

    func testKpChance() {
        XCTAssertEqual(KpScale.chance(1.2), "Low")
        XCTAssertEqual(KpScale.chance(3.0), "Fair")
        XCTAssertEqual(KpScale.chance(4.0), "Good")
        XCTAssertEqual(KpScale.chance(6.0), "Great")
        XCTAssertEqual(KpScale.format(3.0), "3")
        XCTAssertEqual(KpScale.format(3.3), "3.3")
    }

    func testForecastPairsDayAndNight() throws {
        let payload = try WeatherDecoder.payload(from: fixture("data"))
        let days = payload.forecastDays
        XCTAssertGreaterThanOrEqual(days.count, 6)
        XCTAssertLessThanOrEqual(days.count, 8)
    }
}
