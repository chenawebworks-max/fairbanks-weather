import Foundation

enum WeatherFormat {
    static let alaska = TimeZone(identifier: "America/Anchorage") ?? .gmt

    static func temp(_ f: Double?, celsius: Bool, decimals: Int = 0) -> String {
        guard let f else { return "—" }
        let v = celsius ? (f - 32) * 5 / 9 : f
        if decimals == 0 { return "\(Int(v.rounded()))°" }
        return String(format: "%.\(decimals)f°", v)
    }

    static func tempUnit(_ f: Double?, celsius: Bool, decimals: Int = 1) -> String {
        guard let f else { return "—" }
        let v = celsius ? (f - 32) * 5 / 9 : f
        let unit = celsius ? "C" : "F"
        if decimals == 0 { return "\(Int(v.rounded()))°\(unit)" }
        return String(format: "%.\(decimals)f°%@", v, unit)
    }

    static func isVeryCold(_ f: Double?) -> Bool {
        guard let f else { return false }
        return f <= 0
    }

    static func isSnowy(icon: String?, short: String?) -> Bool {
        let s = ((icon ?? "") + " " + (short ?? "")).lowercased()
        return s.contains("snow") || s.contains("blizzard") || s.contains("sleet")
    }

    static func iconName(_ icon: String?) -> String {
        guard var s = icon?.lowercased().replacingOccurrences(of: "-", with: "_"), !s.isEmpty else {
            return "wx_default"
        }
        if let comma = s.firstIndex(of: ",") {
            s = String(s[..<comma])
        }
        s = s.replacingOccurrences(of: "/", with: "_")
        if !s.hasPrefix("day_") && !s.hasPrefix("night_") {
            s = "day_" + s
        }
        return "wx_" + s
    }

    static func parseISO(_ iso: String?) -> Date? {
        guard let iso, !iso.isEmpty else { return nil }
        let formats = [
            "yyyy-MM-dd'T'HH:mm:ssXXXXX",
            "yyyy-MM-dd'T'HH:mm:ss.SSSXXXXX",
            "yyyy-MM-dd'T'HH:mmXXXXX",
            "yyyy-MM-dd'T'HH:mm:ss",
            "yyyy-MM-dd'T'HH:mm:ss.SSSSSSXXXXX"
        ]
        let df = DateFormatter()
        df.locale = Locale(identifier: "en_US_POSIX")
        for f in formats {
            df.dateFormat = f
            if let d = df.date(from: iso) { return d }
        }
        return ISO8601DateFormatter().date(from: iso)
    }

    static func hourLabel(_ iso: String?) -> String {
        guard let date = parseISO(iso) else { return "" }
        let df = DateFormatter()
        df.locale = Locale(identifier: "en_US")
        df.timeZone = alaska
        df.dateFormat = "ha"
        return df.string(from: date).lowercased()
    }

    static func timeLabel(_ iso: String?) -> String {
        guard let date = parseISO(iso) else { return "" }
        let df = DateFormatter()
        df.locale = Locale(identifier: "en_US")
        df.timeZone = alaska
        df.dateFormat = "h:mm a"
        return df.string(from: date)
    }

    static func weekday(_ iso: String?) -> String {
        guard let date = parseISO(iso) else { return "" }
        let df = DateFormatter()
        df.locale = Locale(identifier: "en_US")
        df.timeZone = alaska
        df.dateFormat = "EEE"
        return df.string(from: date)
    }

    static func dayLabel(name: String?, start: String?) -> String {
        let n = (name ?? "").trimmingCharacters(in: .whitespaces)
        let low = n.lowercased()
        if ["today", "this afternoon", "this morning"].contains(low) { return "Today" }
        if ["tonight", "this evening", "overnight"].contains(low) { return "Tonight" }
        let eee = weekday(start)
        if !eee.isEmpty { return eee }
        let base = n.replacingOccurrences(of: " Night", with: "")
            .replacingOccurrences(of: " Afternoon", with: "")
            .replacingOccurrences(of: " Evening", with: "")
        if base.count >= 3 { return String(base.prefix(3)) }
        return n
    }

    static func reflow(_ text: String?) -> String {
        guard let text, !text.isEmpty else { return "" }
        var paragraphs: [String] = []
        for block in text.replacingOccurrences(of: "\r", with: "").trimmingCharacters(in: .whitespacesAndNewlines)
            .components(separatedBy: "\n\n") {
            var buf = ""
            for raw in block.components(separatedBy: "\n") {
                let line = raw.trimmingCharacters(in: .whitespaces)
                if line.isEmpty { continue }
                if !buf.isEmpty && (line.hasPrefix("*") || line.hasPrefix("-")) {
                    paragraphs.append(buf)
                    buf = ""
                }
                if !buf.isEmpty { buf += " " }
                buf += line
            }
            if !buf.isEmpty { paragraphs.append(buf) }
        }
        return paragraphs.joined(separator: "\n\n")
    }

    static func minutes(_ m: Int) -> String {
        "\(m / 60) hr \(m % 60) min"
    }
}
