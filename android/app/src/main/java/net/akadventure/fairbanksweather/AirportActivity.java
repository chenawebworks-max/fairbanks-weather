package net.akadventure.fairbanksweather;

import android.annotation.SuppressLint;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.LinearLayout;
import androidx.appcompat.app.AppCompatActivity;
import com.google.android.material.appbar.MaterialToolbar;

/** Airport weather search and flight plan (v1.3.9): shows the same page as the web app (akadventure.net/fairbanks-weather/av/). */
public class AirportActivity extends AppCompatActivity {
    static final String AV_URL = "https://akadventure.net/fairbanks-weather/av/";
    static final String EXTRA_ID = "id";
    static final String EXTRA_PLAN = "plan";
    WebView web;

    @SuppressLint("SetJavaScriptEnabled")
    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(0xFF0A1016);
        MaterialToolbar bar = new MaterialToolbar(this);
        boolean plan = getIntent().getBooleanExtra(EXTRA_PLAN, false);
        bar.setTitle(plan ? "Flight plan" : "Airport weather");
        bar.setNavigationIcon(android.R.drawable.ic_menu_revert);
        bar.setNavigationOnClickListener(v -> finish());
        bar.setTitleTextColor(0xFFF2F8FB);
        root.addView(bar, new LinearLayout.LayoutParams(-1, -2));
        web = new WebView(this);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);   // keeps recent searches and the last cruise speed
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        web.setBackgroundColor(0xFF0A1016);
        web.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                Uri u = r.getUrl();
                String host = u.getHost() == null ? "" : u.getHost();
                if (host.equals("akadventure.net") && u.getPath() != null && u.getPath().startsWith("/fairbanks-weather/av")) return false;
                try { startActivity(new Intent(Intent.ACTION_VIEW, u)); } catch (Exception e) { }
                return true;   // sources, FAA, 1800wxbrief and other links open in the browser
            }
        });
        root.addView(web, new LinearLayout.LayoutParams(-1, -1));
        setContentView(root);
        SysBars.attach(this, root);
        String unit = Prefs.celsius(this) ? "C" : "F";
        String id = getIntent().getStringExtra(EXTRA_ID);
        StringBuilder url = new StringBuilder(AV_URL).append("?unit=").append(unit);
        if (plan) url.append("&tab=plan&from=PAFA&go=0");
        else if (id != null && !id.trim().isEmpty()) url.append("&id=").append(Uri.encode(id.trim()));
        web.loadUrl(url.toString());
    }

    @Override public void onBackPressed() {
        if (web != null && web.canGoBack()) web.goBack(); else super.onBackPressed();
    }
}
