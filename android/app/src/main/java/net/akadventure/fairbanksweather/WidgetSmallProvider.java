package net.akadventure.fairbanksweather;
public class WidgetSmallProvider extends WeatherWidgetProvider {
    @Override protected int layoutRes() { return R.layout.widget_small; }
    @Override protected int maxHours() { return 0; }
}
