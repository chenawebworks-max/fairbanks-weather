package net.akadventure.fairbanksweather;
import android.os.Bundle;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.Switch;
import android.widget.TextView;
import androidx.appcompat.app.AppCompatActivity;
import com.google.android.material.appbar.MaterialToolbar;
import com.google.android.material.card.MaterialCardView;
import org.json.JSONArray;
import org.json.JSONObject;

public class StationActivity extends AppCompatActivity {
    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(0xFF0A1016);
        MaterialToolbar bar = new MaterialToolbar(this);
        bar.setTitle("Stations and communities");
        bar.setNavigationIcon(android.R.drawable.ic_menu_revert);
        bar.setNavigationOnClickListener(v -> finish());
        bar.setTitleTextColor(0xFFF2F8FB);
        root.addView(bar, new LinearLayout.LayoutParams(-1, -2));
        ScrollView sc = new ScrollView(this);
        LinearLayout col = new LinearLayout(this);
        col.setOrientation(LinearLayout.VERTICAL);
        col.setPadding(dp(16), dp(8), dp(16), dp(24));
        sc.addView(col);
        root.addView(sc, new LinearLayout.LayoutParams(-1, -1));
        setContentView(root);
        SysBars.attach(this, root);
        String raw = getSharedPreferences(WeatherData.PREFS, MODE_PRIVATE).getString("json", null);
        if (raw == null) { hint(col, "Refresh the main screen first to load stations."); return; }
        try {
            JSONObject d = new JSONObject(raw);
            hint(col, "Fairbanks-area communities. If a place has no live station, the nearest reporting station is named — we do not silently substitute.");
            JSONArray comm = d.optJSONArray("communities");
            if (comm != null) {
                for (int i = 0; i < comm.length(); i++) {
                    JSONObject c = comm.getJSONObject(i);
                    JSONObject st = c.optJSONObject("station");
                    String title = c.optString("name");
                    String body;
                    JSONObject est = c.optJSONObject("estimate");
                    if (c.optBoolean("no_local_station", false) && est != null) {
                        body = estimateText(est, c, st);
                    } else if (c.optBoolean("no_local_station", false)) {
                        body = (c.optString("estimate_unavailable").isEmpty() ? "" : "No regional estimate: " + c.optString("estimate_unavailable") + ".\n")
                                + (st == null ? "No live observing station right now."
                                : ("No live station in " + title + ". Nearest reporting: " + st.optString("name")
                                + " (" + st.optString("id") + "), " + st.optDouble("distance_mi") + " mi, "
                                + (st.has("temp_f") ? st.getDouble("temp_f") + "°F" : "")));
                    } else if (st != null) {
                        body = st.optString("name") + " (" + st.optString("id") + ")  "
                                + (st.has("temp_f") ? st.getDouble("temp_f") + "°F" : "");
                    } else body = "No observation right now.";
                    addCard(col, title, body, st);
                }
            }
            final boolean[] homeOn = {Prefs.p(this).getBoolean("show_home", false)};
            final LinearLayout homeBox = new LinearLayout(this);
            homeBox.setOrientation(LinearLayout.VERTICAL);
            Switch sw = new Switch(this);
            sw.setText("Show home stations (unofficial)");
            sw.setTextColor(0xFFF2F8FB);
            sw.setTextSize(15);
            sw.setPadding(0, dp(12), 0, dp(4));
            sw.setChecked(homeOn[0]);
            col.addView(sw, new LinearLayout.LayoutParams(-1, -2));
            android.widget.Button mapBtn = new android.widget.Button(this);
            mapBtn.setText("🗺  Map of home and official stations");
            mapBtn.setAllCaps(false);
            mapBtn.setOnClickListener(v -> startActivity(new android.content.Intent(this, MapActivity.class)));
            LinearLayout.LayoutParams mlp = new LinearLayout.LayoutParams(-2, -2);
            mlp.topMargin = dp(4); mlp.bottomMargin = dp(4);
            col.addView(mapBtn, mlp);
            hint(col, "Personal weather stations around Fairbanks: citizen (CWOP) and amateur-radio APRS stations, plus public Ambient Weather Network stations (locations rounded to about 1 km). Readings older than 2 hours and obvious bad readings are left out. Not quality-controlled like official stations.");

            hint(col, "All live stations");
            JSONArray st = d.optJSONArray("stations");
            if (st != null) {
                JSONArray sorted = new JSONArray();
                java.util.List<JSONObject> list = new java.util.ArrayList<>();
                for (int i = 0; i < st.length(); i++) list.add(st.getJSONObject(i));
                list.sort((a, c) -> Double.compare(a.optDouble("temp_f", 99), c.optDouble("temp_f", 99)));
                for (JSONObject s : list) {
                    addCard(col, s.optString("name") + " (" + s.optString("id") + ")",
                            (s.has("temp_f") ? s.getDouble("temp_f") + "°F" : "—") + "  "
                                    + (s.optString("community").isEmpty() ? "" : s.optString("community") + "  "),
                            s);
                }
            }
            col.addView(homeBox, new LinearLayout.LayoutParams(-1, -2));
            final JSONObject dd = d;
            Runnable fill = () -> {
                homeBox.removeAllViews();
                if (!homeOn[0]) return;
                JSONObject h = dd.optJSONObject("home_stations");
                JSONArray hs = h == null ? null : h.optJSONArray("stations");
                hint(homeBox, "Home stations (unofficial) · " + (hs == null ? 0 : hs.length()) + " reporting");
                if (hs == null || hs.length() == 0) { hint(homeBox, "No home stations with a fresh reading right now."); return; }
                java.util.List<JSONObject> hl = new java.util.ArrayList<>();
                for (int i = 0; i < hs.length(); i++) hl.add(hs.optJSONObject(i));
                hl.sort((a, c) -> Double.compare(a.optDouble("distance_mi", 999), c.optDouble("distance_mi", 999)));
                for (JSONObject s2 : hl) {
                    if (s2 == null) continue;
                    String body = (s2.has("temp_f") ? s2.optDouble("temp_f") + "°F" : "—")
                            + "  " + s2.optDouble("distance_mi") + " mi " + s2.optString("direction")
                            + "  " + ageText(s2.optString("time"), s2.optInt("age_min", -1))
                            + "\n" + s2.optString("source", "CWOP (citizen)") + " · unofficial";
                    addCard(homeBox, s2.optString("name") + " (" + s2.optString("id") + ")", body, s2);
                }
                JSONArray ex = h.optJSONArray("excluded");
                if (ex != null && ex.length() > 0) {
                    StringBuilder sb = new StringBuilder("Left out as likely bad readings: ");
                    for (int i = 0; i < ex.length(); i++) {
                        JSONObject x = ex.optJSONObject(i);
                        if (i > 0) sb.append("; ");
                        sb.append(x.optString("name")).append(" (").append(x.optString("id")).append("), ").append(x.optString("reason"));
                    }
                    hint(homeBox, sb.toString());
                }
            };
            fill.run();
            sw.setOnCheckedChangeListener((b2, checked) -> {
                homeOn[0] = checked;
                Prefs.p(this).edit().putBoolean("show_home", checked).apply();
                fill.run();
            });
        } catch (Exception e) {
            hint(col, "Could not read stations.");
        }
    }
    private void addCard(LinearLayout col, String title, String body, JSONObject station) {
        MaterialCardView card = new MaterialCardView(this);
        card.setCardBackgroundColor(0xFF0F2A38);
        card.setRadius(dp(14));
        card.setCardElevation(0);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
        lp.bottomMargin = dp(8);
        LinearLayout inner = new LinearLayout(this);
        inner.setOrientation(LinearLayout.VERTICAL);
        inner.setPadding(dp(14), dp(12), dp(14), dp(12));
        TextView t = new TextView(this); t.setText(title); t.setTextColor(0xFFF2F8FB); t.setTextSize(16); t.setTypeface(t.getTypeface(), android.graphics.Typeface.BOLD);
        TextView b = new TextView(this); b.setText(body); b.setTextColor(0xFFB9D3DF); b.setTextSize(14);
        inner.addView(t); inner.addView(b);
        card.addView(inner);
        if (station != null) {
            card.setOnClickListener(v -> {
                Prefs.p(this).edit()
                        .putInt("loc_mode", 2)
                        .putString("station_id", station.optString("id"))
                        .putString("station_name", station.optString("name"))
                        .apply();
                finish();
            });
        }
        col.addView(card, lp);
    }
    private void hint(LinearLayout col, String s) {
        TextView t = new TextView(this); t.setText(s); t.setTextColor(0xFFB9D3DF); t.setPadding(0, dp(8), 0, dp(8)); col.addView(t);
    }
    private String ageText(String iso, int fallbackMin) {
        long m = fallbackMin;
        try {
            m = Math.max(0, (System.currentTimeMillis() - java.time.OffsetDateTime.parse(iso).toInstant().toEpochMilli()) / 60000);
        } catch (Exception e) { }
        if (m < 0) return "";
        if (m < 1) return "just now";
        if (m < 60) return m + " min ago";
        return (m / 60) + " h " + (m % 60) + " min ago";
    }
    private String akTime(String iso) {
        try {
            java.time.OffsetDateTime t = java.time.OffsetDateTime.parse(iso);
            return t.atZoneSameInstant(java.time.ZoneId.of("America/Anchorage"))
                    .format(java.time.format.DateTimeFormatter.ofPattern("h:mm a", java.util.Locale.US));
        } catch (Exception e) { return ""; }
    }
    private int dp(int d){ return Math.round(d * getResources().getDisplayMetrics().density); }

    /** Regional estimate for an area with no live station (v1.3.10): labeled as an estimate, with station counts and spread. */
    private String estimateText(JSONObject est, JSONObject c, JSONObject st) {
        boolean cel = Prefs.celsius(this);
        int n = est.optInt("n_used");
        StringBuilder sb = new StringBuilder();
        sb.append("ESTIMATE ~").append(fmtT(est.optDouble("temp_f"), cel)).append("  (est. from ").append(n)
          .append(" nearby station").append(n == 1 ? "" : "s").append(" within ").append(Math.round(est.optDouble("radius_mi"))).append(" mi)\n");
        sb.append("Range ").append(fmtT(est.optDouble("min_f"), cel)).append(" to ").append(fmtT(est.optDouble("max_f"), cel))
          .append(", spread ±").append(String.format(java.util.Locale.US, "%.1f", cel ? est.optDouble("sd_f") * 5 / 9 : est.optDouble("sd_f")))
          .append("°  ·  confidence ").append(est.optString("confidence")).append("\n");
        int dr = est.optInt("n_dropped");
        if (dr > 0) {
            sb.append(dr).append(" dropped (");
            boolean first = true;
            if (est.optInt("n_outliers") > 0) { sb.append(est.optInt("n_outliers")).append(" outlier"); first = false; }
            if (est.optInt("n_elevation") > 0) { if (!first) sb.append(", "); sb.append(est.optInt("n_elevation")).append(" at a different elevation"); first = false; }
            if (est.optInt("n_stale") > 0) { if (!first) sb.append(", "); sb.append(est.optInt("n_stale")).append(" stale"); }
            sb.append(")\n");
        }
        sb.append("No live station in ").append(c.optString("name")).append(". Not an official reading.");
        if (st != null && st.has("temp_f")) {
            sb.append("\nNearest reporting: ").append(st.optString("name")).append(" (").append(st.optString("id")).append("), ")
              .append(st.optDouble("distance_mi")).append(" mi, ").append(fmtT(st.optDouble("temp_f"), cel));
        }
        return sb.toString();
    }

    private static String fmtT(double f, boolean cel) {
        double v = cel ? (f - 32) * 5 / 9 : f;
        return String.format(java.util.Locale.US, "%.1f°%s", v, cel ? "C" : "F");
    }
}
