package net.akadventure.fairbanksweather;

import android.content.Context;
import android.content.SharedPreferences;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Date;
import java.util.List;
import java.util.Locale;
import java.util.TimeZone;

/** Cached weather payload from data.json / widget.json, with conditional GET. */
public class WeatherData {
    public static final String URL_DATA = "https://akadventure.net/fairbanks-weather/data.json";
    public static final String URL_WIDGET = "https://akadventure.net/fairbanks-weather/widget.json";
    public static final String PREFS = "wx";
    public Double tempF, windChillF;
    public String conditions = "", icon = "", obsTime = "", place = "Fairbanks, AK", stationId = "", updatedAk = "";
    public Integer alerts;
    public Double hiF, loF, kp, auroraPeakKp;
    public Integer ovationProb;
    public String auroraChance, auroraChanceNow, auroraPeakAt, auroraOutlook;
    public final java.util.List<Period> auroraPeriods = new java.util.ArrayList<>();
    public final List<Hour> hours = new ArrayList<>();
    /** Active NWS alerts from widget.json alert_list (v1.3.4). */
    public final List<Alert> alertList = new ArrayList<>();
    public boolean alertListKnown = false;

    public static class Alert {
        public int i;
        public String id = "", event = "", severity = "", until = "", ends = "";
    }
    public String coldestLine = "";

    public static class Hour {
        public String t, icon, shortF;
        public Double tempF;
        public int pop;
    }

    public static class Period {
        public String t, tAk, kind;
        public Double kp;
    }

    public static WeatherData fromCache(Context ctx) {
        SharedPreferences p = ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
        String raw = p.getString("widget", null);
        if (raw == null) raw = p.getString("json", null);
        if (raw == null) return null;
        try { return parse(raw); } catch (Exception e) { return null; }
    }

    public static WeatherData parse(String raw) throws Exception {
        JSONObject j = new JSONObject(raw);
        WeatherData d = new WeatherData();
        // widget.json is flat; data.json nests current / widget / stations
        JSONObject cur = j.optJSONObject("current");
        JSONObject w = j.optJSONObject("widget");
        JSONObject src = w != null ? w : j;
        if (cur != null && !src.has("temp_f")) {
            d.tempF = cur.has("temp_f") && !cur.isNull("temp_f") ? cur.getDouble("temp_f") : null;
            d.conditions = cur.optString("conditions", "");
            d.icon = cur.optString("icon", "");
            d.windChillF = cur.has("wind_chill_f") && !cur.isNull("wind_chill_f") ? cur.optDouble("wind_chill_f") : null;
            d.obsTime = cur.optString("time", "");
            d.place = cur.optString("station", "Fairbanks, AK");
        } else {
            d.tempF = src.has("temp_f") && !src.isNull("temp_f") ? src.getDouble("temp_f") : null;
            d.conditions = src.optString("conditions", "");
            d.icon = src.optString("icon", "");
            d.windChillF = src.has("wind_chill_f") && !src.isNull("wind_chill_f") ? src.optDouble("wind_chill_f") : null;
            d.obsTime = src.optString("obs_time", src.optString("time", ""));
        }
        d.alerts = src.has("alerts") ? src.optInt("alerts") : (j.optJSONArray("alerts") != null ? j.getJSONArray("alerts").length() : null);
        JSONArray als = src.optJSONArray("alert_list");
        if (als == null) als = w != null ? null : j.optJSONObject("widget") != null ? j.optJSONObject("widget").optJSONArray("alert_list") : null;
        if (als != null) {
            d.alertListKnown = true;
            for (int k = 0; k < als.length(); k++) {
                JSONObject a = als.optJSONObject(k);
                if (a == null) continue;
                Alert x = new Alert();
                x.i = a.optInt("i", k);
                x.id = a.optString("id", "");
                x.event = a.optString("event", "Alert");
                x.severity = a.optString("severity", "");
                x.until = a.optString("until", "");
                x.ends = a.optString("ends", a.optString("expires", ""));
                d.alertList.add(x);
            }
        } else if (j.optJSONArray("alerts") != null) {
            // full data.json parsed directly: build the list from the alert objects
            JSONArray fa = j.optJSONArray("alerts");
            d.alertListKnown = true;
            for (int k = 0; k < fa.length(); k++) {
                JSONObject a = fa.optJSONObject(k);
                if (a == null) continue;
                Alert x = new Alert();
                x.i = k; x.id = a.optString("id", ""); x.event = a.optString("event", "Alert");
                x.severity = a.optString("severity", ""); x.ends = a.optString("ends", a.optString("expires", ""));
                d.alertList.add(x);
            }
        }
        d.hiF = num(src, "today_high_f");
        if (d.hiF == null) d.hiF = num(j, "today_high_f");
        d.loF = num(src, "today_low_f");
        if (d.loF == null) d.loF = num(j, "today_low_f");
        d.updatedAk = src.optString("updated_ak", j.optString("generated_ak", ""));
        if (src.has("kp") && !src.isNull("kp")) d.kp = src.optDouble("kp");
        JSONObject au = j.optJSONObject("aurora");
        if (d.kp == null && au != null && au.has("kp_now") && !au.isNull("kp_now")) d.kp = au.optDouble("kp_now");
        parseAurora(d, src, au);
        JSONArray hours = src.optJSONArray("hourly");
        if (hours == null) hours = j.optJSONArray("hourly");
        if (hours != null) {
            for (int i = 0; i < hours.length(); i++) {
                JSONObject h = hours.getJSONObject(i);
                Hour x = new Hour();
                x.t = h.optString("t");
                x.tempF = h.has("temp_f") && !h.isNull("temp_f") ? h.getDouble("temp_f") : null;
                x.icon = h.optString("icon");
                x.pop = h.optInt("pop", 0);
                x.shortF = h.optString("short");
                d.hours.add(x);
            }
        }
        JSONArray st = j.optJSONArray("stations");
        if (st != null && st.length() > 0) {
            JSONObject coldest = null;
            double lo = Double.POSITIVE_INFINITY;
            for (int i = 0; i < st.length(); i++) {
                JSONObject s = st.getJSONObject(i);
                if (!s.has("temp_f") || s.isNull("temp_f")) continue;
                double tf = s.getDouble("temp_f");
                if (tf < lo) { lo = tf; coldest = s; }
            }
            if (coldest != null) {
                d.coldestLine = "Coldest: " + coldest.optString("name") + " " + deg(lo);
            }
        }
        return d;
    }

    // ---- Shared, rate-limited fetcher (v1.3.3) ----
    // Every caller (widgets, app, alerts) goes through fetch(). Network is touched at most once per
    // FRESH_MS automatically, at most once per MANUAL_MIN_MS on manual refresh, and failures back off
    // exponentially from 5 minutes. A single-flight lock means concurrent callers share one request.
    static final long FRESH_MS = 13 * 60_000L; // 13 min so a 15-min WorkManager tick is never skipped by jitter
    static final long MANUAL_MIN_MS = 60_000L;
    static final long BACKOFF_BASE_MS = 5 * 60_000L;
    static final long BACKOFF_MAX_MS = 6 * 60 * 60_000L;
    private static final Object LOCK = new Object();
    private static long memLastAttempt = 0, memLastSuccess = 0;

    public static WeatherData fetch(Context ctx) throws Exception { return fetch(ctx, false); }

    /** Returns fresh or cached data. Never loops, never retries immediately. */
    public static WeatherData fetch(Context ctx, boolean manual) throws Exception {
        synchronized (LOCK) {
            SharedPreferences p = ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
            long now = System.currentTimeMillis();
            long lastOk = Math.max(memLastSuccess, p.getLong("fetched", 0));
            long lastTry = Math.max(memLastAttempt, p.getLong("last_attempt", 0));
            int fails = p.getInt("fail_count", 0);
            // Clock went backwards: treat stamps as just now rather than allowing a burst.
            if (lastTry > now) lastTry = now;
            if (lastOk > now) lastOk = now;
            boolean allowed;
            if (manual) {
                allowed = now - lastTry >= MANUAL_MIN_MS;
            } else {
                allowed = now - lastOk >= FRESH_MS && now - lastTry >= MANUAL_MIN_MS;
                if (allowed && fails > 0) {
                    long wait = Math.min(BACKOFF_MAX_MS, BACKOFF_BASE_MS << Math.min(fails - 1, 10));
                    allowed = now - lastTry >= wait;
                }
            }
            if (!allowed) {
                WeatherData d = fromCache(ctx);
                if (d != null) return d;
                throw new Exception("rate-limited; no cache yet");
            }
            memLastAttempt = now;
            p.edit().putLong("last_attempt", now).commit();
            try {
                WeatherData d = network(ctx, p);
                memLastSuccess = System.currentTimeMillis();
                p.edit().putInt("fail_count", 0).putLong("fetched", memLastSuccess).apply();
                return d;
            } catch (Exception e) {
                p.edit().putInt("fail_count", Math.min(fails + 1, 20)).apply();
                WeatherData d = fromCache(ctx);
                if (d != null) return d;
                throw e;
            }
        }
    }

    /** One conditional GET of data.json. */
    private static WeatherData network(Context ctx, SharedPreferences p) throws Exception {
        String etag = p.getString("etag", null);
        HttpURLConnection c = (HttpURLConnection) new URL(URL_DATA).openConnection();
        try {
            c.setConnectTimeout(15000);
            c.setReadTimeout(20000);
            c.setUseCaches(false);
            c.setRequestProperty("User-Agent", "FairbanksWeather/1.3.3 (https://akadventure.net/fairbanks-weather/)");
            c.setRequestProperty("Accept", "application/json");
            if (etag != null) c.setRequestProperty("If-None-Match", etag);
            c.setInstanceFollowRedirects(true);
            int code = c.getResponseCode();
            if (code == 304) {
                WeatherData d = fromCache(ctx);
                if (d != null) return d;
            }
            if (code != 200) throw new Exception("HTTP " + code);
            InputStream in = c.getInputStream();
            ByteArrayOutputStream bos = new ByteArrayOutputStream();
            byte[] buf = new byte[4096];
            int n;
            while ((n = in.read(buf)) > 0) bos.write(buf, 0, n);
            in.close();
            String raw = bos.toString("UTF-8");
            WeatherData parsed = parse(raw);
            SharedPreferences.Editor ed = p.edit().putString("json", raw);
            String next = c.getHeaderField("ETag");
            if (next != null) ed.putString("etag", next);
            try {
                JSONObject j = new JSONObject(raw);
                if (j.has("widget")) {
                    JSONObject wj = j.getJSONObject("widget");
                    JSONArray full = j.optJSONArray("hourly");
                    JSONArray part = wj.optJSONArray("hourly");
                    // keep the long hourly list so columns can roll forward between fetches
                    if (full != null && (part == null || full.length() > part.length())) wj.put("hourly", full);
                    ed.putString("widget", wj.toString());
                }
            } catch (Exception ignored) {}
            ed.apply();
            return parsed;
        } finally {
            c.disconnect();
        }
    }

    /** Time of the last successful check of the server, "2:30 PM"; empty if never. */
    public static String fetchedLabel(Context ctx) {
        long t = ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getLong("fetched", 0);
        if (t <= 0) return "";
        SimpleDateFormat out = new SimpleDateFormat("h:mm a", Locale.US);
        out.setTimeZone(TimeZone.getTimeZone("America/Anchorage"));
        return out.format(new Date(t));
    }

    public static long fetchedAt(Context ctx) {
        return ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getLong("fetched", 0);
    }

    /** True when cached data is older than FRESH_MS (or missing). */
    public static boolean isStale(Context ctx) {
        return System.currentTimeMillis() - fetchedAt(ctx) >= FRESH_MS;
    }

    /** Hourly columns for "now": drops hours whose slot has already ended, so a cached list rolls forward. */
    public java.util.List<Hour> hoursFrom(long nowMs) {
        java.util.List<Hour> out = new ArrayList<>();
        SimpleDateFormat f = new SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ssXXX", Locale.US);
        for (Hour h : hours) {
            try {
                long start = f.parse(h.t).getTime();
                if (start + 3_600_000L > nowMs) out.add(h);
            } catch (Exception e) { out.add(h); }
        }
        return out;
    }

    public static String deg(Double v) {
        if (v == null) return "—";
        return Math.round(v) + "°";
    }

    public static String timeLabel(String iso) {
        if (iso == null || iso.isEmpty()) return "";
        try {
            Date t = new SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ssXXX", Locale.US).parse(iso);
            SimpleDateFormat out = new SimpleDateFormat("h:mm a", Locale.US);
            out.setTimeZone(TimeZone.getTimeZone("America/Anchorage"));
            return out.format(t);
        } catch (Exception e) {
            return "";
        }
    }

    public static String hourLabel(String iso) {
        if (iso == null || iso.isEmpty()) return "";
        try {
            Date t = new SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ssXXX", Locale.US).parse(iso);
            SimpleDateFormat out = new SimpleDateFormat("ha", Locale.US);
            out.setTimeZone(TimeZone.getTimeZone("America/Anchorage"));
            return out.format(t).toLowerCase(Locale.US).replace("am", "am").replace("pm", "pm");
        } catch (Exception e) {
            return "";
        }
    }

    private static Double num(JSONObject o, String key) throws Exception {
        if (o == null || !o.has(key) || o.isNull(key)) return null;
        return o.getDouble(key);
    }

    public static boolean isSnowy(String icon, String shortF) {
        String s = ((icon == null ? "" : icon) + " " + (shortF == null ? "" : shortF)).toLowerCase(Locale.US);
        return s.contains("snow") || s.contains("blizzard") || s.contains("sleet");
    }

    public static boolean isVeryCold(Double tempF) {
        return tempF != null && tempF <= 0;
    }

    public static int backgroundRes(String icon, Double kp) {
        return backgroundRes(icon, kp, null);
    }

    public static int backgroundRes(String icon, Double kp, String chanceNow) {
        String s = icon == null ? "" : icon.toLowerCase(Locale.US);
        boolean night = s.contains("night");
        boolean snow = s.contains("snow") || s.contains("blizzard") || s.contains("sleet");
        String ch = chanceNow != null ? chanceNow : KpDial.chance(kp);
        if (night && ch != null && !"Low".equals(ch)) {
            if ("Great".equals(ch)) return R.drawable.wx_bg_aurora_great;
            if ("Good".equals(ch)) return R.drawable.wx_bg_aurora_good;
            if (!snow) return R.drawable.wx_bg_aurora_fair;
        }
        if (snow) return R.drawable.wx_bg_snow;
        boolean clear = s.contains("skc") || s.contains("few");
        if (clear) return night ? R.drawable.wx_bg_clear_night : R.drawable.wx_bg_clear_day;
        return night ? R.drawable.wx_bg_cloudy_night : R.drawable.wx_bg_cloudy;
    }

    private static void parseAurora(WeatherData d, JSONObject src, JSONObject au) {
        if (src != null) {
            d.auroraChance = emptyToNull(src.optString("aurora_chance", null));
            d.auroraChanceNow = emptyToNull(src.optString("aurora_chance_now", null));
            if (src.has("aurora_peak_kp") && !src.isNull("aurora_peak_kp")) d.auroraPeakKp = src.optDouble("aurora_peak_kp");
            d.auroraPeakAt = emptyToNull(src.optString("aurora_peak_at", null));
            d.auroraOutlook = emptyToNull(src.optString("aurora_outlook", null));
            if (src.has("ovation_prob") && !src.isNull("ovation_prob")) d.ovationProb = src.optInt("ovation_prob");
            fillPeriods(d, src.optJSONArray("aurora_periods"));
        }
        if (au != null) {
            if (d.auroraChance == null) d.auroraChance = emptyToNull(au.optString("chance", null));
            if (d.auroraChanceNow == null) d.auroraChanceNow = emptyToNull(au.optString("chance_now", null));
            if (d.auroraPeakKp == null && au.has("peak_kp") && !au.isNull("peak_kp")) d.auroraPeakKp = au.optDouble("peak_kp");
            if (d.auroraPeakAt == null) d.auroraPeakAt = emptyToNull(au.optString("peak_at", null));
            if (d.auroraOutlook == null) d.auroraOutlook = emptyToNull(au.optString("outlook", null));
            if (d.ovationProb == null && au.has("ovation_prob") && !au.isNull("ovation_prob")) d.ovationProb = au.optInt("ovation_prob");
            if (d.auroraPeriods.isEmpty()) fillPeriods(d, au.optJSONArray("periods"));
        }
        if (d.auroraChanceNow == null) d.auroraChanceNow = KpDial.chance(d.kp);
        if (d.auroraChance == null) d.auroraChance = d.auroraChanceNow;
    }

    private static void fillPeriods(WeatherData d, JSONArray arr) {
        if (arr == null) return;
        d.auroraPeriods.clear();
        for (int i = 0; i < arr.length(); i++) {
            JSONObject p = arr.optJSONObject(i);
            if (p == null) continue;
            Period x = new Period();
            x.t = p.optString("t", null);
            x.tAk = p.optString("t_ak", null);
            x.kind = p.optString("kind", null);
            if (p.has("kp") && !p.isNull("kp")) x.kp = p.optDouble("kp");
            d.auroraPeriods.add(x);
        }
    }

    private static String emptyToNull(String v) {
        return (v == null || v.isEmpty() || "null".equals(v)) ? null : v;
    }

    public static int iconRes(Context ctx, String icon) {
        String slug = "wx_default";
        if (icon != null && !icon.isEmpty()) {
            String s = icon.toLowerCase(Locale.US).replace("-", "_");
            // NWS "day/snow,50/snow,80" -> first condition only
            int comma = s.indexOf(',');
            if (comma > 0) s = s.substring(0, comma);
            s = s.replace("/", "_");
            if (!s.startsWith("day_") && !s.startsWith("night_")) {
                s = "day_" + s;
            }
            slug = "wx_" + s;
        }
        int id = ctx.getResources().getIdentifier(slug, "drawable", ctx.getPackageName());
        if (id == 0) {
            String fallback = slug.contains("night") ? "wx_night_bkn" : "wx_day_bkn";
            id = ctx.getResources().getIdentifier(fallback, "drawable", ctx.getPackageName());
        }
        if (id == 0) id = ctx.getResources().getIdentifier("wx_default", "drawable", ctx.getPackageName());
        return id;
    }
}
