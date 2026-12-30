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
            if (v == 1 && !DeviceLocation.hasPermission(this)) {
                requestPermissions(new String[]{android.Manifest.permission.ACCESS_FINE_LOCATION, android.Manifest.permission.ACCESS_COARSE_LOCATION}, 11);
            }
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

        Updates.bindSettings(this, col);

        MaterialButton privacy = new MaterialButton(this, null, com.google.android.material.R.attr.materialButtonOutlinedStyle);
        privacy.setText("Privacy policy");
        privacy.setAllCaps(false);
        privacy.setOnClickListener(v -> Links.open(this, Links.PRIVACY));
        LinearLayout.LayoutParams plp = new LinearLayout.LayoutParams(-1, -2);
        plp.topMargin = dp(14);
        col.addView(privacy, plp);

        TextView note = new TextView(this);
        note.setText("Version 1.4.0, by Chena Web Works and AI Solutions (chenawebworks.com). Data from the National Weather Service and other public sources listed on akadventure.net/fairbanks-weather/. Location is optional and stays on this phone: it is used only if you choose device location or tap Near me on the station map. Widgets open this app. After installing over 1.0.0, add the small, medium or large widget again if one still says it couldn’t be added.");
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

    void setUpdateViews(TextView status, MaterialButton action) {
        updateViews = new Object[]{status, action};
    }

    Object[] updateViews() { return updateViews; }

    @Override protected void onResume() {
        super.onResume();
        Updates.refreshSettings(this);
    }
}
