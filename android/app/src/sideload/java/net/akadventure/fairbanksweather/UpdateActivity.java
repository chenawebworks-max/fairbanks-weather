package net.akadventure.fairbanksweather;

import android.app.AlertDialog;
import android.content.Intent;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.View;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.ScrollView;
import android.widget.TextView;
import androidx.appcompat.app.AppCompatActivity;
import com.google.android.material.appbar.MaterialToolbar;
import com.google.android.material.button.MaterialButton;

import java.io.File;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;

/** Update screen (v1.3.11): checks the version manifest, and downloads + verifies + installs only when the user taps. */
public class UpdateActivity extends AppCompatActivity {
    public static final String EXTRA_AUTO_START = "start";   // true: begin the download right away (user tapped "Update now")
    static final int REQ_UNKNOWN_SOURCES = 71;

    final Handler ui = new Handler(Looper.getMainLooper());
    TextView status, changelog, current;
    MaterialButton action, check, github, page;
    ProgressBar bar;
    UpdateChecker.Info info;
    File verified;
    volatile boolean busy;
    boolean pendingInstall;   // we sent the user to "install unknown apps" settings; retry when they come back

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(0xFF0A1016);
        MaterialToolbar bar0 = new MaterialToolbar(this);
        bar0.setTitle("App updates");
        bar0.setNavigationIcon(android.R.drawable.ic_menu_revert);
        bar0.setNavigationOnClickListener(v -> finish());
        bar0.setTitleTextColor(0xFFF2F8FB);
        root.addView(bar0, new LinearLayout.LayoutParams(-1, -2));
        ScrollView sc = new ScrollView(this);
        LinearLayout col = new LinearLayout(this);
        col.setOrientation(LinearLayout.VERTICAL);
        col.setPadding(dp(20), dp(12), dp(20), dp(32));
        sc.addView(col);
        root.addView(sc, new LinearLayout.LayoutParams(-1, 0, 1));

        current = text("", 15, 0xFFF2F8FB); col.addView(current);
        status = text("Checking for updates…", 15, 0xFFB9D3DF); status.setPadding(0, dp(8), 0, 0); col.addView(status);
        bar = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        bar.setMax(100); bar.setVisibility(View.GONE);
        LinearLayout.LayoutParams bl = new LinearLayout.LayoutParams(-1, dp(10)); bl.topMargin = dp(12);
        col.addView(bar, bl);
        changelog = text("", 14, 0xFFD8E8F2); changelog.setPadding(0, dp(12), 0, 0); col.addView(changelog);

        action = new MaterialButton(this); action.setText("Update now"); action.setAllCaps(false); action.setVisibility(View.GONE);
        action.setOnClickListener(v -> onAction());
        col.addView(action, mp());
        check = new MaterialButton(this, null, com.google.android.material.R.attr.materialButtonOutlinedStyle);
        check.setText("Check for updates"); check.setAllCaps(false);
        check.setOnClickListener(v -> checkNow());
        col.addView(check, mp());
        github = new MaterialButton(this, null, com.google.android.material.R.attr.materialButtonOutlinedStyle);
        github.setText("All releases on GitHub"); github.setAllCaps(false);
        github.setOnClickListener(v -> UpdateChecker.openUrl(this, UpdateChecker.RELEASES_URL));
        col.addView(github, mp());
        page = new MaterialButton(this, null, com.google.android.material.R.attr.materialButtonOutlinedStyle);
        page.setText("Open the download page in the browser"); page.setAllCaps(false); page.setVisibility(View.GONE);
        page.setOnClickListener(v -> UpdateChecker.openUrl(this, "https://github.com/chenawebworks-max/fairbanks-weather/releases/latest"));
        col.addView(page, mp());
        TextView note = text("Updates are downloaded from akadventure.net and checked against the published SHA-256 checksum and this app's signing certificate. Nothing is installed until you tap Update and then confirm on the Android installer screen.", 12, 0xFF8AA8B5);
        note.setPadding(0, dp(14), 0, 0); col.addView(note);
        setContentView(root);
        SysBars.attach(this, root);

        info = UpdateChecker.cached(this);
        render();
        checkNow();
        if (getIntent().getBooleanExtra(EXTRA_AUTO_START, false)) ui.postDelayed(() -> { if (UpdateChecker.available(this, info)) onAction(); }, 300);
    }

    LinearLayout.LayoutParams mp() { LinearLayout.LayoutParams l = new LinearLayout.LayoutParams(-1, -2); l.topMargin = dp(10); return l; }
    TextView text(String s, int sp, int color) { TextView t = new TextView(this); t.setText(s); t.setTextSize(sp); t.setTextColor(color); return t; }
    int dp(int d) { return Math.round(d * getResources().getDisplayMetrics().density); }

    void checkNow() {
        if (busy) return;
        status.setText("Checking for updates…");
        new Thread(() -> {
            try {
                UpdateChecker.Info i = UpdateChecker.checkNow(getApplicationContext());
                ui.post(() -> { info = i; render(); });
            } catch (Exception e) {
                ui.post(() -> {
                    status.setText("Could not check for updates: " + (e.getMessage() == null ? "no connection" : e.getMessage()) + ". Try again later, or use the GitHub releases page.");
                    page.setVisibility(View.VISIBLE);
                });
            }
        }).start();
    }

    String when(long t) {
        if (t <= 0) return "never";
        SimpleDateFormat f = new SimpleDateFormat("MMM d, h:mm a", Locale.US);
        f.setTimeZone(java.util.TimeZone.getTimeZone("America/Anchorage"));
        return f.format(new Date(t)) + " AKST";
    }

    void render() {
        current.setText("Installed version: " + UpdateChecker.installedName(this));
        if (busy) return;
        if (info == null) { return; }
        String checked = "\nLast checked: " + when(UpdateChecker.lastChecked(this));
        if (UpdateChecker.available(this, info)) {
            status.setText("Update available: v" + info.versionName + checked);
            status.setTextColor(0xFF7FE0A8);
            changelog.setText(info.changelog.isEmpty() ? "" : "What's new in v" + info.versionName + ":\n" + info.changelogText());
            action.setVisibility(View.VISIBLE);
            action.setText(verified != null ? "Install update" : "Update now");
        } else {
            status.setText("You're up to date." + checked);
            status.setTextColor(0xFFB9D3DF);
            changelog.setText("");
            action.setVisibility(View.GONE);
        }
    }

    void onAction() {
        if (busy || info == null) return;
        if (verified != null) { install(); return; }
        busy = true;
        action.setEnabled(false); check.setEnabled(false);
        bar.setVisibility(View.VISIBLE); bar.setIndeterminate(true);
        status.setText("Downloading v" + info.versionName + "…");
        final UpdateChecker.Info target = info;
        new Thread(() -> {
            try {
                File f = UpdateChecker.downloadAndVerify(getApplicationContext(), target, (got, total) -> ui.post(() -> {
                    if (total > 0) { bar.setIndeterminate(false); bar.setProgress((int) (got * 100 / total)); status.setText("Downloading v" + target.versionName + "… " + (got * 100 / total) + "%"); }
                    else status.setText("Downloading v" + target.versionName + "… " + (got / 1024) + " KB");
                }));
                ui.post(() -> {
                    busy = false; verified = f;
                    bar.setVisibility(View.GONE);
                    action.setEnabled(true); check.setEnabled(true);
                    status.setText("Downloaded and verified v" + target.versionName + ".");
                    action.setText("Install update");
                    install();
                });
            } catch (Exception e) {
                ui.post(() -> {
                    busy = false;
                    bar.setVisibility(View.GONE);
                    action.setEnabled(true); check.setEnabled(true);
                    status.setText("Update not downloaded: " + (e.getMessage() == null ? "download failed" : e.getMessage()));
                    page.setVisibility(View.VISIBLE);
                });
            }
        }).start();
    }

    void install() {
        if (verified == null) return;
        if (!UpdateChecker.canInstall(this)) {
            new AlertDialog.Builder(this)
                    .setTitle("Allow installs from this app")
                    .setMessage("Android needs your permission for Fairbanks Weather to install updates. On the next screen turn on \"Allow from this source\", then come back here.")
                    .setPositiveButton("Open settings", (d, w) -> { pendingInstall = true; UpdateChecker.openUnknownSourcesSettings(this); })
                    .setNegativeButton("Use the browser instead", (d, w) -> UpdateChecker.openUrl(this, "https://github.com/chenawebworks-max/fairbanks-weather/releases/latest"))
                    .show();
            return;
        }
        if (!UpdateChecker.launchInstaller(this, verified)) {
            status.setText("Could not open the installer. You can download the update from the release page instead.");
            page.setVisibility(View.VISIBLE);
        }
    }

    @Override protected void onResume() {
        super.onResume();
        if (pendingInstall && verified != null && UpdateChecker.canInstall(this)) {
            pendingInstall = false;
            install();
        }
    }
}
