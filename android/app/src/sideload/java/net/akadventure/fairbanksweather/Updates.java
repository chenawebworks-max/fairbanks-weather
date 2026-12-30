package net.akadventure.fairbanksweather;

import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageInfo;
import android.view.View;
import android.widget.LinearLayout;
import android.widget.TextView;
import com.google.android.material.button.MaterialButton;

/** Sideload channel: GitHub / akadventure.net APK updates. */
public final class Updates {
    private Updates() {}

    public static void attach(Activity a) { }

    public static void onAppStart(Activity a) {
        UpdateChecker.maybeCheckDaily(a);
    }

    public static void onResume(Activity a) {
        UpdateChecker.maybeCheckDaily(a);
    }

    public static String installedName(Context c) {
        return UpdateChecker.installedName(c);
    }

    public static View banner(MainActivity a) {
        final UpdateChecker.Info i = UpdateChecker.cached(a);
        if (!UpdateChecker.available(a, i) || UpdateChecker.dismissed(a, i)) return null;
        LinearLayout b = new LinearLayout(a);
        b.setOrientation(LinearLayout.HORIZONTAL);
        b.setGravity(android.view.Gravity.CENTER_VERTICAL);
        android.graphics.drawable.GradientDrawable bg = new android.graphics.drawable.GradientDrawable();
        bg.setColor(0xFF123A24); bg.setCornerRadius(dp(a, 12)); bg.setStroke(dp(a, 1), 0xFF2F6B49);
        b.setBackground(bg);
        b.setPadding(dp(a, 12), dp(a, 6), dp(a, 6), dp(a, 6));
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
        lp.topMargin = dp(a, 4); lp.bottomMargin = dp(a, 8);
        b.setLayoutParams(lp);
        TextView t = new TextView(a);
        t.setText("Update available: v" + i.versionName);
        t.setTextSize(14);
        t.setTextColor(0xFFC9F0D8);
        t.setLayoutParams(new LinearLayout.LayoutParams(0, -2, 1));
        b.addView(t);
        android.widget.Button go = new android.widget.Button(a);
        go.setText("View"); go.setAllCaps(false);
        go.setOnClickListener(v -> a.startActivity(new Intent(a, UpdateActivity.class)));
        b.addView(go);
        android.widget.Button x = new android.widget.Button(a);
        x.setText("\u2715"); x.setAllCaps(false); x.setContentDescription("Dismiss update notice");
        x.setOnClickListener(v -> { UpdateChecker.dismiss(a, i); a.renderFromCachePublic(); });
        b.addView(x);
        return b;
    }

    public static void bindSettings(SettingsActivity a, LinearLayout col) {
        label(a, col, "App updates");
        final TextView updStatus = new TextView(a);
        updStatus.setTextColor(0xFFB9D3DF);
        updStatus.setTextSize(14);
        col.addView(updStatus);
        final MaterialButton updBtn = new MaterialButton(a);
        updBtn.setText("Update now");
        updBtn.setAllCaps(false);
        updBtn.setVisibility(View.GONE);
        updBtn.setOnClickListener(v -> {
            Intent i = new Intent(a, UpdateActivity.class);
            i.putExtra(UpdateActivity.EXTRA_AUTO_START, true);
            a.startActivity(i);
        });
        col.addView(updBtn);
        MaterialButton chk = new MaterialButton(a, null, com.google.android.material.R.attr.materialButtonOutlinedStyle);
        chk.setText("Check for updates");
        chk.setAllCaps(false);
        chk.setOnClickListener(v -> a.startActivity(new Intent(a, UpdateActivity.class)));
        col.addView(chk);
        MaterialButton rel = new MaterialButton(a, null, com.google.android.material.R.attr.materialButtonOutlinedStyle);
        rel.setText("All releases on GitHub");
        rel.setAllCaps(false);
        rel.setOnClickListener(v -> Links.open(a, Links.RELEASES));
        col.addView(rel);
        a.setUpdateViews(updStatus, updBtn);
        refreshSettings(a);
    }

    public static void refreshSettings(SettingsActivity a) {
        Object[] views = a.updateViews();
        if (views == null) return;
        final TextView st = (TextView) views[0];
        final MaterialButton btn = (MaterialButton) views[1];
        String me = UpdateChecker.installedName(a);
        UpdateChecker.Info known = UpdateChecker.cached(a);
        if (UpdateChecker.available(a, known)) {
            st.setText("Installed: v" + me + "\nUpdate available: v" + known.versionName);
            st.setTextColor(0xFF7FE0A8);
            btn.setText("Update now: v" + known.versionName);
            btn.setVisibility(View.VISIBLE);
        } else {
            st.setText("Installed: v" + me + (known != null ? "\nUp to date." : ""));
            st.setTextColor(0xFFB9D3DF);
            btn.setVisibility(View.GONE);
        }
        new Thread(() -> {
            try {
                UpdateChecker.Info i = UpdateChecker.checkNow(a.getApplicationContext());
                a.runOnUiThread(() -> {
                    if (UpdateChecker.available(a, i)) {
                        st.setText("Installed: v" + me + "\nUpdate available: v" + i.versionName);
                        st.setTextColor(0xFF7FE0A8);
                        btn.setText("Update now: v" + i.versionName);
                        btn.setVisibility(View.VISIBLE);
                    } else {
                        st.setText("Installed: v" + me + "\nUp to date. Latest is v" + i.versionName + ".");
                        st.setTextColor(0xFFB9D3DF);
                        btn.setVisibility(View.GONE);
                    }
                });
            } catch (Exception e) {
                a.runOnUiThread(() -> { if (known == null) st.setText("Installed: v" + me + "\nCould not check for updates right now."); });
            }
        }).start();
    }

    public static void openAboutReleases(Activity a) {
        Links.open(a, Links.RELEASES);
    }

    static String versionLabel(Context c) {
        try {
            PackageInfo pi = c.getPackageManager().getPackageInfo(c.getPackageName(), 0);
            return pi.versionName;
        } catch (Exception e) { return ""; }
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
