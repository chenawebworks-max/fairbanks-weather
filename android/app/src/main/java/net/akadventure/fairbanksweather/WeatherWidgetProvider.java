package net.akadventure.fairbanksweather;

import android.app.AlarmManager;
import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.graphics.Bitmap;
import android.os.Bundle;
import android.widget.RemoteViews;
import java.util.Calendar;

/**
 * Base widget provider. Subclasses pin a fixed layout so Samsung/One UI inflates a known-safe
 * initialLayout (no ConstraintLayout, no vectors, no previewLayout).
 */
public class WeatherWidgetProvider extends AppWidgetProvider {
    public static final String ACTION_REFRESH = "net.akadventure.fairbanksweather.REFRESH";
    public static final String ACTION_TICK = "net.akadventure.fairbanksweather.TICK";

    protected int layoutRes() { return R.layout.widget_medium; }
    protected int maxHours() { return 4; }

    @Override
    public void onUpdate(Context ctx, AppWidgetManager mgr, int[] ids) {
        try {
            for (int id : ids) updateOne(ctx, mgr, id);
            refreshAsync(ctx);
            schedule(ctx);
            RefreshWorker.ensureScheduled(ctx);
        } catch (Throwable ignored) {}
    }

    @Override
    public void onEnabled(Context ctx) {
        try { RefreshWorker.ensureScheduled(ctx); } catch (Throwable ignored) {}
    }

    @Override
    public void onAppWidgetOptionsChanged(Context ctx, AppWidgetManager mgr, int id, Bundle opts) {
        try { updateOne(ctx, mgr, id); } catch (Throwable ignored) {}
    }

    @Override
    public void onReceive(Context ctx, Intent intent) {
        try { super.onReceive(ctx, intent); } catch (Throwable ignored) {}
        String a = intent != null ? intent.getAction() : null;
        if (ACTION_REFRESH.equals(a) || ACTION_TICK.equals(a) || Intent.ACTION_BOOT_COMPLETED.equals(a)) {
            try {
                redrawAll(ctx);
                refreshAsync(ctx, ACTION_REFRESH.equals(a));
                schedule(ctx);
                RefreshWorker.ensureScheduled(ctx);
            } catch (Throwable ignored) {}
        }
    }

    /** Redraw every placed widget from cache. Never fetches, never broadcasts. */
    static void redrawAll(Context ctx) {
        AppWidgetManager mgr = AppWidgetManager.getInstance(ctx);
        WeatherWidgetProvider w = new WeatherWidgetProvider();
        for (Class<?> cls : new Class<?>[]{WidgetSmallProvider.class, WidgetMediumProvider.class, WidgetLargeProvider.class, WidgetThinProvider.class}) {
            try {
                int[] ids = mgr.getAppWidgetIds(new ComponentName(ctx, cls));
                if (ids == null) continue;
                for (int id : ids) {
                    try { w.updateOne(ctx, mgr, id, w.layoutFor(cls), cls); } catch (Throwable t) { w.fallback(ctx, mgr, id); }
                }
            } catch (Throwable ignored) {}
        }
    }

    int layoutFor(Class<?> cls) {
        if (cls == WidgetSmallProvider.class) return R.layout.widget_small;
        if (cls == WidgetLargeProvider.class) return R.layout.widget_large;
        if (cls == WidgetThinProvider.class) return R.layout.widget_thin;
        return R.layout.widget_medium;
    }

    private void updateOne(Context ctx, AppWidgetManager mgr, int id) {
        updateOne(ctx, mgr, id, layoutRes(), getClass());
    }

    private void updateOne(Context ctx, AppWidgetManager mgr, int id, int layout, Class<?> cls) {
        try {
            RemoteViews rv = new RemoteViews(ctx.getPackageName(), layout);
            bind(ctx, rv, layout);
            Intent open = new Intent(ctx, MainActivity.class);
            open.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP);
            rv.setOnClickPendingIntent(R.id.root,
                    PendingIntent.getActivity(ctx, id, open, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE));
            bindAlertBanner(ctx, rv, id, layout);
            try {
                Intent ref = new Intent(ctx, cls);
                ref.setAction(ACTION_REFRESH);
                rv.setOnClickPendingIntent(R.id.btn_refresh,
                        PendingIntent.getBroadcast(ctx, 1000 + id, ref, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE));
            } catch (Throwable ignored) {}
            mgr.updateAppWidget(id, rv);
        } catch (Throwable t) {
            fallback(ctx, mgr, id);
        }
    }

    void fallback(Context ctx, AppWidgetManager mgr, int id) {
        try {
            RemoteViews rv = new RemoteViews(ctx.getPackageName(), R.layout.widget_fallback);
            Intent open = new Intent(ctx, MainActivity.class);
            open.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP);
            rv.setOnClickPendingIntent(R.id.root,
                    PendingIntent.getActivity(ctx, id + 50, open, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE));
            mgr.updateAppWidget(id, rv);
        } catch (Throwable ignored) {}
    }

    private static final int[] H_BOX = {0, R.id.h1, R.id.h2, R.id.h3, R.id.h4, R.id.h5, R.id.h6};
    private static final int[] H_T = {0, R.id.h1_t, R.id.h2_t, R.id.h3_t, R.id.h4_t, R.id.h5_t, R.id.h6_t};
    private static final int[] H_I = {0, R.id.h1_i, R.id.h2_i, R.id.h3_i, R.id.h4_i, R.id.h5_i, R.id.h6_i};
    private static final int[] H_V = {0, R.id.h1_v, R.id.h2_v, R.id.h3_v, R.id.h4_v, R.id.h5_v, R.id.h6_v};
    private static final int[] H_P = {0, R.id.h1_p, R.id.h2_p, R.id.h3_p, R.id.h4_p, R.id.h5_p, R.id.h6_p};
    private static final int[] H_S = {0, R.id.h1_snow, R.id.h2_snow, R.id.h3_snow, R.id.h4_snow, R.id.h5_snow, R.id.h6_snow};

    private void bind(Context ctx, RemoteViews rv, int layout) {
        WeatherData d = WeatherData.fromCache(ctx);
        boolean small = layout == R.layout.widget_small;
        boolean thin = layout == R.layout.widget_thin;
        boolean large = layout == R.layout.widget_large;
        int maxHours = (small || thin) ? 0 : (large ? 6 : 4);
        int defIcon = WeatherData.iconRes(ctx, "night/bkn");
        if (d == null) {
            safeText(rv, R.id.cur_temp, "—");
            safeText(rv, R.id.cur_cond, "Loading…");
            safeText(rv, R.id.cur_updated, "Tap to open");
            try { rv.setViewVisibility(R.id.alert_banner, android.view.View.GONE); } catch (Throwable ignored) {}
            safeIcon(rv, R.id.cur_icon, defIcon);
            safeIcon(rv, R.id.wx_bg, R.drawable.wx_bg_cloudy_night);
            hideAurora(rv);
            return;
        }
        safeIcon(rv, R.id.wx_bg, WeatherData.backgroundRes(d.icon, d.kp, d.auroraChanceNow));
        safeText(rv, R.id.cur_temp, WeatherData.deg(d.tempF));
        try { rv.setTextColor(R.id.cur_temp, WeatherData.isVeryCold(d.tempF) ? 0xFF7EC8FF : 0xFFFFFFFF); } catch (Throwable ignored) {}
        safeText(rv, R.id.cur_cond, d.conditions == null || d.conditions.isEmpty() ? "Fairbanks" : d.conditions);
        if (d.place != null && !d.place.isEmpty()) safeText(rv, R.id.cur_place, d.place);
        int icon = WeatherData.iconRes(ctx, d.icon);
        safeIcon(rv, R.id.cur_icon, icon);
        if (d.hiF != null || d.loF != null)
            safeText(rv, R.id.cur_hilo, "H:" + WeatherData.deg(d.hiF) + "  L:" + WeatherData.deg(d.loF));
        String fetched = WeatherData.fetchedLabel(ctx);
        String obs = WeatherData.timeLabel(d.obsTime);
        String when;
        if (!fetched.isEmpty()) when = "Updated " + fetched;
        else if (!obs.isEmpty()) when = "Obs " + obs;
        else when = d.updatedAk == null ? "" : d.updatedAk;
        if (!fetched.isEmpty() && !obs.isEmpty() && layout != R.layout.widget_small && layout != R.layout.widget_thin) when += " · obs " + obs;
        if (!when.isEmpty()) safeText(rv, R.id.cur_updated, when);
        StringBuilder sub = new StringBuilder();
        if (d.windChillF != null && d.tempF != null && !d.windChillF.equals(d.tempF))
            sub.append("Feels ").append(WeatherData.deg(d.windChillF));
        if (d.alerts != null && d.alerts > 0) {
            if (sub.length() > 0) sub.append(" · ");
            sub.append("⚠ ").append(d.alerts).append(d.alerts == 1 ? " alert" : " alerts");
        }
        safeText(rv, R.id.cur_sub, sub.toString());
        if (large && d.coldestLine != null) safeText(rv, R.id.cur_coldest, d.coldestLine);
        bindAurora(ctx, rv, d, thin);
        if (maxHours == 0) return;
        java.util.List<WeatherData.Hour> hrs = d.hoursFrom(System.currentTimeMillis());
        int n = Math.min(maxHours, hrs.size());
        for (int i = 1; i <= maxHours; i++) {
            try {
                if (i <= n) {
                    WeatherData.Hour hr = hrs.get(i - 1);
                    rv.setViewVisibility(H_BOX[i], android.view.View.VISIBLE);
                    rv.setTextViewText(H_T[i], WeatherData.hourLabel(hr.t));
                    safeIcon(rv, H_I[i], WeatherData.iconRes(ctx, hr.icon));
                    rv.setTextViewText(H_V[i], WeatherData.deg(hr.tempF));
                    if (hr.pop >= 10) {
                        rv.setTextViewText(H_P[i], hr.pop + "%");
                        rv.setViewVisibility(H_P[i], android.view.View.VISIBLE);
                    } else {
                        rv.setTextViewText(H_P[i], "");
                        rv.setViewVisibility(H_P[i], android.view.View.INVISIBLE);
                    }
                    rv.setViewVisibility(H_S[i], WeatherData.isSnowy(hr.icon, hr.shortF) ? android.view.View.VISIBLE : android.view.View.GONE);
                } else {
                    rv.setViewVisibility(H_BOX[i], android.view.View.INVISIBLE);
                }
            } catch (Throwable ignored) {}
        }
    }

    /** Alert banner (v1.3.4): shown on every widget size while an NWS alert is active; tap opens that alert's details. */
    private void bindAlertBanner(Context ctx, RemoteViews rv, int id, int layout) {
        try {
            WeatherData d = WeatherData.fromCache(ctx);
            java.util.List<WeatherData.Alert> list = d == null ? null : d.alertList;
            if (list == null || list.isEmpty()) {
                rv.setViewVisibility(R.id.alert_banner, android.view.View.GONE);
                return;
            }
            WeatherData.Alert a = list.get(0);
            boolean thin = layout == R.layout.widget_thin;
            String text = "⚠ " + a.event;
            if (list.size() > 1) text += " +" + (list.size() - 1);
            String until = a.until == null ? "" : a.until.trim();
            if (!thin && !until.isEmpty()) text += " · " + until;
            rv.setTextViewText(R.id.alert_banner, text);
            boolean severe = "Extreme".equalsIgnoreCase(a.severity) || "Severe".equalsIgnoreCase(a.severity);
            rv.setInt(R.id.alert_banner, "setBackgroundResource", severe ? R.drawable.alert_banner_bg_severe : R.drawable.alert_banner_bg);
            rv.setViewVisibility(R.id.alert_banner, android.view.View.VISIBLE);
            Intent open = new Intent(ctx, MainActivity.class);
            open.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP | Intent.FLAG_ACTIVITY_SINGLE_TOP);
            open.putExtra(MainActivity.EXTRA_ALERT_INDEX, a.i);
            if (a.id != null && !a.id.isEmpty()) open.putExtra(MainActivity.EXTRA_ALERT_ID, a.id);
            open.setData(android.net.Uri.parse("fbxweather://alert/" + a.i));
            rv.setOnClickPendingIntent(R.id.alert_banner,
                    PendingIntent.getActivity(ctx, 5000 + id, open, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE));
        } catch (Throwable ignored) {}
    }

    private static void safeText(RemoteViews rv, int id, String v) {
        try { rv.setTextViewText(id, v == null ? "" : v); } catch (Throwable ignored) {}
    }
    private static void safeIcon(RemoteViews rv, int id, int res) {
        if (res == 0) return;
        try { rv.setImageViewResource(id, res); } catch (Throwable ignored) {}
    }

    private static final int[] AURORA_P = {0, R.id.aurora_p1, R.id.aurora_p2, R.id.aurora_p3, R.id.aurora_p4, R.id.aurora_p5};

    private static void hideAurora(RemoteViews rv) {
        try { rv.setViewVisibility(R.id.aurora_row, android.view.View.GONE); } catch (Throwable ignored) {}
        try { rv.setViewVisibility(R.id.kp_dial, android.view.View.GONE); } catch (Throwable ignored) {}
        try { rv.setViewVisibility(R.id.aurora_chance, android.view.View.GONE); } catch (Throwable ignored) {}
        try { rv.setViewVisibility(R.id.aurora_outlook, android.view.View.GONE); } catch (Throwable ignored) {}
    }

    private static void bindAurora(Context ctx, RemoteViews rv, WeatherData d, boolean thin) {
        if (d.kp == null && d.auroraChance == null && d.auroraOutlook == null) {
            hideAurora(rv);
            return;
        }
        try { rv.setViewVisibility(R.id.aurora_row, android.view.View.VISIBLE); } catch (Throwable ignored) {}
        try { rv.setViewVisibility(R.id.kp_dial, android.view.View.VISIBLE); } catch (Throwable ignored) {}
        try { rv.setViewVisibility(R.id.aurora_chance, android.view.View.VISIBLE); } catch (Throwable ignored) {}
        try { rv.setViewVisibility(R.id.aurora_outlook, android.view.View.VISIBLE); } catch (Throwable ignored) {}
        String chance = d.auroraChance;
        String line;
        if (chance == null) line = "Aurora";
        else if (d.auroraChanceNow != null && d.auroraChanceNow.equals(chance) && ("Good".equals(chance) || "Great".equals(chance)))
            line = chance + " now";
        else if (d.auroraOutlook != null && d.auroraOutlook.startsWith("Tonight"))
            line = "Tonight: " + chance;
        else line = chance + " viewing";
        safeText(rv, R.id.aurora_chance, line);
        try { rv.setTextColor(R.id.aurora_chance, KpDial.chanceColor(chance)); } catch (Throwable ignored) {}
        String outlook = d.auroraOutlook == null ? "" : d.auroraOutlook;
        if (d.kp != null) {
            String now = "now " + KpDial.fmt(d.kp);
            if (outlook.isEmpty()) outlook = "Kp " + KpDial.fmt(d.kp);
            else if (!outlook.contains(now)) outlook = outlook + " · " + now;
        }
        safeText(rv, R.id.aurora_outlook, outlook);
        try {
            float den = ctx.getResources().getDisplayMetrics().density;
            int dp = thin ? 36 : 52;
            int px = Math.max(128, Math.round(dp * den * 2));
            Bitmap bm = KpDial.draw(d.kp, px);
            rv.setImageViewBitmap(R.id.kp_dial, bm);
        } catch (Throwable ignored) {
            try { rv.setImageViewResource(R.id.kp_dial, R.drawable.kp_dial); } catch (Throwable ignored2) {}
        }
        if (thin && (d.auroraChance != null || d.auroraOutlook != null)) {
            try { rv.setViewVisibility(R.id.cur_hilo, android.view.View.GONE); } catch (Throwable ignored) {}
        }
        for (int i = 1; i <= 5; i++) {
            try {
                if (i <= d.auroraPeriods.size()) {
                    WeatherData.Period p = d.auroraPeriods.get(i - 1);
                    String lab = (p.tAk == null ? "" : p.tAk) + (p.kp == null ? "" : " " + KpDial.fmt(p.kp));
                    rv.setTextViewText(AURORA_P[i], lab.trim());
                    rv.setViewVisibility(AURORA_P[i], android.view.View.VISIBLE);
                    if (p.kp != null) rv.setTextColor(AURORA_P[i], KpDial.bandColor(p.kp) | 0xFF000000);
                } else {
                    rv.setViewVisibility(AURORA_P[i], android.view.View.GONE);
                }
            } catch (Throwable ignored) {}
        }
    }

    private static final java.util.concurrent.atomic.AtomicBoolean IN_FLIGHT = new java.util.concurrent.atomic.AtomicBoolean(false);

    public static void refreshAsync(Context ctx) { refreshAsync(ctx, false); }

    /** Single-flight background refresh. The gated fetcher decides whether the network is touched;
     *  afterwards widgets are redrawn directly (no ACTION_APPWIDGET_UPDATE broadcast, which in
     *  v1.1-1.3.1 re-entered onUpdate and looped). */
    public static void refreshAsync(Context ctx, boolean manual) {
        final Context app = ctx.getApplicationContext();
        if (!IN_FLIGHT.compareAndSet(false, true)) return;
        new Thread(() -> {
            try {
                WeatherData.fetch(app, manual);
            } catch (Throwable ignored) {
            } finally {
                IN_FLIGHT.set(false);
            }
            try { redrawAll(app); } catch (Throwable ignored) {}
        }, "wx-refresh").start();
    }

    /** Periodic updates come from updatePeriodMillis (30 min). Cancel the TICK alarm older builds set. */
    static void schedule(Context ctx) {
        try {
            AlarmManager am = (AlarmManager) ctx.getSystemService(Context.ALARM_SERVICE);
            Intent i = new Intent(ctx, WidgetMediumProvider.class);
            i.setAction(ACTION_TICK);
            PendingIntent pi = PendingIntent.getBroadcast(ctx, 7, i, PendingIntent.FLAG_NO_CREATE | PendingIntent.FLAG_IMMUTABLE);
            if (pi != null) { am.cancel(pi); pi.cancel(); }
        } catch (Throwable ignored) {}
    }
}
