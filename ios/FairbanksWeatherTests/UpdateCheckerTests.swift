import XCTest
@testable import Fairbanks_Weather

final class UpdateCheckerTests: XCTestCase {
    func testVersionCompare() {
        XCTAssertTrue(AppUpdateChecker.isNewer("1.4.1", than: "1.4.0"))
        XCTAssertTrue(AppUpdateChecker.isNewer("1.5.0", than: "1.4.9"))
        XCTAssertTrue(AppUpdateChecker.isNewer("2.0", than: "1.9.9"))
        XCTAssertFalse(AppUpdateChecker.isNewer("1.4.0", than: "1.4.0"))
        XCTAssertFalse(AppUpdateChecker.isNewer("1.3.12", than: "1.4.0"))
        XCTAssertFalse(AppUpdateChecker.isNewer("1.4", than: "1.4.0"))
    }

    func testParseLookup() {
        let json = """
        {"resultCount":1,"results":[{"version":"1.4.1","trackViewUrl":"https://apps.apple.com/app/id123","trackId":123}]}
        """.data(using: .utf8)!
        let info = AppUpdateChecker.parseLookup(json)
        XCTAssertEqual(info?.version, "1.4.1")
        XCTAssertEqual(info?.trackViewURL.absoluteString, "https://apps.apple.com/app/id123")
    }

    func testEmptyLookupIsUnpublished() {
        let json = """
        {"resultCount":0,"results":[]}
        """.data(using: .utf8)!
        XCTAssertNil(AppUpdateChecker.parseLookup(json))
    }
}
