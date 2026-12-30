package net.akadventure.fairbanksweather;

import org.junit.Test;
import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

public class UpdateCheckerParseTest {
    @Test public void parseAcceptsPublishedManifest() throws Exception {
        String json = "{"
                + "\"versionCode\":17,"
                + "\"versionName\":\"1.4.0\","
                + "\"apkUrl\":\"https://akadventure.net/apps/fairbanks-weather.apk\","
                + "\"sha256\":\"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\","
                + "\"changelog\":[\"Play Store build\"]"
                + "}";
        UpdateChecker.Info i = UpdateChecker.parse(json);
        assertEquals(17, i.versionCode);
        assertEquals("1.4.0", i.versionName);
        assertTrue(UpdateChecker.allowedUrl(i.apkUrl));
    }

    @Test public void rejectsForeignApkHost() {
        assertFalse(UpdateChecker.allowedUrl("https://example.com/app.apk"));
        assertFalse(UpdateChecker.allowedUrl("http://akadventure.net/apps/fairbanks-weather.apk"));
    }
}
