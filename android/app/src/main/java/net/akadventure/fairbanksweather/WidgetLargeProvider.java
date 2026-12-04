package net.akadventure.fairbanksweather;
public class WidgetLargeProvider extends WeatherWidgetProvider {
    @Override protected int layoutRes() { return R.layout.widget_large; }
    @Override protected int maxHours() { return 6; }
}
