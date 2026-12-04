package net.akadventure.fairbanksweather;
import android.content.Context;
import android.content.SharedPreferences;
public class Prefs {
    public static SharedPreferences p(Context c){ return c.getSharedPreferences("settings", Context.MODE_PRIVATE); }
    public static boolean celsius(Context c){ return p(c).getBoolean("celsius", false); }
    public static int refreshMin(Context c){ return p(c).getInt("refresh_min", 30); }
    /** 0 = Fairbanks default, 1 = device location, 2 = chosen station */
    public static int locationMode(Context c){ return p(c).getInt("loc_mode", 0); }
    public static boolean darkWidget(Context c){ return p(c).getBoolean("widget_dark", true); }
    public static String stationId(Context c){ return p(c).getString("station_id", "PAFA"); }
    public static String stationName(Context c){ return p(c).getString("station_name", "Fairbanks Intl Airport"); }
}
