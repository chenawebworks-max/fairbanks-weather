package net.akadventure.fairbanksweather;

import android.app.Activity;
import android.graphics.Color;
import android.os.Build;
import android.view.View;
import androidx.core.graphics.Insets;
import androidx.core.view.ViewCompat;
import androidx.core.view.WindowCompat;
import androidx.core.view.WindowInsetsCompat;
import androidx.core.view.WindowInsetsControllerCompat;

/** Keep toolbars and titles below the status bar on Android 15+ edge-to-edge (Samsung One UI). */
public final class SysBars {
    private SysBars() {}

    public static void attach(Activity a, View root) {
        WindowCompat.setDecorFitsSystemWindows(a.getWindow(), false);
        if (Build.VERSION.SDK_INT >= 21) {
            a.getWindow().setStatusBarColor(Color.TRANSPARENT);
            a.getWindow().setNavigationBarColor(0xFF0A1016);
        }
        WindowInsetsControllerCompat c = WindowCompat.getInsetsController(a.getWindow(), root);
        if (c != null) c.setAppearanceLightStatusBars(false);
        ViewCompat.setOnApplyWindowInsetsListener(root, (v, insets) -> {
            Insets bars = insets.getInsets(WindowInsetsCompat.Type.systemBars());
            v.setPadding(bars.left, bars.top, bars.right, bars.bottom);
            return insets;
        });
        ViewCompat.requestApplyInsets(root);
    }
}
