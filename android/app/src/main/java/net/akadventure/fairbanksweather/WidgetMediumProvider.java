package net.akadventure.fairbanksweather;
public class WidgetMediumProvider extends WeatherWidgetProvider {
    @Override protected int layoutRes() { return R.layout.widget_medium; }
    @Override protected int maxHours() { return 4; }
}
