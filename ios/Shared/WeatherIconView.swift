import SwiftUI

struct WeatherIconView: View {
    var icon: String?
    var size: CGFloat = 36

    var body: some View {
        let name = WeatherFormat.iconName(icon)
        Image(name)
            .resizable()
            .scaledToFit()
            .frame(width: size, height: size)
            .accessibilityHidden(true)
    }
}
