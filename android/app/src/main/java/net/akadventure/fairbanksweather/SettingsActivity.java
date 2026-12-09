package net.akadventure.fairbanksweather;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import androidx.appcompat.app.AppCompatActivity;
import com.google.android.material.appbar.MaterialToolbar;
import com.google.android.material.button.MaterialButton;
import com.google.android.material.button.MaterialButtonToggleGroup;
import com.google.android.material.materialswitch.MaterialSwitch;

public class SettingsActivity extends AppCompatActivity {
    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(0xFF0A1016);
        MaterialToolbar bar = new MaterialToolbar(this);
        bar.setTitle("Settings");
        bar.setNavigationIcon(android.R.drawable.ic_menu_revert);
        bar.setNavigationOnClickListener(v -> finish());
        bar.setTitleTextColor(0xFFF2F8FB);
        root.addView(bar, new LinearLayout.LayoutParams(-1, -2));
        ScrollView sc = new ScrollView(this);
        LinearLayout col = new LinearLayout(this);
        col.setOrientation(LinearLayout.VERTICAL);
        col.setPadding(dp(20), dp(12), dp(20), dp(32));
        sc.addView(col);
        root.addView(sc, new LinearLayout.LayoutParams(-1, 0, 1));

        label(col, "Temperature units");
        MaterialButtonToggleGroup units = new MaterialButtonToggleGroup(this);
        units.setSingleSelection(true);
        MaterialButton f = toggle(units, "°F"); MaterialButton c = toggle(units, "°C");
        col.addView(units);
        if (Prefs.celsius(this)) c.setChecked(true); else f.setChecked(true);
        units.addOnButtonCheckedListener((g, id, checked) -> {
            if (!checked) return;
            Prefs.p(this).edit().putBoolean("celsius", id == c.getId()).apply();
        });

        label(col, "Refresh interval");
        MaterialButtonToggleGroup iv = new MaterialButtonToggleGroup(this);
        iv.setSingleSelection(true);
        MaterialButton m15 = toggle(iv, "15 min"); MaterialButton m30 = toggle(iv, "30 min"); MaterialButton m60 = toggle(iv, "60 min");
        col.addView(iv);
        int cur = Prefs.refreshMin(this);
        (cur==15?m15:cur==60?m60:m30).setChecked(true);
        iv.addOnButtonCheckedListener((g, id, checked) -> {
            if (!checked) return;
            int v = id==m15.getId()?15:id==m60.getId()?60:30;
            Prefs.p(this).edit().putInt("refresh_min", v).apply();
        });

        label(col, "Location");
        MaterialButtonToggleGroup loc = new MaterialButtonToggleGroup(this);
        loc.setSingleSelection(true);
        loc.setOrientation(MaterialButtonToggleGroup.VERTICAL);
        MaterialButton lf = toggle(loc, "Fairbanks (default)");
        MaterialButton ld = toggle(loc, "Use device location");
        MaterialButton ls = toggle(loc, "Chosen station");
        col.addView(loc);
        int mode = Prefs.locationMode(this);
        (mode==1?ld:mode==2?ls:lf).setChecked(true);
        loc.addOnButtonCheckedListener((g, id, checked) -> {
            if (!checked) return;
            int v = id==ld.getId()?1:id==ls.getId()?2:0;
            Prefs.p(this).edit().putInt("loc_mode", v).apply();
        });
        MaterialButton pick = new MaterialButton(this);
        pick.setText("Choose a station or community");
        pick.setOnClickListener(v -> startActivity(new android.content.Intent(this, StationActivity.class)));
        col.addView(pick);

        MaterialSwitch dark = new MaterialSwitch(this);
        dark.setText("Dark widget theme");
        dark.setChecked(Prefs.darkWidget(this));
        dark.setTextColor(0xFFF2F8FB);
        dark.setOnCheckedChangeListener((b1, on) -> Prefs.p(this).edit().putBoolean("widget_dark", on).apply());
        col.addView(dark);

        MaterialSwitch avOn = new MaterialSwitch(this);
        avOn.setText("Show aviation section (PAFA weather, airport search, flight plan)");
        avOn.setChecked(Prefs.p(this).getBoolean("show_aviation", true));
        avOn.setTextColor(0xFFF2F8FB);
        avOn.setOnCheckedChangeListener((b2, on) -> Prefs.p(this).edit().putBoolean("show_aviation", on).apply());
        LinearLayout.LayoutParams avlp = new LinearLayout.LayoutParams(-1, -2);
        avlp.topMargin = dp(14);
        col.addView(avOn, avlp);

        // ---- App updates (v1.3.11) ----
        label(col, "App updates");
        final TextView updStatus = new TextView(this);
        updStatus.setTextColor(0xFFB9D3DF);
        updStatus.setTextSize(14);
        col.addView(updStatus);
        final MaterialButton updBtn = new MaterialButton(this);
        updBtn.setText("Update now");
        updBtn.setAllCaps(false);
        updBtn.setVisibility(android.view.View.GONE);
        updBtn.setOnClickListener(v -> {
            Intent i = new Intent(this, UpdateActivity.class);
            i.putExtra(UpdateActivity.EXTRA_AUTO_START, true);
            startActivity(i);
        });
        col.addView(updBtn);
        MaterialButton chk = new MaterialButton(this, null, com.google.android.material.R.attr.materialButtonOutlinedStyle);
        chk.setText("Check for updates");
        chk.setAllCaps(false);
        chk.setOnClickListener(v -> startActivity(new Intent(this, UpdateActivity.class)));
        col.addView(chk);
        MaterialButton rel = new MaterialButton(this, null, com.google.android.material.R.attr.materialButtonOutlinedStyle);
        rel.setText("All releases on GitHub");
        rel.setAllCaps(false);
        rel.setOnClickListener(v -> UpdateChecker.openUrl(this, UpdateChecker.RELEASES_URL));
        col.addView(rel);
        updateViews = new Object[]{updStatus, updBtn};
        showUpdateStatus();

        TextView note = new TextView(this);
        note.setText("Version 1.3.11, by Chena Web Works (chenawebworks.com). Data from the National Weather Service and other public sources listed on akadventure.net/fairbanks-weather/. Widgets open this app. After installing over 1.0.0, add the small, medium or large widget again if one still says it couldn’t be added.");
        note.setTextColor(0xFFB9D3DF);
        note.setPadding(0, dp(16), 0, 0);
        col.addView(note);
        TextView by = new TextView(this);
        by.setText("by Chena Web Works");
        by.setTextColor(0xFF8AA8B5);
        by.setPadding(0, dp(10), 0, 0);
        by.setOnClickListener(v -> {
            try { startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse("https://chenawebworks.com"))); }
            catch (Exception ignored) {}
        });
        col.addView(by);
        setContentView(root);
        SysBars.attach(this, root);
    }
    private void label(LinearLayout col, String t) {
        TextView v = new TextView(this);
        v.setText(t);
        v.setTextColor(0xFF5CCFE6);
        v.setPadding(0, dp(16), 0, dp(6));
        col.addView(v);
    }
    private MaterialButton toggle(MaterialButtonToggleGroup g, String t) {
        MaterialButton b = new MaterialButton(g.getContext(), null, com.google.android.material.R.attr.materialButtonOutlinedStyle);
        b.setText(t);
        g.addView(b);
        return b;
    }
    private int dp(int d){ return Math.round(d * getResources().getDisplayMetrics().density); }

    Object[] updateViews;

    @Override protected void onResume() {
        super.onResume();
        showUpdateStatus();
    }

    /** Shows the installed version and whether a newer one is known; refreshes the manifest every time Settings opens. */
    void showUpdateStatus() {
        if (updateViews == null) return;
        final TextView st = (TextView) updateViews[0];
        final MaterialButton btn = (MaterialButton) updateViews[1];
        String me = UpdateChecker.installedName(this);
        UpdateChecker.Info known = UpdateChecker.cached(this);
        if (UpdateChecker.available(this, known)) {
            st.setText("Installed: v" + me + "\nUpdate available: v" + known.versionName);
            st.setTextColor(0xFF7FE0A8);
            btn.setText("Update now: v" + known.versionName);
            btn.setVisibility(android.view.View.VISIBLE);
        } else {
            st.setText("Installed: v" + me + (known != null ? "\nUp to date." : ""));
            st.setTextColor(0xFFB9D3DF);
            btn.setVisibility(android.view.View.GONE);
        }
        new Thread(() -> {
            try {
                UpdateChecker.Info i = UpdateChecker.checkNow(getApplicationContext());
                runOnUiThread(() -> {
                    if (UpdateChecker.available(this, i)) {
                        st.setText("Installed: v" + me + "\nUpdate available: v" + i.versionName);
                        st.setTextColor(0xFF7FE0A8);
                        btn.setText("Update now: v" + i.versionName);
                        btn.setVisibility(android.view.View.VISIBLE);
                    } else {
                        st.setText("Installed: v" + me + "\nUp to date. Latest is v" + i.versionName + ".");
                        st.setTextColor(0xFFB9D3DF);
                        btn.setVisibility(android.view.View.GONE);
                    }
                });
            } catch (Exception e) {
                runOnUiThread(() -> { if (known == null) st.setText("Installed: v" + me + "\nCould not check for updates right now."); });
            }
        }).start();
    }
}
