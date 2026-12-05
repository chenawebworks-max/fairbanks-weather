package net.akadventure.fairbanksweather;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import androidx.annotation.NonNull;
import androidx.work.Constraints;
import androidx.work.ExistingPeriodicWorkPolicy;
import androidx.work.NetworkType;
import androidx.work.PeriodicWorkRequest;
import androidx.work.WorkManager;
import androidx.work.Worker;
import androidx.work.WorkerParameters;
import java.util.concurrent.TimeUnit;

/**
 * v1.3.3: reliable 15-minute refresh. Calls the shared, gated WeatherData.fetch() (single in-flight,
 * minimum interval, exponential backoff) and then redraws widgets directly with
 * AppWidgetManager.updateAppWidget. It never broadcasts ACTION_APPWIDGET_UPDATE.
 */
public class RefreshWorker extends Worker {
    static final String UNIQUE = "fbx-wx-refresh";

    public RefreshWorker(@NonNull Context ctx, @NonNull WorkerParameters p) { super(ctx, p); }

    @NonNull @Override
    public Result doWork() {
        Context c = getApplicationContext();
        try { WeatherData.fetch(c, false); } catch (Throwable ignored) {}
        try { WeatherWidgetProvider.redrawAll(c); } catch (Throwable ignored) {}
        return Result.success();
    }

    /** Idempotent: KEEP leaves an existing schedule alone. */
    public static void ensureScheduled(Context ctx) {
        try {
            Constraints cons = new Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build();
            PeriodicWorkRequest req = new PeriodicWorkRequest.Builder(RefreshWorker.class, 15, TimeUnit.MINUTES)
                    .setConstraints(cons).build();
            WorkManager.getInstance(ctx.getApplicationContext())
                    .enqueueUniquePeriodicWork(UNIQUE, ExistingPeriodicWorkPolicy.KEEP, req);
        } catch (Throwable ignored) {}
    }

    private static boolean registered = false;

    /** Best effort: while our process is alive, refresh stale data when the user unlocks / turns the screen on. */
    public static synchronized void registerScreenOn(Context ctx) {
        if (registered) return;
        try {
            final Context app = ctx.getApplicationContext();
            IntentFilter f = new IntentFilter();
            f.addAction(Intent.ACTION_USER_PRESENT);
            f.addAction(Intent.ACTION_SCREEN_ON);
            app.registerReceiver(new BroadcastReceiver() {
                @Override public void onReceive(Context c, Intent i) {
                    try {
                        WeatherWidgetProvider.redrawAll(c);   // roll hourly columns forward
                        if (WeatherData.isStale(c)) WeatherWidgetProvider.refreshAsync(c);
                    } catch (Throwable ignored) {}
                }
            }, f);
            registered = true;
        } catch (Throwable ignored) {}
    }
}
