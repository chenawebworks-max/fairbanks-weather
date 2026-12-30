package net.akadventure.fairbanksweather;

import android.content.Context;
import android.content.Intent;
import android.net.Uri;

final class Links {
    static final String SITE = "https://akadventure.net/fairbanks-weather/";
    static final String PRIVACY = "https://akadventure.net/fairbanks-weather/privacy/";
    static final String RELEASES = "https://github.com/chenawebworks-max/fairbanks-weather/releases";
    static final String PLAY_STORE = "https://play.google.com/store/apps/details?id=net.akadventure.fairbanksweather";

    private Links() {}

    static void open(Context c, String url) {
        try { c.startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)); }
        catch (Exception ignored) { }
    }
}
