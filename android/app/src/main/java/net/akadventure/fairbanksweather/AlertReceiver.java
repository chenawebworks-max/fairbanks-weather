package net.akadventure.fairbanksweather;
import android.app.AlarmManager;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.Build;
import androidx.core.app.NotificationCompat;
import org.json.JSONArray;
import org.json.JSONObject;
import java.util.HashSet;
import java.util.Set;

public class AlertReceiver extends BroadcastReceiver {
    public static final String ACTION = "net.akadventure.fairbanksweather.ALERT_CHECK";
    @Override public void onReceive(Context ctx, Intent intent) {
        try {
            schedule(ctx);
            WeatherData.fetch(ctx);
            String raw = ctx.getSharedPreferences(WeatherData.PREFS, Context.MODE_PRIVATE).getString("json", null);
            if (raw == null) return;
            JSONArray alerts = new JSONObject(raw).optJSONArray("alerts");
            if (alerts == null) return;
            SharedPreferences p = ctx.getSharedPreferences("alerts", Context.MODE_PRIVATE);
            Set<String> seen = new HashSet<>(p.getStringSet("seen", new HashSet<>()));
            Set<String> now = new HashSet<>();
            NotificationManager nm = (NotificationManager) ctx.getSystemService(Context.NOTIFICATION_SERVICE);
            if (Build.VERSION.SDK_INT >= 26) {
                nm.createNotificationChannel(new NotificationChannel("wx", "Weather alerts", NotificationManager.IMPORTANCE_DEFAULT));
            }
            for (int i = 0; i < alerts.length(); i++) {
                JSONObject a = alerts.optJSONObject(i);
                if (a == null) continue;
                String id = a.optString("id", a.optString("event") + a.optString("onset"));
                now.add(id);
                if (seen.contains(id)) continue;
                String title = a.optString("event", "Weather alert");
                String text = a.optString("headline", a.optString("description", "New NWS alert"));
                Intent open = new Intent(ctx, MainActivity.class);
                PendingIntent pi = PendingIntent.getActivity(ctx, i, open, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
                nm.notify(id.hashCode(), new NotificationCompat.Builder(ctx, "wx")
                        .setSmallIcon(android.R.drawable.ic_dialog_info)
                        .setContentTitle(title)
                        .setContentText(text)
                        .setStyle(new NotificationCompat.BigTextStyle().bigText(text))
                        .setContentIntent(pi)
                        .setAutoCancel(true)
                        .build());
            }
            p.edit().putStringSet("seen", now).apply();
        } catch (Throwable ignored) {}
    }
    public static void schedule(Context ctx) {
        try {
            AlarmManager am = (AlarmManager) ctx.getSystemService(Context.ALARM_SERVICE);
            Intent i = new Intent(ctx, AlertReceiver.class);
            i.setAction(ACTION);
            PendingIntent pi = PendingIntent.getBroadcast(ctx, 11, i, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
            long iv = Math.max(15, Prefs.refreshMin(ctx)) * 60_000L;
            am.setInexactRepeating(AlarmManager.RTC, System.currentTimeMillis() + iv, iv, pi);
        } catch (Throwable ignored) {}
    }
}
