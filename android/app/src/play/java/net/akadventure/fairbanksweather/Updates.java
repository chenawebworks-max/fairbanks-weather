package net.akadventure.fairbanksweather;

import android.app.Activity;
import android.content.Context;
import android.content.pm.PackageInfo;
import android.view.View;
import android.widget.LinearLayout;
import android.widget.TextView;
import androidx.activity.result.ActivityResultLauncher;
import androidx.activity.result.IntentSenderRequest;
import androidx.activity.result.contract.ActivityResultContracts;
import androidx.appcompat.app.AppCompatActivity;
import com.google.android.material.button.MaterialButton;
import com.google.android.material.snackbar.Snackbar;
import com.google.android.play.core.appupdate.AppUpdateInfo;
import com.google.android.play.core.appupdate.AppUpdateManager;
import com.google.android.play.core.appupdate.AppUpdateManagerFactory;
import com.google.android.play.core.appupdate.AppUpdateOptions;
import com.google.android.play.core.install.InstallStateUpdatedListener;
import com.google.android.play.core.install.model.AppUpdateType;
import com.google.android.play.core.install.model.InstallStatus;
import com.google.android.play.core.install.model.UpdateAvailability;

/**
 * Play channel: check for updates on every app start with the Play In-App Updates API.
 * Flexible by default; immediate when Play marks the update high priority (4 or 5).
 * Failures (offline, sideloaded install, emulator without Play) are ignored.
 */
public final class Updates {
    private static AppUpdateManager manager;
    private static ActivityResultLauncher<IntentSenderRequest> launcher;
    private static InstallStateUpdatedListener listener;
    private static boolean flowStarted;

    private Updates() {}

    public static void attach(Activity a) {
        if (!(a instanceof AppCompatActivity)) return;
        AppCompatActivity act = (AppCompatActivity) a;
        try {
            manager = AppUpdateManagerFactory.create(act.getApplicationContext());
            launcher = act.registerForActivityResult(new ActivityResultContracts.StartIntentSenderForResult(), result -> { });
            listener = state -> {
                if (state.installStatus() == InstallStatus.DOWNLOADED) promptRestart(act);
            };
            manager.registerListener(listener);
        } catch (Throwable ignored) { }
    }

    public static void onAppStart(Activity a) {
        check(a, false);
    }

    public static void onResume(Activity a) {
        check(a, false);
    }

    public static String installedName(Context c) {
        try { return c.getPackageManager().getPackageInfo(c.getPackageName(), 0).versionName; }
        catch (Exception e) { return ""; }
    }

    public static View banner(MainActivity a) { return null; }

    public static void bindSettings(SettingsActivity a, LinearLayout col) {
        label(a, col, "App updates");
        final TextView updStatus = new TextView(a);
        updStatus.setTextColor(0xFFB9D3DF);
        updStatus.setTextSize(14);
        updStatus.setText("Installed: v" + installedName(a) + "\nUpdates come from Google Play.");
        col.addView(updStatus);
        MaterialButton chk = new MaterialButton(a, null, com.google.android.material.R.attr.materialButtonOutlinedStyle);
        chk.setText("Check for updates");
        chk.setAllCaps(false);
        chk.setOnClickListener(v -> {
            updStatus.setText("Installed: v" + installedName(a) + "\nChecking Google Play…");
            check(a, true);
            updStatus.postDelayed(() -> updStatus.setText("Installed: v" + installedName(a) + "\nIf an update is available, Google Play will offer it."), 1200);
        });
        col.addView(chk);
        MaterialButton store = new MaterialButton(a, null, com.google.android.material.R.attr.materialButtonOutlinedStyle);
        store.setText("Open in Google Play");
        store.setAllCaps(false);
        store.setOnClickListener(v -> Links.open(a, Links.PLAY_STORE));
        col.addView(store);
        a.setUpdateViews(updStatus, chk);
    }

    public static void refreshSettings(SettingsActivity a) { }

    public static void openAboutReleases(Activity a) {
        Links.open(a, Links.PLAY_STORE);
    }

    static String versionLabel(Context c) {
        try {
            PackageInfo pi = c.getPackageManager().getPackageInfo(c.getPackageName(), 0);
            return pi.versionName;
        } catch (Exception e) { return ""; }
    }

    private static void check(Activity a, boolean userRequested) {
        if (manager == null) {
            try { manager = AppUpdateManagerFactory.create(a.getApplicationContext()); }
            catch (Throwable t) { return; }
        }
        try {
            manager.getAppUpdateInfo()
                    .addOnSuccessListener(info -> handle(a, info, userRequested))
                    .addOnFailureListener(e -> { });
        } catch (Throwable ignored) { }
    }

    private static void handle(Activity a, AppUpdateInfo info, boolean userRequested) {
        try {
            if (info.updateAvailability() == UpdateAvailability.DEVELOPER_TRIGGERED_UPDATE_IN_PROGRESS
                    && info.isUpdateTypeAllowed(AppUpdateType.IMMEDIATE)) {
                start(a, info, AppUpdateType.IMMEDIATE);
                return;
            }
            if (info.installStatus() == InstallStatus.DOWNLOADED) {
                promptRestart(a);
                return;
            }
            if (info.updateAvailability() != UpdateAvailability.UPDATE_AVAILABLE) return;
            boolean immediate = PlayUpdatePolicy.useImmediate(info.updatePriority());
            if (immediate && info.isUpdateTypeAllowed(AppUpdateType.IMMEDIATE)) {
                start(a, info, AppUpdateType.IMMEDIATE);
            } else if (info.isUpdateTypeAllowed(AppUpdateType.FLEXIBLE)) {
                if (!flowStarted || userRequested) start(a, info, AppUpdateType.FLEXIBLE);
            } else if (info.isUpdateTypeAllowed(AppUpdateType.IMMEDIATE)) {
                start(a, info, AppUpdateType.IMMEDIATE);
            }
        } catch (Throwable ignored) { }
    }

    private static void start(Activity a, AppUpdateInfo info, int type) {
        if (launcher == null) return;
        try {
            flowStarted = true;
            manager.startUpdateFlowForResult(info, launcher, AppUpdateOptions.newBuilder(type).build());
        } catch (RuntimeException ignored) { }
    }

    private static void promptRestart(Activity a) {
        try {
            View root = a.findViewById(android.R.id.content);
            if (root == null) return;
            Snackbar bar = Snackbar.make(root, "An update has been downloaded.", Snackbar.LENGTH_INDEFINITE);
            bar.setAction("Restart", v -> {
                try { manager.completeUpdate(); } catch (Throwable ignored) { }
            });
            bar.show();
        } catch (Throwable ignored) { }
    }

    private static void label(SettingsActivity a, LinearLayout col, String t) {
        TextView v = new TextView(a);
        v.setText(t);
        v.setTextColor(0xFF5CCFE6);
        v.setPadding(0, dp(a, 16), 0, dp(a, 6));
        col.addView(v);
    }

    private static int dp(Context c, int d) {
        return Math.round(d * c.getResources().getDisplayMetrics().density);
    }
}
