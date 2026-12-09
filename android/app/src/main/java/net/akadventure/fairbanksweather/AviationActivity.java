package net.akadventure.fairbanksweather;

import android.content.Intent;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Bundle;
import android.text.SpannableStringBuilder;
import android.text.Spanned;
import android.text.style.ForegroundColorSpan;
import android.text.style.StyleSpan;
import android.view.Gravity;
import android.view.View;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import androidx.appcompat.app.AppCompatActivity;
import com.google.android.material.appbar.MaterialToolbar;
import com.google.android.material.card.MaterialCardView;
import org.json.JSONArray;
import org.json.JSONObject;

/** PAFA aviation detail (v1.3.6): raw + decoded METAR, recent METARs, full TAF by period, and every active NOTAM. */
public class AviationActivity extends AppCompatActivity {
    static final int TEXT = 0xFFF2F8FB, MUTED = 0xFFB9D3DF, DIM = 0xFF8AA8B5, ACCENT = 0xFF5CCFE6;

    static int catColor(String cat) {
        if (cat == null) return 0xFF64748B;
        switch (cat) {
            case "VFR": return 0xFF16A34A;
            case "MVFR": return 0xFF2563EB;
            case "IFR": return 0xFFDC2626;
            case "LIFR": return 0xFFC026D3;
            default: return 0xFF64748B;
        }
    }

    static TextView pill(android.content.Context c, String cat, float density) {
        TextView p = new TextView(c);
        p.setText(cat == null || cat.isEmpty() ? "—" : cat);
        p.setTextColor(Color.WHITE);
        p.setTypeface(Typeface.DEFAULT_BOLD);
        p.setTextSize(14);
        p.setGravity(Gravity.CENTER);
        int h = Math.round(10 * density), v = Math.round(2 * density);
        p.setPadding(h, v, h, v);
        GradientDrawable g = new GradientDrawable();
        g.setColor(catColor(cat));
        g.setCornerRadius(100 * density);
        p.setBackground(g);
        return p;
    }

    private float density;
    private LinearLayout col;

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        density = getResources().getDisplayMetrics().density;
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(0xFF0A1016);
        MaterialToolbar bar = new MaterialToolbar(this);
        bar.setTitle("PAFA aviation");
        bar.setSubtitle("Fairbanks International · METAR, TAF, NOTAMs");
        bar.setSubtitleTextColor(DIM);
        bar.setNavigationIcon(android.R.drawable.ic_menu_revert);
        bar.setNavigationOnClickListener(v -> finish());
        bar.setTitleTextColor(TEXT);
        root.addView(bar, new LinearLayout.LayoutParams(-1, -2));
        ScrollView sc = new ScrollView(this);
        col = new LinearLayout(this);
        col.setOrientation(LinearLayout.VERTICAL);
        col.setPadding(dp(16), dp(8), dp(16), dp(32));
        sc.addView(col);
        root.addView(sc, new LinearLayout.LayoutParams(-1, -1));
        setContentView(root);
        SysBars.attach(this, root);
        String raw = getSharedPreferences(WeatherData.PREFS, MODE_PRIVATE).getString("json", null);
        if (raw == null) { col.addView(tv("Open the main screen first to load the weather.", 15, MUTED)); return; }
        try {
            JSONObject av = new JSONObject(raw).optJSONObject("aviation");
            if (av == null) { col.addView(tv("No aviation data yet. Pull down on the main screen to refresh.", 15, MUTED)); return; }
            build(av);
        } catch (Exception e) {
            col.addView(tv("Could not read aviation data.", 15, MUTED));
        }
    }

    private void build(JSONObject av) {
        JSONObject m = av.optJSONObject("metar");
        JSONObject taf = av.optJSONObject("taf");
        JSONObject n = av.optJSONObject("notams");

        // Notice first
        TextView note = tv("Not for flight planning; use official sources.", 14, 0xFFFFD166);
        note.setTypeface(Typeface.DEFAULT_BOLD);
        MaterialCardView nc = card();
        LinearLayout ni = inner(); ni.addView(note); nc.addView(ni);
        col.addView(nc);

        // Latest METAR
        if (m != null) {
            LinearLayout body = new LinearLayout(this);
            body.setOrientation(LinearLayout.VERTICAL);
            LinearLayout head = new LinearLayout(this);
            head.setGravity(Gravity.CENTER_VERTICAL);
            head.addView(tv(m.optString("time_ak_full", ""), 13, MUTED));
            LinearLayout.LayoutParams plp = new LinearLayout.LayoutParams(-2, -2);
            plp.leftMargin = dp(10);
            head.addView(pill(this, m.optString("category"), density), plp);
            body.addView(head);
            body.addView(mono(m.optString("raw", "")));
            body.addView(kv("Type", m.optString("type")));
            body.addView(kv("Flight category", m.optString("category") + " (" + av.optString("category_name") + ")"));
            body.addView(kv("Wind", m.optString("wind")));
            body.addView(kv("Visibility", m.optString("visibility")));
            body.addView(kv("Weather", m.optString("weather")));
            body.addView(kv("Sky", m.optString("sky")));
            body.addView(kv("Ceiling", m.optString("ceiling")));
            body.addView(kv("Temperature", m.optString("temperature")));
            body.addView(kv("Dew point", m.optString("dewpoint")));
            body.addView(kv("Altimeter", m.optString("altimeter")));
            col.addView(section("Latest METAR", body));
        }

        // Recent
        JSONArray rec = av.optJSONArray("recent");
        if (rec != null && rec.length() > 0) {
            LinearLayout body = new LinearLayout(this);
            body.setOrientation(LinearLayout.VERTICAL);
            for (int i = 0; i < rec.length(); i++) {
                JSONObject r = rec.optJSONObject(i);
                if (r == null) continue;
                LinearLayout row = new LinearLayout(this);
                row.setOrientation(LinearLayout.VERTICAL);
                row.setPadding(0, dp(6), 0, dp(6));
                LinearLayout h = new LinearLayout(this);
                h.setGravity(Gravity.CENTER_VERTICAL);
                TextView tm = tv(r.optString("time_ak"), 14, TEXT);
                tm.setTypeface(Typeface.DEFAULT_BOLD);
                h.addView(tm);
                LinearLayout.LayoutParams plp = new LinearLayout.LayoutParams(-2, -2);
                plp.leftMargin = dp(8);
                h.addView(pill(this, r.optString("category"), density), plp);
                row.addView(h);
                row.addView(tv(r.optString("summary").replaceFirst("^[A-Z]+ · ", ""), 13, MUTED));
                TextView raw = tv(r.optString("raw"), 11, DIM);
                raw.setTypeface(Typeface.MONOSPACE);
                row.addView(raw);
                body.addView(row);
            }
            col.addView(section("Recent observations", body));
        }

        // TAF
        if (taf != null) {
            LinearLayout body = new LinearLayout(this);
            body.setOrientation(LinearLayout.VERTICAL);
            body.addView(tv("Issued " + taf.optString("issued_ak") + "\nValid " + taf.optString("valid_ak"), 13, MUTED));
            body.addView(mono(taf.optString("raw", "")));
            JSONArray ps = taf.optJSONArray("periods");
            if (ps != null) for (int i = 0; i < ps.length(); i++) {
                JSONObject p = ps.optJSONObject(i);
                if (p == null) continue;
                LinearLayout box = new LinearLayout(this);
                box.setOrientation(LinearLayout.VERTICAL);
                box.setPadding(dp(10), dp(8), dp(10), dp(8));
                box.setBackground(round(0xFF0B1520, 10));
                LinearLayout h = new LinearLayout(this);
                h.setGravity(Gravity.CENTER_VERTICAL);
                TextView lab = tv(p.optString("label") + " · " + p.optString("change"), 14, TEXT);
                lab.setTypeface(Typeface.DEFAULT_BOLD);
                h.addView(lab, new LinearLayout.LayoutParams(0, -2, 1));
                h.addView(pill(this, p.optString("category"), density));
                box.addView(h);
                box.addView(tv("Wind " + p.optString("wind") + " · Visibility " + p.optString("visibility"), 13, MUTED));
                box.addView(tv(p.optString("weather") + " · " + p.optString("sky"), 13, MUTED));
                LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
                lp.topMargin = dp(8);
                body.addView(box, lp);
            }
            col.addView(section("TAF", body));
        }

        // NOTAMs
        LinearLayout nb = new LinearLayout(this);
        nb.setOrientation(LinearLayout.VERTICAL);
        String title = "NOTAMs";
        if (n == null || !n.optBoolean("ok", true) || n.isNull("count")) {
            nb.addView(tv("The NOTAM source did not answer. Check the FAA NOTAM Search for official NOTAMs.", 14, MUTED));
        } else {
            title = "NOTAMs (" + n.optInt("count") + " active)";
            String sub = "Closures, navaid outages and runway items first, then the rest. Times are Alaska time."
                    + (n.optString("fetched_ak").isEmpty() ? "" : " Fetched " + n.optString("fetched_ak") + ".")
                    + (n.optBoolean("stale") ? " (Last good copy; the source did not answer.)" : "");
            nb.addView(tv(sub, 12, DIM));
            JSONArray items = n.optJSONArray("items");
            if (items == null || items.length() == 0) nb.addView(tv("No active NOTAMs listed for PAFA.", 14, MUTED));
            else for (int i = 0; i < items.length(); i++) {
                JSONObject it = items.optJSONObject(i);
                if (it != null) nb.addView(notamItem(it));
            }
        }
        col.addView(section(title, nb));

        // Sources and links
        LinearLayout sb = new LinearLayout(this);
        sb.setOrientation(LinearLayout.VERTICAL);
        sb.addView(tv("METAR and TAF: NOAA Aviation Weather Center. NOTAMs: FreeFlightMap, from FAA NOTAM data. Updated " + av.optString("updated_ak") + ".", 12, DIM));
        sb.addView(link("Aviation Weather Center ↗", "https://aviationweather.gov/"));
        sb.addView(link("FAA NOTAM Search (official) ↗", "https://notams.aim.faa.gov/notamSearch/"));
        sb.addView(link("FreeFlightMap ↗", "https://freeflightmap.com/"));
        col.addView(section("Sources", sb));
    }

    private View notamItem(JSONObject it) {
        String flag = it.optString("flag", "");
        int rank = it.optInt("rank", 4);
        int bar = "closure".equals(flag) ? 0xFFDC2626 : "navaid".equals(flag) ? 0xFFF59E0B : rank == 2 ? 0xFF2563EB : 0xFF64748B;
        LinearLayout row = new LinearLayout(this);
        row.setOrientation(LinearLayout.HORIZONTAL);
        row.setBackground(round(0xFF0B1520, 10));
        View strip = new View(this);
        strip.setBackgroundColor(bar);
        row.addView(strip, new LinearLayout.LayoutParams(dp(5), -1));
        LinearLayout in = new LinearLayout(this);
        in.setOrientation(LinearLayout.VERTICAL);
        in.setPadding(dp(10), dp(8), dp(10), dp(8));
        SpannableStringBuilder head = new SpannableStringBuilder();
        if ("closure".equals(flag)) append(head, "CLOSURE  ", 0xFFFF8A80, true);
        else if ("navaid".equals(flag)) append(head, "OUTAGE  ", 0xFFFFC857, true);
        if (it.optBoolean("upcoming")) append(head, "UPCOMING  ", 0xFFB9D3DF, true);
        JSONArray nums = it.optJSONArray("numbers");
        StringBuilder ns = new StringBuilder();
        if (nums != null) for (int i = 0; i < nums.length(); i++) { if (i > 0) ns.append(" / "); ns.append(nums.optString(i)); }
        append(head, it.optString("category").toUpperCase() + " · " + (ns.length() > 0 ? ns : it.optString("number")), 0xFF8AA8B5, false);
        TextView h = new TextView(this);
        h.setText(head);
        h.setTextSize(12);
        in.addView(h);
        TextView body = tv(it.optString("text"), 14, TEXT);
        body.setTextIsSelectable(true);
        body.setPadding(0, dp(3), 0, dp(4));
        in.addView(body);
        String end = it.optString("end_ak", "—") + (it.optBoolean("end_estimated") ? " (estimated)" : "");
        in.addView(tv("Effective " + it.optString("start_ak", "—") + " · Expires " + end, 12, DIM));
        row.addView(in, new LinearLayout.LayoutParams(0, -2, 1));
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
        lp.topMargin = dp(8);
        row.setLayoutParams(lp);
        return row;
    }

    private static void append(SpannableStringBuilder sb, String s, int color, boolean bold) {
        int st = sb.length();
        sb.append(s);
        sb.setSpan(new ForegroundColorSpan(color), st, sb.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
        if (bold) sb.setSpan(new StyleSpan(Typeface.BOLD), st, sb.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
    }

    private View kv(String k, String v) {
        LinearLayout r = new LinearLayout(this);
        r.setPadding(0, dp(3), 0, dp(3));
        TextView a = tv(k, 13, DIM);
        r.addView(a, new LinearLayout.LayoutParams(dp(112), -2));
        r.addView(tv(v, 14, TEXT), new LinearLayout.LayoutParams(0, -2, 1));
        return r;
    }

    private TextView link(String text, String url) {
        TextView t = tv(text, 14, 0xFF8FDCF2);
        t.setPadding(0, dp(8), 0, dp(2));
        t.setOnClickListener(v -> {
            try { startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url))); } catch (Exception ignored) {}
        });
        return t;
    }

    private TextView mono(String s) {
        TextView t = tv(s, 12, TEXT);
        t.setTypeface(Typeface.MONOSPACE);
        t.setTextIsSelectable(true);
        t.setPadding(dp(10), dp(8), dp(10), dp(8));
        t.setBackground(round(0xFF08121A, 8));
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
        lp.topMargin = dp(6); lp.bottomMargin = dp(6);
        t.setLayoutParams(lp);
        return t;
    }

    private GradientDrawable round(int color, int r) {
        GradientDrawable g = new GradientDrawable();
        g.setColor(color);
        g.setCornerRadius(dp(r));
        return g;
    }

    private MaterialCardView section(String title, View body) {
        MaterialCardView c = card();
        LinearLayout n = inner();
        n.addView(tv(title, 18, ACCENT));
        n.addView(body);
        c.addView(n);
        return c;
    }

    private MaterialCardView card() {
        MaterialCardView c = new MaterialCardView(this);
        c.setCardBackgroundColor(0xFF0F2A38);
        c.setRadius(dp(18));
        c.setCardElevation(0);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
        lp.bottomMargin = dp(12);
        c.setLayoutParams(lp);
        return c;
    }

    private LinearLayout inner() {
        LinearLayout n = new LinearLayout(this);
        n.setOrientation(LinearLayout.VERTICAL);
        n.setPadding(dp(14), dp(12), dp(14), dp(12));
        return n;
    }

    private TextView tv(String s, int sp, int color) {
        TextView t = new TextView(this);
        t.setText(s);
        t.setTextSize(sp);
        t.setTextColor(color);
        return t;
    }

    private int dp(int d) { return Math.round(d * density); }
}
