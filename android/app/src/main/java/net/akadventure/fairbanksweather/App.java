package net.akadventure.fairbanksweather;

import android.app.Application;

public class App extends Application {
    @Override public void onCreate() {
        super.onCreate();
        RefreshWorker.ensureScheduled(this);
        RefreshWorker.registerScreenOn(this);
    }
}
