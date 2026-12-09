package net.akadventure.fairbanksweather;

import android.app.AlertDialog;
import android.Manifest;
import android.content.Intent;
import android.net.Uri;
import android.content.pm.PackageManager;
import android.graphics.Typeface;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Outline;
import android.view.ViewOutlineProvider;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import android.graphics.drawable.GradientDrawable;
import android.os.Build;
import android.os.Bundle;
import android.text.SpannableStringBuilder;
import android.text.TextUtils;
import android.view.Gravity;
import android.view.View;
import android.view.ViewParent;
import android.widget.FrameLayout;
import android.widget.HorizontalScrollView;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;
import androidx.appcompat.app.AppCompatActivity;
import androidx.core.app.ActivityCompat;
import androidx.core.content.ContextCompat;
import androidx.swiperefreshlayout.widget.SwipeRefreshLayout;
import com.google.android.material.appbar.MaterialToolbar;
import com.google.android.material.card.MaterialCardView;
import org.json.JSONArray;
import org.json.JSONObject;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;
import java.util.TimeZone;

public class MainActivity extends AppCompatActivity {
    private LinearLayout col;
    private SwipeRefreshLayout swipe;
    private JSONObject data;
    public static final String EXTRA_ALERT_INDEX = "alert_index";
    public static final String EXTRA_ALERT_ID = "alert_id";
    private final java.util.Map<Integer, View> alertCards = new java.util.HashMap<>();
    private final java.util.Set<Integer> expandedAlerts = new java.util.HashSet<>();
    private int pendingAlertIndex = -1;
    private String pendingAlertId = null;

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(0xFF0A1016);
        MaterialToolbar bar = new MaterialToolbar(this);
        bar.setTitle("Fairbanks Weather");
        bar.setTitleTextColor(0xFFF2F8FB);
        bar.setSubtitle("by Chena Web Works");
        bar.setSubtitleTextColor(0xFF8AA8B5);
        bar.inflateMenu(R.menu.main);
        bar.setOnMenuItemClickListener(item -> {
            if (item.getItemId() == R.id.action_settings) { startActivity(new Intent(this, SettingsActivity.class)); return true; }
            if (item.getItemId() == R.id.action_stations) { startActivity(new Intent(this, StationActivity.class)); return true; }
            if (item.getItemId() == R.id.action_refresh) { refresh(true); return true; }
            if (item.getItemId() == R.id.action_about) { showAbout(); return true; }
            return false;
        });
        root.addView(bar, new LinearLayout.LayoutParams(-1, -2));
        swipe = new SwipeRefreshLayout(this);
        android.widget.ScrollView sc = new android.widget.ScrollView(this);
        col = new LinearLayout(this);
        col.setOrientation(LinearLayout.VERTICAL);
        col.setPadding(dp(16), dp(8), dp(16), dp(32));
        sc.addView(col);
        swipe.addView(sc);
        swipe.setOnRefreshListener(() -> refresh(true));
        root.addView(swipe, new LinearLayout.LayoutParams(-1, 0, 1));
        setContentView(root);
        SysBars.attach(this, root);
        maybePerms();
        AlertReceiver.schedule(this);
        renderFromCache();
        refresh(false);
        readAlertIntent(getIntent());
        openPendingAlert();
    }

    @Override protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        readAlertIntent(intent);
        renderFromCache();
        openPendingAlert();
    }

    private void readAlertIntent(Intent in) {
        if (in == null) return;
        if (in.hasExtra(EXTRA_ALERT_INDEX) || in.hasExtra(EXTRA_ALERT_ID)) {
            pendingAlertIndex = in.getIntExtra(EXTRA_ALERT_INDEX, -1);
            pendingAlertId = in.getStringExtra(EXTRA_ALERT_ID);
            in.removeExtra(EXTRA_ALERT_INDEX);
            in.removeExtra(EXTRA_ALERT_ID);
        }
    }

    /** Scroll to and expand the alert the widget banner was tapped for (falls back to the first alert). */
    private void openPendingAlert() {
        if (pendingAlertIndex < 0 && pendingAlertId == null) return;
        if (alertCards.isEmpty()) return; // keep pending: alerts may arrive with the next render
        int idx = -1;
        if (pendingAlertId != null) {
            for (java.util.Map.Entry<Integer, View> en : alertCards.entrySet()) {
                if (pendingAlertId.equals(en.getValue().getTag(R.id.alert_banner))) { idx = en.getKey(); break; }
            }
        }
        if (idx < 0 && pendingAlertIndex >= 0 && alertCards.containsKey(pendingAlertIndex)) idx = pendingAlertIndex;
        if (idx < 0) idx = 0;
        pendingAlertIndex = -1; pendingAlertId = null;
        expandedAlerts.add(idx);
        final View card = alertCards.get(idx);
        final View details = card == null ? null : card.findViewById(R.id.alert_details);
        if (details != null) details.setVisibility(View.VISIBLE);
        if (card != null) card.post(() -> {
            ViewParent vp = card.getParent();
            while (vp != null && !(vp instanceof android.widget.ScrollView)) vp = vp.getParent();
            if (vp instanceof android.widget.ScrollView) ((android.widget.ScrollView) vp).smoothScrollTo(0, Math.max(0, card.getTop() - dp(8)));
        });
    }

    private static String s(JSONObject o, String k) {
        if (o == null || !o.has(k) || o.isNull(k)) return "";
        String v = o.optString(k, "");
        return "null".equals(v) ? "" : v.trim();
    }

    private static String reflow(String t) {
        // Rejoin NWS hard-wrapped lines into paragraphs (server also sends *_text; this is a fallback).
        if (t == null) return "";
        StringBuilder out = new StringBuilder();
        for (String block : t.replace("\r", "").trim().split("\\n\\s*\\n")) {
            StringBuilder buf = new StringBuilder();
            for (String raw : block.split("\\n")) {
                String l = raw.trim();
                if (l.isEmpty()) continue;
                if (buf.length() > 0 && (l.startsWith("*") || l.startsWith("-"))) { out.append(buf).append("\n\n"); buf.setLength(0); }
                if (buf.length() > 0) buf.append(' ');
                buf.append(l);
            }
            if (buf.length() > 0) { if (out.length() > 0) out.append("\n\n"); out.append(buf); }
        }
        return out.toString();
    }

    private View alertCard(JSONObject a, int i) {
        MaterialCardView c = card();
        c.setCardBackgroundColor(0xFF3A1C1C);
        LinearLayout in = inner();
        in.addView(oneLine(tv(a.optString("event", "Alert"), 16, 0xFFFFD166)));
        String hd = s(a, "headline");
        if (hd.isEmpty()) hd = s(a, "description");
        TextView body = tv(hd, 14, 0xFFF2F8FB);
        body.setMaxLines(4);
        body.setEllipsize(android.text.TextUtils.TruncateAt.END);
        in.addView(body);
        String ends = s(a, "ends_ak");
        if (ends.isEmpty()) ends = akDay(s(a, "ends").isEmpty() ? s(a, "expires") : s(a, "ends"));
        if (!ends.isEmpty()) in.addView(tv("Until " + ends, 13, 0xFFF2C9A0));

        LinearLayout det = new LinearLayout(this);
        det.setOrientation(LinearLayout.VERTICAL);
        det.setId(R.id.alert_details);
        String desc = s(a, "description_text");
        if (desc.isEmpty()) desc = reflow(s(a, "description"));
        if (!desc.isEmpty()) { TextView dt = tv(desc, 14, 0xFFF2F8FB); dt.setLineSpacing(0, 1.15f); det.addView(dt); }
        String instr = s(a, "instruction_text");
        if (instr.isEmpty()) instr = reflow(s(a, "instruction"));
        if (!instr.isEmpty()) {
            TextView h = tv("What to do", 14, 0xFFFFD166); h.setTypeface(Typeface.SANS_SERIF, Typeface.BOLD);
            h.setPadding(0, dp(8), 0, 0); det.addView(h);
            det.addView(tv(instr, 14, 0xFFF2F8FB));
        }
        StringBuilder meta = new StringBuilder();
        String onset = s(a, "onset_ak"); if (onset.isEmpty()) onset = akDay(s(a, "onset"));
        if (!onset.isEmpty()) meta.append("Starts: ").append(onset);
        String exp = s(a, "expires_ak");
        if (!ends.isEmpty()) meta.append(meta.length() > 0 ? "\n" : "").append("Until: ").append(ends);
        if (!exp.isEmpty() && !exp.equals(ends)) meta.append("\nStatement expires: ").append(exp);
        if (!s(a, "severity").isEmpty()) meta.append(meta.length() > 0 ? "\n" : "").append("Severity: ").append(s(a, "severity"));
        if (!s(a, "sender").isEmpty()) meta.append(meta.length() > 0 ? "\n" : "").append("Issued by: ").append(s(a, "sender"));
        if (meta.length() > 0) { TextView m = tv(meta.toString(), 13, 0xFFE6C9C0); m.setPadding(0, dp(8), 0, 0); det.addView(m); }
        String areas = s(a, "areas").isEmpty() ? s(a, "areaDesc") : s(a, "areas");
        if (!areas.isEmpty()) { TextView ar = tv("Areas: " + areas, 13, 0xFFE6C9C0); ar.setPadding(0, dp(6), 0, 0); det.addView(ar); }
        final String url = s(a, "url");
        if (!url.isEmpty()) {
            TextView link = tv("Full alert on weather.gov", 14, 0xFF9FE3F5);
            link.setPaintFlags(link.getPaintFlags() | android.graphics.Paint.UNDERLINE_TEXT_FLAG);
            link.setPadding(0, dp(10), 0, dp(2));
            link.setOnClickListener(v -> { try { startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url))); } catch (Exception ignored) {} });
            det.addView(link);
        }
        boolean open = expandedAlerts.contains(i);
        det.setVisibility(open ? View.VISIBLE : View.GONE);
        final TextView hint = tv(open ? "Hide details ▴" : "Tap for details ▾", 12, 0xFFFFD166);
        hint.setPadding(0, dp(6), 0, 0);
        in.addView(hint);
        in.addView(det);
        c.addView(in);
        c.setTag(R.id.alert_banner, s(a, "id"));
        alertCards.put(i, c);
        c.setOnClickListener(v -> {
            boolean nowOpen = det.getVisibility() != View.VISIBLE;
            det.setVisibility(nowOpen ? View.VISIBLE : View.GONE);
            if (nowOpen) expandedAlerts.add(i); else expandedAlerts.remove(i);
            hint.setText(nowOpen ? "Hide details ▴" : "Tap for details ▾");
        });
        return c;
    }

    private String akDay(String iso) {
        if (iso == null || iso.isEmpty()) return "";
        try {
            Date t = new SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ssXXX", Locale.US).parse(iso);
            SimpleDateFormat out = new SimpleDateFormat("EEE MMM d, h:mm a z", Locale.US);
            out.setTimeZone(TimeZone.getTimeZone("America/Anchorage"));
            return out.format(t);
        } catch (Exception e) { return ""; }
    }

    @Override protected void onResume() {
        super.onResume();
        renderFromCache();
        UpdateChecker.maybeCheckDaily(this);   // v1.3.11: look for a newer app version at most once a day
        RefreshWorker.ensureScheduled(this);
        if (WeatherData.isStale(this)) refresh(false);
    }

    private void maybePerms() {
        if (Prefs.locationMode(this) == 1) {
            if (ContextCompat.checkSelfPermission(this, Manifest.permission.ACCESS_COARSE_LOCATION) != PackageManager.PERMISSION_GRANTED) {
                ActivityCompat.requestPermissions(this, new String[]{Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION}, 1);
            }
        }
        if (Build.VERSION.SDK_INT >= 33) {
            if (ContextCompat.checkSelfPermission(this, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
                ActivityCompat.requestPermissions(this, new String[]{Manifest.permission.POST_NOTIFICATIONS}, 2);
            }
        }
    }

    private void refresh(boolean manual) {
        swipe.setRefreshing(true);
        final android.content.Context app = getApplicationContext();
        new Thread(() -> {
            try { WeatherData.fetch(app, manual); } catch (Exception ignored) {}
            try { WeatherWidgetProvider.redrawAll(app); } catch (Throwable ignored) {}
            runOnUiThread(() -> { swipe.setRefreshing(false); renderFromCache(); openPendingAlert(); });
        }).start();
    }

    private void renderFromCache() {
        String raw = getSharedPreferences(WeatherData.PREFS, MODE_PRIVATE).getString("json", null);
        col.removeAllViews();
        alertCards.clear();
        if (raw == null) {
            TextView t = tv("Loading Fairbanks weather…", 16, 0xFFB9D3DF);
            col.addView(t);
            return;
        }
        try {
            data = new JSONObject(raw);
            render(data);
        } catch (Exception e) {
            col.addView(tv("Could not read weather data.", 16, 0xFFB9D3DF));
        }
    }

    private void render(JSONObject d) throws Exception {
        boolean celsius = Prefs.celsius(this);
        JSONObject cur = d.optJSONObject("current");
        if (cur == null) cur = new JSONObject();
        String place = cur.optString("station", "Fairbanks, Alaska");
        if (Prefs.locationMode(this) == 2) place = Prefs.stationName(this) + " (" + Prefs.stationId(this) + ")";
        View upd = updateBanner();
        if (upd != null) col.addView(upd);
        col.addView(tv(place, 14, 0xFFB9D3DF));

        // Current card: sky is an ImageView behind wrap-content text (a PNG background
        // would use its intrinsic size and leave a huge empty gap on dense screens).
        MaterialCardView now = card();
        now.setCardBackgroundColor(0xFF0F2A38);
        now.setStrokeWidth(0);
        FrameLayout skyFrame = new FrameLayout(this);
        ImageView sky = new ImageView(this);
        Double kpNow = null;
        JSONObject au0 = d.optJSONObject("aurora");
        if (au0 != null && au0.has("kp_now") && !au0.isNull("kp_now")) kpNow = au0.optDouble("kp_now");
        String chanceNow = au0 != null ? au0.optString("chance_now", null) : null;
        int skyRes = WeatherData.backgroundRes(cur.optString("icon"), kpNow, chanceNow);
        if (skyRes != 0) sky.setImageResource(skyRes);
        sky.setScaleType(ImageView.ScaleType.CENTER_CROP);
        sky.setLayoutParams(new FrameLayout.LayoutParams(-1, -1));
        skyFrame.addView(sky);
        LinearLayout n = inner();
        LinearLayout row = h();
        ImageView icon = new ImageView(this);
        int ic = WeatherData.iconRes(this, cur.optString("icon"));
        if (ic != 0) icon.setImageResource(ic);
        LinearLayout.LayoutParams ip = new LinearLayout.LayoutParams(dp(72), dp(72));
        row.addView(icon, ip);
        Double nowF = cur.has("temp_f") && !cur.isNull("temp_f") ? cur.optDouble("temp_f") : null;
        TextView big = tv(temp(cur.opt("temp_f"), celsius), 58, WeatherData.isVeryCold(nowF) ? 0xFF7EC8FF : 0xFFFFFFFF);
        big.setTypeface(Typeface.SANS_SERIF, Typeface.BOLD);
        row.addView(big);
        n.addView(row);
        n.addView(tv(cur.optString("conditions", ""), 20, 0xFFFFFFFF));
        JSONObject wdg = d.optJSONObject("widget");
        if (wdg != null && (wdg.has("today_high_f") || wdg.has("today_low_f")))
            n.addView(tv("H:" + temp(wdg.opt("today_high_f"), celsius) + "   L:" + temp(wdg.opt("today_low_f"), celsius), 16, 0xFFF2F8FB));
        String meta = "";
        if (cur.has("wind_chill_f") && cur.optDouble("wind_chill_f") != cur.optDouble("temp_f", 999))
            meta += "Feels " + temp(cur.opt("wind_chill_f"), celsius) + "   ";
        if (cur.optInt("wind_mph", 0) == 0) meta += "Calm   ";
        else meta += "Wind " + cur.optString("wind_dir") + " " + cur.optInt("wind_mph") + " mph   ";
        if (cur.has("humidity")) meta += "Humidity " + cur.optInt("humidity") + "%   ";
        if (cur.has("pressure_inhg")) meta += cur.optDouble("pressure_inhg") + " inHg";
        n.addView(oneLine(tv(meta.trim(), 14, 0xFFB9D3DF)));
        n.addView(tv("Updated " + d.optString("generated_ak", ak(cur.optString("time"))), 12, 0xFF8AA8B5));
        skyFrame.addView(n, new FrameLayout.LayoutParams(-1, -2));
        now.addView(skyFrame);
        col.addView(now);


        // Aurora directly under current conditions, before Next hours
        View aurora = auroraCard(d);
        if (aurora != null) col.addView(aurora);

        // Hourly
        JSONArray hourly = d.optJSONArray("hourly");
        if (hourly != null && hourly.length() > 0) {
            HorizontalScrollView hsv = new HorizontalScrollView(this);
            hsv.setHorizontalScrollBarEnabled(false);
            LinearLayout hours = h();
            hours.setPadding(0, dp(8), 0, dp(8));
            int nH = Math.min(48, hourly.length());
            for (int i = 0; i < nH; i++) {
                JSONObject h = hourly.getJSONObject(i);
                LinearLayout box = new LinearLayout(this);
                box.setOrientation(LinearLayout.VERTICAL);
                box.setGravity(Gravity.CENTER_HORIZONTAL);
                box.setPadding(dp(8), dp(8), dp(8), dp(8));
                GradientDrawable tile = new GradientDrawable();
                tile.setColor(0x59081018);
                tile.setCornerRadius(dp(14));
                tile.setStroke(Math.max(1, (int)(getResources().getDisplayMetrics().density)), 0x33FFFFFF);
                box.setBackground(tile);
                LinearLayout.LayoutParams bp = new LinearLayout.LayoutParams(-2, -2);
                bp.setMargins(dp(4), 0, dp(4), 0);
                box.setLayoutParams(bp);
                box.addView(tv(hour(h.optString("t")), 12, 0xFFB9D3DF));
                ImageView hi = new ImageView(this);
                int ir = WeatherData.iconRes(this, h.optString("icon"));
                if (ir != 0) hi.setImageResource(ir);
                box.addView(hi, new LinearLayout.LayoutParams(dp(36), dp(36)));
                box.addView(tv(temp(h.opt("temp_f"), celsius), 16, 0xFFFFFFFF));
                if (h.optInt("pop") >= 10) box.addView(tv(h.optInt("pop") + "%", 11, 0xFF9FE3F5));
                if (WeatherData.isSnowy(h.optString("icon"), h.optString("short"))) {
                    TextView chip = tv("Snow", 11, 0xFF0A3250);
                    chip.setPadding(dp(8), dp(2), dp(8), dp(2));
                    GradientDrawable chipBg = new GradientDrawable();
                    chipBg.setColor(0xE6DCF3FF);
                    chipBg.setCornerRadius(dp(10));
                    chip.setBackground(chipBg);
                    box.addView(chip);
                }
                hours.addView(box);
            }
            hsv.addView(hours);
            col.addView(section("Next hours", hsv));
        }

        // Alerts (v1.3.4): each card expands to the full NWS text
        alertCards.clear();
        JSONArray alerts = d.optJSONArray("alerts");
        if (alerts != null && alerts.length() > 0) {
            for (int i = 0; i < alerts.length(); i++) {
                col.addView(alertCard(alerts.getJSONObject(i), i));
            }
        }

        // Coldest
        JSONArray st = d.optJSONArray("stations");
        if (st != null && st.length() > 0) {
            java.util.List<JSONObject> list = new java.util.ArrayList<>();
            for (int i = 0; i < st.length(); i++) {
                JSONObject s = st.getJSONObject(i);
                if (s.has("temp_f") && !s.isNull("temp_f")) list.add(s);
            }
            java.util.Set<String> homeIds = new java.util.HashSet<>();
            // v1.3.10: regional estimates for outlying areas without a live station (always shown, labeled as estimates)
            JSONArray comms = d.optJSONArray("communities");
            if (comms != null) for (int i = 0; i < comms.length(); i++) {
                JSONObject c = comms.optJSONObject(i);
                JSONObject es = c == null ? null : c.optJSONObject("estimate");
                if (es == null || es.isNull("temp_f")) continue;
                JSONObject estRow = new JSONObject();
                estRow.put("id", "est-" + c.optString("id"));
                estRow.put("name", c.optString("name"));
                estRow.put("temp_f", es.getDouble("temp_f"));
                estRow.put("_est", es.optInt("n_used"));
                list.add(estRow);
            }
            if (Prefs.p(this).getBoolean("show_home", false)) {
                JSONObject hs = d.optJSONObject("home_stations");
                JSONArray ha = hs == null ? null : hs.optJSONArray("stations");
                java.util.Set<String> have = new java.util.HashSet<>();
                for (JSONObject s : list) have.add(s.optString("id"));
                if (ha != null) for (int i = 0; i < ha.length(); i++) {
                    JSONObject s = ha.optJSONObject(i);
                    if (s == null || !s.has("temp_f") || s.isNull("temp_f") || have.contains(s.optString("id"))) continue;
                    list.add(s); homeIds.add(s.optString("id"));
                }
            }
            list.sort((a, b) -> Double.compare(a.optDouble("temp_f"), b.optDouble("temp_f")));
            LinearLayout listCol = new LinearLayout(this);
            listCol.setOrientation(LinearLayout.VERTICAL);
            int shownRows = 0;
            final int capRows = 15;
            for (JSONObject s : list) {
                if (!homeIds.isEmpty() && shownRows >= capRows) break;
                shownRows++;
                LinearLayout r = h();
                r.setPadding(0, dp(4), 0, dp(4));
                String net = s.optString("network", "CWOP");
                String netLabel = net.equals("Ambient") ? "Ambient" : net.equals("APRS") ? "Amateur APRS" : "CWOP";
                boolean isEst = s.has("_est");
                TextView nm = tv(s.optString("name") + (s.optString("community").isEmpty() ? "" : "  · " + s.optString("community"))
                        + (isEst ? "  · Estimate · " + s.optInt("_est") + " stations" : "")
                        + (homeIds.contains(s.optString("id")) ? "  · Unofficial · " + netLabel : ""), 14, isEst ? 0xFF9ED8F5 : (homeIds.contains(s.optString("id")) ? 0xFFFFD48A : 0xFFF2F8FB));
                nm.setLayoutParams(new LinearLayout.LayoutParams(0, -2, 1));
                oneLine(nm);
                r.addView(nm);
                TextView tf = tv((isEst ? "~" : "") + String.format(Locale.US, "%.1f°%s", celsius ? (s.getDouble("temp_f")-32)*5/9 : s.getDouble("temp_f"), celsius?"C":"F"), 15, 0xFF5CCFE6);
                if (isEst) tf.setTypeface(tf.getTypeface(), android.graphics.Typeface.ITALIC);
                tf.setMinWidth(dp(64));
                tf.setGravity(Gravity.END);
                tf.setMaxLines(1);
                r.addView(tf);
                listCol.addView(r);
            }
            if (!homeIds.isEmpty() && list.size() > capRows) {
                TextView more = tv("+" + (list.size() - capRows) + " more stations · tap for all", 13, 0xFF5CCFE6);
                more.setPadding(0, dp(8), 0, dp(2));
                listCol.addView(more);
            }
            MaterialCardView cold = section("Coldest right now", listCol);
            cold.setOnClickListener(v -> startActivity(new Intent(this, StationActivity.class)));
            col.addView(cold);
        }

        // 7-day: one row per calendar day (day + night paired), aligned High / Low
        JSONArray daily = d.optJSONArray("daily");
        if (daily != null && daily.length() > 0) {
            col.addView(section("7-day forecast", sevenDay(daily, celsius)));
        }

        // Daylight
        JSONObject dl = d.optJSONObject("daylight");
        if (dl != null) {
            col.addView(section("Daylight", tv("Sunrise " + dl.optString("sunrise") + "  ·  Sunset " + dl.optString("sunset")
                    + "\nDaylight " + mins(dl.optInt("min", dl.optInt("calc_min")))
                    + (dl.has("change_min") ? ("  ·  " + Math.abs(dl.optInt("change_min")) + " min " + (dl.optInt("change_min") < 0 ? "less" : "more") + " than yesterday") : ""), 14, 0xFFF2F8FB)));
        }

        // HDD
        JSONObject clim = d.optJSONObject("climate");
        JSONObject today = clim != null ? clim.optJSONObject("today") : null;
        JSONObject hdd = today != null ? today.optJSONObject("hdd") : null;
        if (hdd != null) {
            StringBuilder sb = new StringBuilder("Base 65°F at Fairbanks Intl.\n");
            JSONObject day = hdd.optJSONObject("day");
            JSONObject mtd = hdd.optJSONObject("mtd");
            JSONObject season = hdd.optJSONObject("season");
            if (day != null) sb.append("Today ").append(num(day)).append("\n");
            if (mtd != null) sb.append("Month to date ").append(num(mtd)).append("\n");
            if (season != null) sb.append("Since July 1 ").append(num(season));
            col.addView(section("Heating degree days", tv(sb.toString(), 14, 0xFFF2F8FB)));
        }

        // AQ + inversion
        JSONObject aq = d.optJSONObject("air_quality");
        if (aq != null) {
            StringBuilder sb = new StringBuilder();
            JSONArray sites = aq.optJSONArray("sites");
            if (sites != null) {
                for (int i = 0; i < sites.length(); i++) {
                    JSONObject s = sites.getJSONObject(i);
                    sb.append(s.optString("name")).append("  AQI ").append(s.opt("aqi")).append(" ").append(s.optString("category")).append("\n");
                }
            }
            JSONObject inv = aq.optJSONObject("inversion");
            if (inv != null) {
                sb.append(inv.optString("strength")).append("  ").append(inv.opt("diff_f")).append("°F (3 m ")
                        .append(inv.opt("t3m_f")).append("° / 23 m ").append(inv.opt("t23m_f")).append("°)");
            }
            col.addView(section("Air quality and inversion", tv(sb.toString(), 14, 0xFFF2F8FB)));
        }

        // Live webcams (v1.3.5): stills copied by the server into /fairbanks-weather/cams/
        View cams = camsCard(d);
        if (cams != null) col.addView(cams);

        // Aviation (v1.3.11: moved down here, after the webcams; can be hidden in Settings, default on)
        if (Prefs.p(this).getBoolean("show_aviation", true)) {
            // PAFA aviation card (v1.3.6): flight category, decoded METAR, TAF line, NOTAM count; tap for details
            View avc = aviationCard(d);
            if (avc != null) col.addView(avc);
            col.addView(airportSearchCard());   // v1.3.9: any-airport search and flight plan
        }

        // Wind chill
        if (cur.has("wind_chill_f")) {
            col.addView(section("Wind chill", tv(temp(cur.opt("wind_chill_f"), celsius)
                    + "  (air " + temp(cur.opt("temp_f"), celsius) + ")", 16, 0xFFF2F8FB)));
        }

        TextView foot = tv("Sources: National Weather Service and other public feeds listed on the Fairbanks Weather page. Observations are preliminary.", 12, 0xFF8AA8B5);
        foot.setPadding(0, dp(16), 0, 0);
        col.addView(foot);
        TextView by = tv("by Chena Web Works", 12, 0xFF8AA8B5);
        by.setPadding(0, dp(6), 0, 0);
        by.setOnClickListener(v -> openChena());
        col.addView(by);
    }

    private String num(JSONObject row) {
        if (row == null || !row.has("observed") || row.isNull("observed")) return "—";
        String s = String.valueOf(row.opt("observed"));
        if (row.has("normal") && !row.isNull("normal")) s += "  (normal " + row.opt("normal") + ")";
        if (row.has("last_year") && !row.isNull("last_year")) s += "  last season " + row.opt("last_year");
        return s;
    }
    private String mins(int m){ return (m/60) + " hr " + (m%60) + " min"; }
    private String temp(Object v, boolean celsius) {
        if (v == null || v == JSONObject.NULL) return "—";
        double f = (v instanceof Number) ? ((Number) v).doubleValue() : Double.parseDouble(String.valueOf(v));
        double x = celsius ? (f - 32) * 5 / 9 : f;
        return Math.round(x) + "°";
    }
    private String hour(String iso) {
        try {
            Date t = new SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ssXXX", Locale.US).parse(iso);
            SimpleDateFormat out = new SimpleDateFormat("ha", Locale.US);
            out.setTimeZone(TimeZone.getTimeZone("America/Anchorage"));
            return out.format(t).toLowerCase(Locale.US);
        } catch (Exception e) { return ""; }
    }
    private String ak(String iso) {
        try {
            Date t = new SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ssXXX", Locale.US).parse(iso);
            SimpleDateFormat out = new SimpleDateFormat("h:mm a", Locale.US);
            out.setTimeZone(TimeZone.getTimeZone("America/Anchorage"));
            return out.format(t);
        } catch (Exception e) { return ""; }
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
    private MaterialCardView section(String title, View body) {
        MaterialCardView c = card();
        LinearLayout n = inner();
        n.addView(tv(title, 18, 0xFF5CCFE6));
        n.addView(body);
        c.addView(n);
        return c;
    }
    private LinearLayout h() { LinearLayout l = new LinearLayout(this); l.setOrientation(LinearLayout.HORIZONTAL); l.setGravity(Gravity.CENTER_VERTICAL); return l; }
    private TextView tv(String s, int sp, int color) {
        TextView t = new TextView(this);
        t.setText(s);
        t.setTextSize(sp);
        t.setTextColor(color);
        return t;
    }
    private int dp(int d){ return Math.round(d * getResources().getDisplayMetrics().density); }

    private TextView oneLine(TextView t) {
        t.setMaxLines(1);
        t.setEllipsize(TextUtils.TruncateAt.END);
        t.setSingleLine(true);
        return t;
    }

    private TextView tempCol(String value, int color, boolean bold) {
        TextView t = tv(value == null || value.isEmpty() ? "—" : value, 16, color);
        if (bold) t.setTypeface(Typeface.DEFAULT_BOLD);
        t.setGravity(Gravity.END | Gravity.CENTER_VERTICAL);
        t.setMinWidth(dp(48));
        t.setWidth(dp(52));
        t.setMaxLines(1);
        return t;
    }

    private String dayLabel(String name, String start) {
        String n = name == null ? "" : name.trim();
        String low = n.toLowerCase(Locale.US);
        if (low.equals("today") || low.equals("this afternoon") || low.equals("this morning")) return "Today";
        if (low.equals("tonight") || low.equals("this evening") || low.equals("overnight")) return "Tonight";
        String eee = weekday(start);
        if (!eee.isEmpty()) return eee;
        String base = n.replace(" Night", "").replace(" Afternoon", "").replace(" Evening", "");
        if (base.length() >= 3) return base.substring(0, 3);
        return n;
    }

    private String weekday(String iso) {
        if (iso == null || iso.isEmpty()) return "";
        try {
            Date t = new SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ssXXX", Locale.US).parse(iso);
            SimpleDateFormat out = new SimpleDateFormat("EEE", Locale.US);
            out.setTimeZone(TimeZone.getTimeZone("America/Anchorage"));
            return out.format(t);
        } catch (Exception e) { return ""; }
    }

    private View sevenDay(JSONArray daily, boolean celsius) {
        LinearLayout days = new LinearLayout(this);
        days.setOrientation(LinearLayout.VERTICAL);
        LinearLayout head = h();
        head.setPadding(0, 0, 0, dp(4));
        TextView spacer = tv("", 12, 0xFF8AA8B5);
        spacer.setLayoutParams(new LinearLayout.LayoutParams(0, -2, 1));
        head.addView(spacer);
        View iconGap = new View(this);
        LinearLayout.LayoutParams gapLp = new LinearLayout.LayoutParams(dp(36), 1);
        gapLp.setMargins(dp(6), 0, dp(8), 0);
        head.addView(iconGap, gapLp);
        TextView hiH = tv("High", 12, 0xFF8AA8B5);
        hiH.setGravity(Gravity.END);
        hiH.setWidth(dp(52));
        hiH.setMaxLines(1);
        TextView loH = tv("Low", 12, 0xFF8AA8B5);
        loH.setGravity(Gravity.END);
        loH.setWidth(dp(52));
        loH.setMaxLines(1);
        head.addView(hiH);
        head.addView(loH);
        days.addView(head);
        int i = 0;
        while (i < daily.length()) {
            JSONObject p = daily.optJSONObject(i);
            if (p == null) { i++; continue; }
            boolean daytime = p.optBoolean("day", true);
            JSONObject night = null;
            if (daytime && i + 1 < daily.length()) {
                JSONObject nxt = daily.optJSONObject(i + 1);
                if (nxt != null && !nxt.optBoolean("day", true)) night = nxt;
            }
            String label = dayLabel(p.optString("name"), p.optString("start"));
            String cond = p.optString("short");
            String icon = p.optString("icon");
            Double hi = daytime && p.has("temp_f") && !p.isNull("temp_f") ? p.optDouble("temp_f") : null;
            Double lo;
            if (night != null && night.has("temp_f") && !night.isNull("temp_f")) lo = night.optDouble("temp_f");
            else if (!daytime && p.has("temp_f") && !p.isNull("temp_f")) lo = p.optDouble("temp_f");
            else lo = null;
            LinearLayout r = h();
            r.setPadding(0, dp(6), 0, dp(6));
            r.setGravity(Gravity.CENTER_VERTICAL);
            LinearLayout lab = new LinearLayout(this);
            lab.setOrientation(LinearLayout.VERTICAL);
            lab.setLayoutParams(new LinearLayout.LayoutParams(0, -2, 1));
            TextView dayTv = tv(label, 16, 0xFFF2F8FB);
            dayTv.setTypeface(Typeface.DEFAULT_BOLD);
            oneLine(dayTv);
            lab.addView(dayTv);
            if (!cond.isEmpty()) lab.addView(oneLine(tv(cond, 12, 0xFF8AA8B5)));
            r.addView(lab);
            ImageView icv = new ImageView(this);
            int ir = WeatherData.iconRes(this, icon);
            if (ir != 0) icv.setImageResource(ir);
            LinearLayout.LayoutParams icLp = new LinearLayout.LayoutParams(dp(36), dp(36));
            icLp.setMargins(dp(6), 0, dp(8), 0);
            r.addView(icv, icLp);
            r.addView(tempCol(hi == null ? "" : temp(hi, celsius), 0xFFFFFFFF, true));
            r.addView(tempCol(lo == null ? "" : temp(lo, celsius), 0xFFB9D3DF, false));
            days.addView(r);
            i += (daytime && night != null) ? 2 : 1;
        }
        return days;
    }

    private View auroraCard(JSONObject d) {
        JSONObject au = d.optJSONObject("aurora");
        if (au == null) return null;
        LinearLayout auCol = new LinearLayout(this);
        auCol.setOrientation(LinearLayout.VERTICAL);
        LinearLayout auRow = h();
        Double kpVal = au.has("kp_now") && !au.isNull("kp_now") ? au.optDouble("kp_now") : null;
        ImageView dial = new ImageView(this);
        dial.setImageBitmap(KpDial.draw(kpVal, dp(96)));
        auRow.addView(dial, new LinearLayout.LayoutParams(dp(88), dp(88)));
        LinearLayout auTxt = new LinearLayout(this);
        auTxt.setOrientation(LinearLayout.VERTICAL);
        auTxt.setPadding(dp(12), 0, 0, 0);
        String chance = au.optString("chance", "");
        if (chance.isEmpty()) chance = KpDial.chance(kpVal) == null ? "" : KpDial.chance(kpVal);
        String chanceLine = chance.isEmpty() ? ("Kp " + KpDial.fmt(kpVal)) : (chance + " viewing");
        TextView chTv = tv(chanceLine, 20, KpDial.chanceColor(chance.isEmpty() ? null : chance));
        chTv.setTypeface(Typeface.DEFAULT_BOLD);
        oneLine(chTv);
        auTxt.addView(chTv);
        String outlook = au.optString("outlook", "");
        if (!outlook.isEmpty()) auTxt.addView(oneLine(tv(outlook + "  ·  now " + KpDial.fmt(kpVal), 14, 0xFFD8E8F2)));
        else auTxt.addView(tv("Kp " + KpDial.fmt(kpVal), 16, 0xFFE8F7FF));
        if (au.has("ovation_prob") && !au.isNull("ovation_prob"))
            auTxt.addView(oneLine(tv(au.optInt("ovation_prob") + "% chance overhead (OVATION)", 13, 0xFFB9D3DF)));
        auRow.addView(auTxt, new LinearLayout.LayoutParams(0, -2, 1));
        auCol.addView(auRow);
        JSONArray pers = au.optJSONArray("periods");
        if (pers != null && pers.length() > 0) {
            LinearLayout prow = h();
            prow.setPadding(0, dp(8), 0, 0);
            for (int i = 0; i < Math.min(6, pers.length()); i++) {
                JSONObject pr = pers.optJSONObject(i);
                if (pr == null) continue;
                String lab = pr.optString("t_ak");
                if (pr.has("kp") && !pr.isNull("kp")) lab += "\n" + KpDial.fmt(pr.optDouble("kp"));
                TextView pt = tv(lab, 12, KpDial.bandColor(pr.optDouble("kp", 0)));
                pt.setGravity(Gravity.CENTER);
                pt.setTypeface(Typeface.DEFAULT_BOLD);
                prow.addView(pt, new LinearLayout.LayoutParams(0, -2, 1));
            }
            auCol.addView(prow);
        }
        auCol.addView(tv("Fairbanks sits under the auroral oval, so Kp 2–3 is often enough on a dark, clear night. Source: NOAA SWPC.", 12, 0xFF8AA8B5));
        return section("Aurora forecast", auCol);
    }
    // ---- Live webcams (v1.3.5) -------------------------------------------------------------
    private static final String SITE_BASE = "https://akadventure.net/fairbanks-weather/";
    private static final ExecutorService CAM_POOL = Executors.newFixedThreadPool(2);
    private static final class CamBmp { final Bitmap small, full; CamBmp(Bitmap s, Bitmap f) { small = s; full = f; } int bytes() { return small.getByteCount() + (full == small ? 0 : full.getByteCount()); } }
    private static final android.util.LruCache<String, CamBmp> CAM_MEM = new android.util.LruCache<String, CamBmp>(12 * 1024 * 1024) {
        @Override protected int sizeOf(String k, CamBmp b) { return b.bytes(); }
    };

    private View camsCard(JSONObject d) {
        JSONArray cams = d.optJSONArray("cams");
        if (cams == null || cams.length() == 0) return null;
        LinearLayout body = new LinearLayout(this);
        body.setOrientation(LinearLayout.VERTICAL);
        TextView intro = tv("Stills are copied on the refresh cycle. Tap a picture to enlarge it; use the link under it to open the official camera.", 12, 0xFF8AA8B5);
        intro.setPadding(0, dp(4), 0, dp(8));
        body.addView(intro);
        int shown = 0;
        for (int i = 0; i < cams.length(); i++) {
            JSONObject c = cams.optJSONObject(i);
            if (c == null) continue;
            body.addView(camItem(c));
            shown++;
        }
        if (shown == 0) return null;
        return section("Live webcams", body);
    }

    private View camItem(JSONObject c) {
        String title = s(c, "title");
        String kind = s(c, "kind");
        String credit = s(c, "credit");
        String page = s(c, "page");
        String local = s(c, "local");
        boolean still = !local.isEmpty() && !"link".equals(kind) && !"live-video".equals(kind);
        boolean ok = c.optBoolean("ok", false);

        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(0xFF0B1520);
        bg.setCornerRadius(dp(14));
        box.setBackground(bg);
        box.setClipToOutline(true);
        box.setOutlineProvider(new ViewOutlineProvider() {
            @Override public void getOutline(View v, Outline o) { o.setRoundRect(0, 0, v.getWidth(), v.getHeight(), dp(14)); }
        });
        LinearLayout.LayoutParams blp = new LinearLayout.LayoutParams(-1, -2);
        blp.bottomMargin = dp(10);
        box.setLayoutParams(blp);

        if (still && ok) {
            ImageView iv = new ImageView(this);
            iv.setScaleType(ImageView.ScaleType.CENTER_CROP);
            iv.setAdjustViewBounds(false);
            iv.setBackgroundColor(0xFF0B1520);
            iv.setContentDescription(title);
            String url = SITE_BASE + local + "?t=" + Uri.encode(s(c, "fetched"));
            String key = s(c, "id") + "|" + s(c, "fetched");
            FrameLayout frame = new FrameLayout(this);
            frame.addView(iv, new FrameLayout.LayoutParams(-1, -1));
            TextView status = tv("Loading…", 13, 0xFF8AA8B5);
            status.setGravity(Gravity.CENTER);
            frame.addView(status, new FrameLayout.LayoutParams(-1, -1));
            box.addView(frame, new LinearLayout.LayoutParams(-1, dp(230)));
            final String fTitle = title, fPage = page;
            iv.setOnClickListener(v -> {
                Bitmap b = (Bitmap) iv.getTag(R.id.cam_full);
                if (b != null) showCamFull(b, fTitle, fPage);
            });
            loadCam(url, key, s(c, "id"), iv, status);
        } else {
            String msg;
            if (still) msg = "Image unavailable right now.";
            else msg = s(c, "note");
            if (msg.isEmpty()) msg = title;
            TextView ph = tv(msg, 13, 0xFFB9D3DF);
            ph.setPadding(dp(10), dp(14), dp(10), dp(6));
            box.addView(ph);
        }

        LinearLayout meta = new LinearLayout(this);
        meta.setOrientation(LinearLayout.VERTICAL);
        meta.setPadding(dp(10), dp(8), dp(10), dp(10));
        TextView t = tv(title, 15, 0xFFF2F8FB);
        t.setTypeface(Typeface.DEFAULT_BOLD);
        meta.addView(t);
        StringBuilder cr = new StringBuilder();
        if (!credit.isEmpty()) cr.append("live-video".equals(kind) ? credit : "Photo: " + credit);
        String taken = camTime(s(c, "taken"));
        if (!taken.isEmpty()) { if (cr.length() > 0) cr.append(" · "); cr.append(taken).append(" AKST"); }
        if (cr.length() > 0) meta.addView(tv(cr.toString(), 12, 0xFFB9D3DF));
        if (!page.isEmpty()) {
            String label = "live-video".equals(kind) ? "Live video" : ("link".equals(kind) ? "Open cameras" : "Open live camera");
            TextView link = tv(label + " ↗", 13, 0xFF8FDCF2);
            link.setPadding(0, dp(4), 0, dp(2));
            final String fPage = page;
            link.setOnClickListener(v -> openUrl(fPage));
            meta.addView(link);
        }
        if (s(c, "note").contains("Supplementary")) {
            meta.addView(tv("Supplementary situational-awareness images; not for determining flight weather minimums.", 11, 0xFF8AA8B5));
        }
        box.addView(meta);
        return box;
    }

    private String camTime(String iso) {
        if (iso == null || iso.isEmpty()) return "";
        String[] pats = {"yyyy-MM-dd'T'HH:mm:ss.SSSXXX", "yyyy-MM-dd'T'HH:mm:ssXXX", "EEE, dd MMM yyyy HH:mm:ss zzz"};
        for (String p : pats) {
            try {
                SimpleDateFormat in = new SimpleDateFormat(p, Locale.US);
                Date dt = in.parse(iso);
                SimpleDateFormat out = new SimpleDateFormat("h:mm a", Locale.US);
                out.setTimeZone(TimeZone.getTimeZone("America/Anchorage"));
                return out.format(dt);
            } catch (Exception ignored) {}
        }
        return "";
    }

    private void openUrl(String url) {
        try { startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url))); } catch (Exception ignored) {}
    }

    /** Tap to enlarge: full-screen dialog with the full-resolution still; tap or Back to close. */
    private void showCamFull(Bitmap bmp, String title, String page) {
        final android.app.Dialog dlg = new android.app.Dialog(this, android.R.style.Theme_Black_NoTitleBar_Fullscreen);
        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(0xFF000000);
        ImageView big = new ImageView(this);
        big.setImageBitmap(bmp);
        big.setScaleType(ImageView.ScaleType.FIT_CENTER);
        big.setContentDescription(title);
        root.addView(big, new FrameLayout.LayoutParams(-1, -1));
        LinearLayout cap = new LinearLayout(this);
        cap.setOrientation(LinearLayout.VERTICAL);
        cap.setBackgroundColor(0xB3000000);
        cap.setPadding(dp(14), dp(10), dp(14), dp(14));
        cap.addView(tv(title, 16, 0xFFFFFFFF));
        LinearLayout row = h();
        TextView close = tv("✕ Close", 14, 0xFF8FDCF2);
        close.setPadding(0, dp(6), dp(24), dp(4));
        close.setOnClickListener(v -> dlg.dismiss());
        row.addView(close);
        if (page != null && !page.isEmpty()) {
            TextView open = tv("Open live camera ↗", 14, 0xFF8FDCF2);
            open.setPadding(0, dp(6), 0, dp(4));
            open.setOnClickListener(v -> openUrl(page));
            row.addView(open);
        }
        cap.addView(row);
        FrameLayout.LayoutParams clp = new FrameLayout.LayoutParams(-1, -2, Gravity.BOTTOM);
        root.addView(cap, clp);
        big.setOnClickListener(v -> dlg.dismiss());
        dlg.setContentView(root);
        dlg.show();
    }

    private File camCacheDir() {
        File dir = new File(getCacheDir(), "cams");
        if (!dir.exists()) dir.mkdirs();
        return dir;
    }

    private static String safeName(String id) { return id.replaceAll("[^A-Za-z0-9_-]", "_"); }

    private void loadCam(String url, String key, String id, ImageView thumb, TextView status) {
        CamBmp mem = CAM_MEM.get(key);
        if (mem != null) { applyCam(thumb, status, mem.small, mem.full); return; }
        final android.content.Context app = getApplicationContext();
        CAM_POOL.execute(() -> {
            File dir = new File(app.getCacheDir(), "cams");
            if (!dir.exists()) dir.mkdirs();
            String base = safeName(id);
            File cached = new File(dir, base + "-" + Integer.toHexString(key.hashCode()) + ".jpg");
            byte[] data = null;
            boolean fresh = false;
            try {
                HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
                try {
                    c.setConnectTimeout(15000);
                    c.setReadTimeout(25000);
                    c.setRequestProperty("User-Agent", "FairbanksWeather/1.3.5 (https://akadventure.net/fairbanks-weather/)");
                    if (c.getResponseCode() == 200) {
                        InputStream in = c.getInputStream();
                        ByteArrayOutputStream bos = new ByteArrayOutputStream();
                        byte[] buf = new byte[8192];
                        int n;
                        while ((n = in.read(buf)) > 0) bos.write(buf, 0, n);
                        in.close();
                        data = bos.toByteArray();
                        fresh = data.length > 0;
                    }
                } finally { c.disconnect(); }
            } catch (Exception ignored) {}
            if (fresh) {
                try {
                    File tmp = new File(dir, cached.getName() + ".tmp");
                    FileOutputStream fo = new FileOutputStream(tmp);
                    fo.write(data); fo.close();
                    if (cached.exists()) cached.delete();
                    if (!tmp.renameTo(cached)) tmp.delete();
                    // drop older frames for this camera
                    File[] old = dir.listFiles();
                    if (old != null) for (File f : old) if (f.getName().startsWith(base + "-") && !f.equals(cached)) f.delete();
                } catch (Exception ignored) {}
            } else {
                // offline or server hiccup: use the newest saved frame for this camera
                File[] saved = dir.listFiles();
                File best = null;
                if (saved != null) for (File f : saved) if (f.getName().startsWith(base + "-") && f.getName().endsWith(".jpg") && (best == null || f.lastModified() > best.lastModified())) best = f;
                if (best != null) {
                    try {
                        FileInputStream fi = new FileInputStream(best);
                        ByteArrayOutputStream bos = new ByteArrayOutputStream();
                        byte[] buf = new byte[8192];
                        int n;
                        while ((n = fi.read(buf)) > 0) bos.write(buf, 0, n);
                        fi.close();
                        data = bos.toByteArray();
                    } catch (Exception ignored) {}
                }
            }
            Bitmap full = null, small = null;
            if (data != null && data.length > 0) {
                try {
                    BitmapFactory.Options o = new BitmapFactory.Options();
                    o.inJustDecodeBounds = true;
                    BitmapFactory.decodeByteArray(data, 0, data.length, o);
                    int sample = 1;
                    while (o.outWidth / (sample * 2) >= 1600 || o.outHeight / (sample * 2) >= 1600) sample *= 2;
                    o.inJustDecodeBounds = false;
                    o.inSampleSize = sample;
                    full = BitmapFactory.decodeByteArray(data, 0, data.length, o);
                    if (full != null) {
                        int tw = Math.max(480, getResources().getDisplayMetrics().widthPixels);
                        if (full.getWidth() > tw * 1.5) {
                            int th = Math.round(full.getHeight() * (tw * 1.5f / full.getWidth()));
                            small = Bitmap.createScaledBitmap(full, Math.round(tw * 1.5f), th, true);
                        } else small = full;
                    }
                } catch (Throwable ignored) {}
            }
            final Bitmap fFull = full, fSmall = small;
            final boolean fFresh = fresh;
            runOnUiThread(() -> {
                if (isFinishing() || isDestroyed()) return;
                if (fFull == null) {
                    status.setText("Image unavailable right now.");
                    status.setVisibility(View.VISIBLE);
                    return;
                }
                CAM_MEM.put(key, new CamBmp(fSmall, fFull));
                applyCam(thumb, status, fSmall, fFull);
                if (!fFresh) { status.setText("Showing last saved image (offline)."); status.setVisibility(View.VISIBLE); }
            });
        });
    }

    private void applyCam(ImageView thumb, TextView status, Bitmap small, Bitmap full) {
        thumb.setImageBitmap(small);
        thumb.setTag(R.id.cam_full, full);
        status.setVisibility(View.GONE);
    }

    // ---- PAFA aviation card (v1.3.6) ------------------------------------------------------
    private View aviationCard(JSONObject d) {
        final JSONObject av = d.optJSONObject("aviation");
        if (av == null) return null;
        JSONObject m = av.optJSONObject("metar");
        JSONObject taf = av.optJSONObject("taf");
        JSONObject n = av.optJSONObject("notams");
        float density = getResources().getDisplayMetrics().density;
        MaterialCardView c = card();
        LinearLayout in = inner();
        LinearLayout head = h();
        head.addView(tv("PAFA aviation", 18, 0xFF5CCFE6));
        LinearLayout.LayoutParams plp = new LinearLayout.LayoutParams(-2, -2);
        plp.leftMargin = dp(10);
        head.addView(AviationActivity.pill(this, av.optString("category"), density), plp);
        in.addView(head);
        String sub = "Fairbanks Intl";
        if (m != null && !m.optString("time_ak").isEmpty()) sub += " · METAR " + m.optString("time_ak");
        if (!av.optString("category_name").isEmpty()) sub += " · " + av.optString("category_name");
        TextView st = tv(sub, 12, 0xFF8AA8B5);
        st.setPadding(0, dp(2), 0, dp(8));
        in.addView(st);
        if (m != null) {
            if (av.optInt("metar_age_min", 0) > 90) {
                TextView old = tv("This observation is " + (Math.round(av.optInt("metar_age_min") / 6.0) / 10.0) + " hours old.", 13, 0xFFFFD166);
                old.setPadding(0, 0, 0, dp(6));
                in.addView(old);
            }
            String temp = (m.isNull("temp_f") ? "—" : m.optInt("temp_f") + "°F") + " / " + (m.isNull("dewpoint_f") ? "—" : m.optInt("dewpoint_f") + "°F");
            String alt = m.isNull("altimeter_inhg") ? m.optString("altimeter") : String.format(Locale.US, "%.2f inHg", m.optDouble("altimeter_inhg"));
            in.addView(avRow("Wind", m.optString("wind"), "Visibility", m.optString("visibility")));
            in.addView(avRow("Ceiling", m.optString("ceiling"), "Temp / dew point", temp));
            String wx = m.optString("weather");
            in.addView(avRow("Altimeter", alt, wx.isEmpty() || wx.startsWith("None") ? "" : "Weather", wx.startsWith("None") ? "" : wx));
        } else {
            in.addView(tv("Latest METAR unavailable right now.", 14, 0xFFB9D3DF));
        }
        SpannableStringBuilder tl = new SpannableStringBuilder();
        avAppend(tl, "TAF  ", 0xFFF2F8FB, true);
        avAppend(tl, taf != null ? taf.optString("summary") : "unavailable right now", 0xFFD8E8F2, false);
        TextView tt = new TextView(this);
        tt.setText(tl);
        tt.setTextSize(14);
        tt.setPadding(0, dp(8), 0, 0);
        in.addView(tt);
        SpannableStringBuilder nl = new SpannableStringBuilder();
        avAppend(nl, "NOTAMs  ", 0xFFF2F8FB, true);
        if (n == null || !n.optBoolean("ok", true) || n.isNull("count")) {
            avAppend(nl, "unavailable right now", 0xFFD8E8F2, false);
        } else {
            avAppend(nl, n.optInt("count") + " active", 0xFFD8E8F2, false);
            int cl = n.optInt("closures"), nv = n.optInt("nav_outages");
            if (cl > 0) avAppend(nl, "  ·  ⚠ " + cl + (cl > 1 ? " closures" : " closure") + " (runway/taxiway/airport)", 0xFFFF8A80, true);
            if (nv > 0) avAppend(nl, "  ·  ⚠ " + nv + " nav/equipment outage" + (nv > 1 ? "s" : ""), 0xFFFFC857, true);
            if (cl == 0 && nv == 0) avAppend(nl, "  ·  no closures or nav outages listed", 0xFF8AA8B5, false);
        }
        TextView nt = new TextView(this);
        nt.setText(nl);
        nt.setTextSize(14);
        nt.setPadding(0, dp(6), 0, 0);
        in.addView(nt);
        TextView hint = tv("Tap for METAR, TAF and every NOTAM ›", 13, 0xFF8FDCF2);
        hint.setPadding(0, dp(10), 0, 0);
        in.addView(hint);
        c.addView(in);
        c.setOnClickListener(v -> startActivity(new Intent(this, AviationActivity.class)));
        return c;
    }

    // ---- Airport search + flight plan card (v1.3.9) ---------------------------------------
    private View airportSearchCard() {
        MaterialCardView c = card();
        LinearLayout in = inner();
        in.addView(tv("Other airports & flight plan", 18, 0xFF5CCFE6));
        TextView sub = tv("Weather, TAF and NOTAMs for any US airport, plus a simple flight plan with weather alerts at both ends.", 13, 0xFF8AA8B5);
        sub.setPadding(0, dp(2), 0, dp(8));
        in.addView(sub);
        final android.widget.EditText et = new android.widget.EditText(this);
        et.setHint("PAFA, FAI, PANC, 2AK, Anchorage…");
        et.setHintTextColor(0xFF6F8C99);
        et.setTextColor(0xFFF2F8FB);
        et.setSingleLine(true);
        et.setTextSize(16);
        et.setInputType(android.text.InputType.TYPE_CLASS_TEXT | android.text.InputType.TYPE_TEXT_FLAG_CAP_CHARACTERS | android.text.InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
        et.setImeOptions(android.view.inputmethod.EditorInfo.IME_ACTION_SEARCH);
        android.graphics.drawable.GradientDrawable bg = new android.graphics.drawable.GradientDrawable();
        bg.setColor(0xFF0F2230); bg.setCornerRadius(dp(10)); bg.setStroke(dp(1), 0xFF2D4A5C);
        et.setBackground(bg);
        et.setPadding(dp(12), dp(10), dp(12), dp(10));
        in.addView(et, new LinearLayout.LayoutParams(-1, -2));
        final Runnable go = () -> {
            String q = et.getText().toString().trim();
            if (q.isEmpty()) return;
            Intent i = new Intent(this, AirportActivity.class);
            i.putExtra(AirportActivity.EXTRA_ID, q);
            startActivity(i);
        };
        et.setOnEditorActionListener((v, a, e) -> { go.run(); return true; });
        LinearLayout row = new LinearLayout(this);
        row.setOrientation(LinearLayout.HORIZONTAL);
        row.setPadding(0, dp(8), 0, 0);
        android.widget.Button b1 = new android.widget.Button(this);
        b1.setText("Search");
        b1.setAllCaps(false);
        b1.setOnClickListener(v -> go.run());
        android.widget.Button b2 = new android.widget.Button(this);
        b2.setText("✈ Flight plan");
        b2.setAllCaps(false);
        b2.setOnClickListener(v -> {
            Intent i = new Intent(this, AirportActivity.class);
            i.putExtra(AirportActivity.EXTRA_PLAN, true);
            startActivity(i);
        });
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0, -2, 1);
        lp.rightMargin = dp(8);
        row.addView(b1, lp);
        row.addView(b2, new LinearLayout.LayoutParams(0, -2, 1));
        in.addView(row);
        TextView disc = tv("Not for flight planning; get an official briefing (1-800-WX-BRIEF / 1800wxbrief.com).", 12, 0xFFFFC857);
        disc.setPadding(0, dp(8), 0, 0);
        in.addView(disc);
        c.addView(in);
        return c;
    }

    private View avRow(String k1, String v1, String k2, String v2) {
        LinearLayout r = new LinearLayout(this);
        r.setOrientation(LinearLayout.HORIZONTAL);
        r.setPadding(0, dp(3), 0, dp(3));
        r.addView(avCell(k1, v1), new LinearLayout.LayoutParams(0, -2, 1));
        r.addView(avCell(k2, v2), new LinearLayout.LayoutParams(0, -2, 1));
        return r;
    }

    private View avCell(String k, String v) {
        LinearLayout cell = new LinearLayout(this);
        cell.setOrientation(LinearLayout.VERTICAL);
        if (k.isEmpty()) return cell;
        cell.addView(tv(k.toUpperCase(Locale.US), 10, 0xFF8AA8B5));
        TextView val = tv(v, 15, 0xFFF2F8FB);
        val.setTypeface(Typeface.DEFAULT_BOLD);
        cell.addView(val);
        return cell;
    }

    private static void avAppend(SpannableStringBuilder sb, String s, int color, boolean bold) {
        int st = sb.length();
        sb.append(s);
        sb.setSpan(new android.text.style.ForegroundColorSpan(color), st, sb.length(), android.text.Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
        if (bold) sb.setSpan(new android.text.style.StyleSpan(Typeface.BOLD), st, sb.length(), android.text.Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
    }

    private void openChena() {
        try { startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse("https://chenawebworks.com"))); }
        catch (Exception ignored) {}
    }

    private void showAbout() {
        new AlertDialog.Builder(this)
                .setTitle("Fairbanks Weather")
                .setMessage("Version 1.3.11\nby Chena Web Works\n\nData from the National Weather Service and other public sources listed on the Fairbanks Weather page. Observations are preliminary.")
                .setPositiveButton("OK", null)
                .setNeutralButton("Chena Web Works", (d, w) -> openChena())
                .setNegativeButton("Releases on GitHub", (d, w) -> UpdateChecker.openUrl(this, UpdateChecker.RELEASES_URL))
                .show();
    }

    // ---- update banner (v1.3.11): unobtrusive, only when the manifest lists a newer versionCode ----
    private View updateBanner() {
        final UpdateChecker.Info i = UpdateChecker.cached(this);
        if (!UpdateChecker.available(this, i) || UpdateChecker.dismissed(this, i)) return null;
        LinearLayout b = new LinearLayout(this);
        b.setOrientation(LinearLayout.HORIZONTAL);
        b.setGravity(Gravity.CENTER_VERTICAL);
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(0xFF123A24); bg.setCornerRadius(dp(12)); bg.setStroke(dp(1), 0xFF2F6B49);
        b.setBackground(bg);
        b.setPadding(dp(12), dp(6), dp(6), dp(6));
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
        lp.topMargin = dp(4); lp.bottomMargin = dp(8);
        b.setLayoutParams(lp);
        TextView t = tv("Update available: v" + i.versionName, 14, 0xFFC9F0D8);
        t.setLayoutParams(new LinearLayout.LayoutParams(0, -2, 1));
        b.addView(t);
        android.widget.Button go = new android.widget.Button(this);
        go.setText("View"); go.setAllCaps(false);
        go.setOnClickListener(v -> startActivity(new Intent(this, UpdateActivity.class)));
        b.addView(go);
        android.widget.Button x = new android.widget.Button(this);
        x.setText("\u2715"); x.setAllCaps(false); x.setContentDescription("Dismiss update notice");
        x.setOnClickListener(v -> { UpdateChecker.dismiss(this, i); renderFromCache(); });
        b.addView(x);
        return b;
    }
}
