import SwiftUI

struct KpDialView: View {
    var kp: Double?
    var size: CGFloat = 96

    var body: some View {
        Canvas { context, canvasSize in
            let s = min(canvasSize.width, canvasSize.height)
            let cx = s / 2
            let cy = s * 0.58
            let stroke = s * 0.11
            let r = s * 0.38
            let start = Angle.degrees(150)
            let sweep = 240.0
            var track = Path()
            track.addArc(center: CGPoint(x: cx, y: cy), radius: r, startAngle: start, endAngle: .degrees(150 + sweep), clockwise: false)
            context.stroke(track, with: .color(Color.white.opacity(0.12)), style: StrokeStyle(lineWidth: stroke, lineCap: .round))

            let stops: [Double] = [0, 2, 3, 3.5, 4, 5, 6, 7, 8, 9]
            for i in 0..<(stops.count - 1) {
                var band = Path()
                let a0 = 150 + sweep * (stops[i] / 9)
                let a1 = 150 + sweep * (stops[i + 1] / 9)
                band.addArc(center: CGPoint(x: cx, y: cy), radius: r, startAngle: .degrees(a0), endAngle: .degrees(a1), clockwise: false)
                context.stroke(band, with: .color(KpScale.bandColor(stops[i + 1])), style: StrokeStyle(lineWidth: stroke, lineCap: .butt))
            }

            if let kp {
                let value = min(9, max(0, kp))
                let ang = (150 + sweep * (value / 9)) * .pi / 180
                let inner = r - stroke * 1.15
                let outer = r + stroke * 0.85
                var needle = Path()
                needle.move(to: CGPoint(x: cx + inner * CGFloat(cos(ang)), y: cy + inner * CGFloat(sin(ang))))
                needle.addLine(to: CGPoint(x: cx + outer * CGFloat(cos(ang)), y: cy + outer * CGFloat(sin(ang))))
                context.stroke(needle, with: .color(.white), style: StrokeStyle(lineWidth: max(3, s * 0.035), lineCap: .round))
            }

            let num = Text(KpScale.format(kp)).font(.system(size: s * 0.26, weight: .bold)).foregroundColor(.white)
            context.draw(num, at: CGPoint(x: cx, y: cy - s * 0.02))
            let sub = Text("Kp").font(.system(size: s * 0.11, weight: .bold)).foregroundColor(WXTheme.muted)
            context.draw(sub, at: CGPoint(x: cx, y: cy + s * 0.16))
        }
        .frame(width: size, height: size)
        .accessibilityLabel("Kp \(KpScale.format(kp))")
    }
}
