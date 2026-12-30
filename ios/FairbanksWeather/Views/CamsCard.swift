import SwiftUI

struct CamsCard: View {
    var cams: [Webcam]
    @State private var enlarged: Webcam?

    var body: some View {
        if cams.isEmpty { EmptyView() }
        else {
            VStack(alignment: .leading, spacing: 10) {
                SectionTitle(text: "Live webcams")
                Text("Stills are copied on the refresh cycle. Tap a picture to enlarge it; use the link under it to open the official camera.")
                    .font(.caption)
                    .foregroundStyle(WXTheme.dim)
                ForEach(cams) { cam in
                    camItem(cam)
                }
            }
            .wxCard()
            .fullScreenCover(item: $enlarged) { cam in
                CamFullView(cam: cam)
            }
        }
    }

    @ViewBuilder
    private func camItem(_ cam: Webcam) -> some View {
        VStack(alignment: .leading, spacing: 6) {
            if let url = cam.stillURL, cam.ok != false {
                Button { enlarged = cam } label: {
                    CachedCamImage(url: url, cacheKey: cam.id)
                        .frame(maxWidth: .infinity)
                        .frame(height: 200)
                        .clipped()
                }
                .buttonStyle(.plain)
            } else {
                Text(cam.note ?? cam.title ?? "Image unavailable right now.")
                    .font(.subheadline)
                    .foregroundStyle(WXTheme.muted)
                    .padding(.vertical, 8)
            }
            Text(cam.title ?? "").font(.headline).foregroundStyle(WXTheme.text)
            if let credit = cam.credit, !credit.isEmpty {
                Text((cam.kind == "live-video" ? credit : "Photo: \(credit)") + takenSuffix(cam))
                    .font(.caption)
                    .foregroundStyle(WXTheme.muted)
            }
            if let page = cam.page, let url = URL(string: page) {
                let label = cam.kind == "live-video" ? "Live video" : (cam.kind == "link" ? "Open cameras" : "Open live camera")
                Link("\(label) ↗", destination: url).font(.caption)
            }
            if cam.note?.contains("Supplementary") == true {
                Text("Supplementary situational-awareness images; not for determining flight weather minimums.")
                    .font(.caption2)
                    .foregroundStyle(WXTheme.dim)
            }
        }
        .padding(8)
        .background(Color(red: 11/255, green: 21/255, blue: 32/255))
        .clipShape(RoundedRectangle(cornerRadius: 14, style: .continuous))
    }

    private func takenSuffix(_ cam: Webcam) -> String {
        let t = WeatherFormat.timeLabel(cam.taken)
        return t.isEmpty ? "" : " · \(t) AKST"
    }
}

struct CachedCamImage: View {
    var url: URL
    var cacheKey: String
    @State private var image: UIImage?
    @State private var offline = false

    var body: some View {
        ZStack {
            Color(red: 11/255, green: 21/255, blue: 32/255)
            if let image {
                Image(uiImage: image).resizable().scaledToFill()
            } else {
                ProgressView().tint(WXTheme.accent)
            }
            if offline {
                Text("Showing last saved image (offline).")
                    .font(.caption)
                    .padding(6)
                    .background(.black.opacity(0.6))
                    .foregroundStyle(.white)
            }
        }
        .task { await load() }
    }

    private func load() async {
        let file = cacheFile()
        do {
            let (data, resp) = try await URLSession.shared.data(from: url)
            if (resp as? HTTPURLResponse)?.statusCode == 200, let img = UIImage(data: data) {
                try? data.write(to: file, options: .atomic)
                image = img
                offline = false
                return
            }
        } catch {}
        if let data = try? Data(contentsOf: file), let img = UIImage(data: data) {
            image = img
            offline = true
        }
    }

    private func cacheFile() -> URL {
        let dir = FileManager.default.urls(for: .cachesDirectory, in: .userDomainMask)[0].appendingPathComponent("cams", isDirectory: true)
        try? FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        let safe = cacheKey.replacingOccurrences(of: "[^A-Za-z0-9_-]", with: "_", options: .regularExpression)
        return dir.appendingPathComponent("\(safe).jpg")
    }
}

struct CamFullView: View {
    var cam: Webcam
    @Environment(\.dismiss) private var dismiss

    var body: some View {
        ZStack {
            Color.black.ignoresSafeArea()
            if let url = cam.stillURL {
                CachedCamImage(url: url, cacheKey: cam.id)
                    .scaledToFit()
            }
            VStack {
                Spacer()
                HStack {
                    Button("Close") { dismiss() }
                    Spacer()
                    if let page = cam.page, let url = URL(string: page) {
                        Link("Open live camera ↗", destination: url)
                    }
                }
                .padding()
                .background(.black.opacity(0.7))
                .foregroundStyle(WXTheme.pop)
            }
        }
        .onTapGesture { dismiss() }
    }
}
