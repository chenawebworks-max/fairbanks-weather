package net.akadventure.fairbanksweather;

import android.Manifest;
import android.content.Context;
import android.content.pm.PackageManager;
import android.location.Location;
import android.location.LocationManager;
import androidx.core.content.ContextCompat;
import org.json.JSONArray;
import org.json.JSONObject;

/**
 * Optional on-device location. Used only when the user chooses "Use device location"
 * or taps Near me on the station map. Coordinates stay on the phone and are not sent
 * to Chena Web Works servers.
 */
public final class DeviceLocation {
    private DeviceLocation() {}

    public static boolean hasPermission(Context c) {
        return ContextCompat.checkSelfPermission(c, Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED
                || ContextCompat.checkSelfPermission(c, Manifest.permission.ACCESS_COARSE_LOCATION) == PackageManager.PERMISSION_GRANTED;
    }

    public static Location lastKnown(Context c) {
        if (!hasPermission(c)) return null;
        try {
            LocationManager lm = (LocationManager) c.getSystemService(Context.LOCATION_SERVICE);
            if (lm == null) return null;
            Location best = null;
            for (String provider : new String[]{LocationManager.GPS_PROVIDER, LocationManager.NETWORK_PROVIDER, LocationManager.PASSIVE_PROVIDER}) {
                try {
                    Location loc = lm.getLastKnownLocation(provider);
                    if (loc == null) continue;
                    if (best == null || loc.getTime() > best.getTime()) best = loc;
                } catch (SecurityException ignored) { }
            }
            return best;
        } catch (Throwable t) {
            return null;
        }
    }

    /** Nearest official station in cached data.json, or null. */
    public static JSONObject nearestStation(Context c, Location loc) {
        if (loc == null) return null;
        try {
            String raw = c.getSharedPreferences(WeatherData.PREFS, Context.MODE_PRIVATE).getString("json", null);
            if (raw == null) return null;
            JSONArray stations = new JSONObject(raw).optJSONArray("stations");
            if (stations == null) return null;
            JSONObject best = null;
            double bestM = Double.POSITIVE_INFINITY;
            for (int i = 0; i < stations.length(); i++) {
                JSONObject s = stations.optJSONObject(i);
                if (s == null || !s.has("lat") || !s.has("lon")) continue;
                float[] out = new float[1];
                Location.distanceBetween(loc.getLatitude(), loc.getLongitude(), s.getDouble("lat"), s.getDouble("lon"), out);
                if (out[0] < bestM) { bestM = out[0]; best = s; }
            }
            return best;
        } catch (Exception e) {
            return null;
        }
    }
}
