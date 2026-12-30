import SwiftUI

enum WXTheme {
    static let night = Color(red: 10/255, green: 16/255, blue: 22/255)
    static let card = Color(red: 15/255, green: 42/255, blue: 56/255)
    static let text = Color(red: 242/255, green: 248/255, blue: 251/255)
    static let muted = Color(red: 185/255, green: 211/255, blue: 223/255)
    static let dim = Color(red: 138/255, green: 168/255, blue: 181/255)
    static let accent = Color(red: 92/255, green: 207/255, blue: 230/255)
    static let pop = Color(red: 159/255, green: 227/255, blue: 245/255)
    static let cold = Color(red: 126/255, green: 200/255, blue: 255/255)
    static let alert = Color(red: 58/255, green: 28/255, blue: 28/255)
    static let alertTitle = Color(red: 1, green: 209/255, blue: 102/255)
    static let unofficial = Color(red: 1, green: 212/255, blue: 138/255)
    static let estimate = Color(red: 158/255, green: 216/255, blue: 245/255)
    static let warn = Color(red: 1, green: 196/255, blue: 87/255)
}

enum KpScale {
    static func chance(_ kp: Double?) -> String? {
        guard let kp else { return nil }
        if kp < 2 { return "Low" }
        if kp < 3.5 { return "Fair" }
        if kp < 5 { return "Good" }
        return "Great"
    }

    static func chanceColor(_ chance: String?) -> Color {
        switch chance {
        case "Fair": return Color(red: 184/255, green: 1, blue: 196/255)
        case "Good": return Color(red: 212/255, green: 1, blue: 106/255)
        case "Great": return Color(red: 1, green: 154/255, blue: 227/255)
        default: return Color(red: 197/255, green: 212/255, blue: 232/255)
        }
    }

    static func bandColor(_ kp: Double) -> Color {
        if kp < 2 { return Color(red: 34/255, green: 197/255, blue: 94/255) }
        if kp < 3 { return Color(red: 74/255, green: 222/255, blue: 128/255) }
        if kp < 3.5 { return Color(red: 163/255, green: 230/255, blue: 53/255) }
        if kp < 4 { return Color(red: 250/255, green: 204/255, blue: 21/255) }
        if kp < 5 { return Color(red: 245/255, green: 158/255, blue: 11/255) }
        if kp < 6 { return Color(red: 249/255, green: 115/255, blue: 22/255) }
        if kp < 7 { return Color(red: 239/255, green: 68/255, blue: 68/255) }
        if kp < 8 { return Color(red: 220/255, green: 38/255, blue: 38/255) }
        return Color(red: 192/255, green: 38/255, blue: 211/255)
    }

    static func format(_ kp: Double?) -> String {
        guard let kp else { return "—" }
        let v = (kp * 10).rounded() / 10
        if abs(v - v.rounded()) < 0.05 { return String(Int(v.rounded())) }
        return String(format: "%.1f", v)
    }
}

enum FlightCategory {
    static func color(_ cat: String?) -> Color {
        switch cat {
        case "VFR": return Color(red: 22/255, green: 163/255, blue: 74/255)
        case "MVFR": return Color(red: 37/255, green: 99/255, blue: 235/255)
        case "IFR": return Color(red: 220/255, green: 38/255, blue: 38/255)
        case "LIFR": return Color(red: 192/255, green: 38/255, blue: 211/255)
        default: return Color(red: 100/255, green: 116/255, blue: 139/255)
        }
    }
}
