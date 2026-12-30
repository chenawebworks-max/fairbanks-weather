package net.akadventure.fairbanksweather;

import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageInfo;
import android.net.Uri;
import android.os.Build;
import android.provider.Settings;

import androidx.core.content.FileProvider;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/** Self-update for the sideloaded app (v1.3.11).
 *  Reads https://akadventure.net/apps/latest.json and compares versionCode with the installed build.
 *  Downloads only when the user taps "Update now"; the APK is checked (SHA-256 + same signing certificate)
 *  before the Android installer is opened. Nothing is installed without the user's tap and the system prompt. */
public final class UpdateChecker {
    public static final String MANIFEST_URL = "https://akadventure.net/apps/latest.json";
    public static final String RELEASES_URL = "https://github.com/chenawebworks-max/fairbanks-weather/releases";
    static final String PREFS = "fbxw_update";
    static final long DAY_MS = 24L * 3600 * 1000;
    static final long MAX_APK_BYTES = 150L * 1024 * 1024;
    private static final String APK_HOST = "akadventure.net";

    public static final class Info {
        public int versionCode;
        public String versionName = "", apkUrl = "", sha256 = "", released = "";
        public long sizeBytes;
        public List<String> changelog = new ArrayList<>();

        public String changelogText() {
            StringBuilder sb = new StringBuilder();
            for (String s : changelog) sb.append("\u2022 ").append(s).append("\n");
            return sb.toString().trim();
        }
    }

    private UpdateChecker() {}

    static SharedPreferences p(Context c) { return c.getSharedPreferences(PREFS, Context.MODE_PRIVATE); }

    public static int installedCode(Context c) {
        try {
            PackageInfo pi = c.getPackageManager().getPackageInfo(c.getPackageName(), 0);
            return (int) pi.getLongVersionCode();
        } catch (Exception e) { return 0; }
    }

    public static String installedName(Context c) {
        try {
            return c.getPackageManager().getPackageInfo(c.getPackageName(), 0).versionName;
        } catch (Exception e) { return ""; }
    }

    // ---------------------------------------------------------------- manifest
    static String httpGet(String url, int timeoutMs) throws Exception {
        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
        c.setConnectTimeout(timeoutMs); c.setReadTimeout(timeoutMs);
        c.setRequestProperty("Cache-Control", "no-cache");
        c.setRequestProperty("User-Agent", "FairbanksWeather-Android");
        try {
            if (c.getResponseCode() != 200) throw new Exception("HTTP " + c.getResponseCode());
            InputStream in = c.getInputStream();
            java.io.ByteArrayOutputStream bo = new java.io.ByteArrayOutputStream();
            byte[] buf = new byte[8192]; int n;
            while ((n = in.read(buf)) > 0) { bo.write(buf, 0, n); if (bo.size() > 512 * 1024) throw new Exception("manifest too large"); }
            in.close();
            return bo.toString("UTF-8");
        } finally { c.disconnect(); }
    }

    public static Info parse(String json) throws Exception {
        JSONObject j = new JSONObject(json);
        Info i = new Info();
        i.versionCode = j.optInt("versionCode", 0);
        i.versionName = j.optString("versionName", "");
        i.apkUrl = j.optString("apkUrl", "");
        i.sha256 = j.optString("sha256", "").trim().toLowerCase(Locale.US);
        i.released = j.optString("released", "");
        i.sizeBytes = j.optLong("sizeBytes", 0);
        JSONArray cl = j.optJSONArray("changelog");
        if (cl != null) for (int k = 0; k < cl.length(); k++) i.changelog.add(cl.optString(k));
        else if (!j.optString("changelog", "").isEmpty()) i.changelog.add(j.optString("changelog"));
        if (i.versionCode <= 0 || i.versionName.isEmpty() || !i.sha256.matches("[0-9a-f]{64}") || !allowedUrl(i.apkUrl))
            throw new Exception("The update information is incomplete.");
        return i;
    }

    static boolean allowedUrl(String u) {
        try {
            java.net.URI x = java.net.URI.create(u);
            return "https".equalsIgnoreCase(x.getScheme()) && APK_HOST.equalsIgnoreCase(x.getHost()) && u.toLowerCase(Locale.US).endsWith(".apk");
        } catch (Exception e) { return false; }
    }

    static void save(Context c, Info i, String raw) {
        p(c).edit().putString("manifest", raw).putLong("checked", System.currentTimeMillis()).apply();
    }

    /** Fetch and store the manifest. Throws on failure. */
    public static Info checkNow(Context c) throws Exception {
        String raw = httpGet(MANIFEST_URL, 15000);
        Info i = parse(raw);
        save(c, i, raw);
        return i;
    }

    /** Once-a-day background check (on app launch). */
    public static void maybeCheckDaily(Context c) {
        final Context app = c.getApplicationContext();
        long last = p(app).getLong("tried", 0);
        long now = System.currentTimeMillis();
        if (now - last < DAY_MS && now >= last) return;
        p(app).edit().putLong("tried", now).apply();
        new Thread(() -> { try { checkNow(app); } catch (Exception ignored) { } }).start();
    }

    public static Info cached(Context c) {
        try { String raw = p(c).getString("manifest", null); return raw == null ? null : parse(raw); }
        catch (Exception e) { return null; }
    }

    public static long lastChecked(Context c) { return p(c).getLong("checked", 0); }

    public static boolean available(Context c, Info i) { return i != null && i.versionCode > installedCode(c); }

    public static boolean dismissed(Context c, Info i) { return i != null && p(c).getInt("dismissed_code", -1) == i.versionCode; }

    public static void dismiss(Context c, Info i) { if (i != null) p(c).edit().putInt("dismissed_code", i.versionCode).apply(); }

    // ---------------------------------------------------------------- download + verify
    public interface Progress { void onProgress(long got, long total); }

    public static File apkFile(Context c) {
        File dir = new File(c.getCacheDir(), "updates");
        dir.mkdirs();
        return new File(dir, "fairbanks-weather-update.apk");
    }

    /** Download the APK and verify SHA-256 and signing certificate. Returns the verified file or throws with a readable message. */
    public static File downloadAndVerify(Context c, Info i, Progress progress) throws Exception {
        File out = apkFile(c);
        File tmp = new File(out.getPath() + ".part");
        HttpURLConnection con = (HttpURLConnection) new URL(i.apkUrl).openConnection();
        con.setConnectTimeout(20000); con.setReadTimeout(30000);
        con.setRequestProperty("Cache-Control", "no-cache");
        con.setRequestProperty("User-Agent", "FairbanksWeather-Android");
        MessageDigest md = MessageDigest.getInstance("SHA-256");
        try {
            if (con.getResponseCode() != 200) throw new Exception("The download server answered HTTP " + con.getResponseCode() + ".");
            long total = con.getContentLengthLong();
            InputStream in = con.getInputStream();
            OutputStream fo = new FileOutputStream(tmp);
            byte[] buf = new byte[64 * 1024]; int n; long got = 0;
            while ((n = in.read(buf)) > 0) {
                fo.write(buf, 0, n); md.update(buf, 0, n); got += n;
                if (got > MAX_APK_BYTES) { fo.close(); in.close(); tmp.delete(); throw new Exception("The download is too large."); }
                if (progress != null) progress.onProgress(got, total);
            }
            fo.close(); in.close();
        } finally { con.disconnect(); }
        StringBuilder hex = new StringBuilder();
        for (byte b : md.digest()) hex.append(String.format(Locale.US, "%02x", b));
        if (!hex.toString().equals(i.sha256)) { tmp.delete(); throw new Exception("The downloaded file did not match the published checksum, so it was deleted. Try again later."); }
        // the APK must also be signed with the same certificate as this installed app
        PackageInfo dl = c.getPackageManager().getPackageArchiveInfo(tmp.getPath(), sigFlag());
        if (dl == null || !c.getPackageName().equals(dl.packageName)) { tmp.delete(); throw new Exception("The downloaded file is not a Fairbanks Weather app."); }
        if (!sameSigner(c, dl)) { tmp.delete(); throw new Exception("The downloaded app is signed with a different certificate, so it was not installed."); }
        out.delete();
        if (!tmp.renameTo(out)) { tmp.delete(); throw new Exception("Could not save the download."); }
        return out;
    }

    static byte[][] signers(PackageInfo pi) {
        try {
            if (Build.VERSION.SDK_INT < 28) {   // SigningInfo exists from Android 9; older phones use the legacy signatures
                android.content.pm.Signature[] old = pi.signatures;
                if (old == null) return new byte[0][];
                byte[][] o = new byte[old.length][];
                for (int i = 0; i < old.length; i++) o[i] = MessageDigest.getInstance("SHA-256").digest(old[i].toByteArray());
                return o;
            }
            if (pi.signingInfo == null) return new byte[0][];
            android.content.pm.Signature[] s = pi.signingInfo.hasMultipleSigners() ? pi.signingInfo.getApkContentsSigners() : pi.signingInfo.getSigningCertificateHistory();
            if (s == null || s.length == 0) s = pi.signingInfo.getApkContentsSigners();
            byte[][] out = new byte[s.length][];
            for (int i = 0; i < s.length; i++) out[i] = MessageDigest.getInstance("SHA-256").digest(s[i].toByteArray());
            return out;
        } catch (Exception e) { return new byte[0][]; }
    }

    static int sigFlag() {
        return Build.VERSION.SDK_INT >= 28 ? android.content.pm.PackageManager.GET_SIGNING_CERTIFICATES : android.content.pm.PackageManager.GET_SIGNATURES;
    }

    static boolean sameSigner(Context c, PackageInfo downloaded) {
        try {
            PackageInfo mine = c.getPackageManager().getPackageInfo(c.getPackageName(), sigFlag());
            for (byte[] a : signers(downloaded)) for (byte[] b : signers(mine)) if (MessageDigest.isEqual(a, b)) return true;
        } catch (Exception ignored) { }
        return false;
    }

    // ---------------------------------------------------------------- installer
    public static boolean canInstall(Context c) {
        return Build.VERSION.SDK_INT < 26 || c.getPackageManager().canRequestPackageInstalls();
    }

    /** Opens the Android installer for the verified APK. Returns false if it could not be started. */
    public static boolean launchInstaller(Context c, File apk) {
        try {
            Uri uri = FileProvider.getUriForFile(c, c.getPackageName() + ".fileprovider", apk);
            Intent i = new Intent(Intent.ACTION_VIEW);
            i.setDataAndType(uri, "application/vnd.android.package-archive");
            i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_ACTIVITY_NEW_TASK);
            c.startActivity(i);
            return true;
        } catch (Exception e) { return false; }
    }

    public static void openUnknownSourcesSettings(Activity a) {
        try {
            Intent i = new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, Uri.parse("package:" + a.getPackageName()));
            a.startActivity(i);
        } catch (Exception e) {
            try { a.startActivity(new Intent(Settings.ACTION_SECURITY_SETTINGS)); } catch (Exception ignored) { }
        }
    }

    public static void openUrl(Context c, String url) {
        try { c.startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)); } catch (Exception ignored) { }
    }
}
