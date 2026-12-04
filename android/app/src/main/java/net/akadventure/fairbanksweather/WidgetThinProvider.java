package net.akadventure.fairbanksweather;
public class WidgetThinProvider extends WeatherWidgetProvider {
    @Override protected int layoutRes() { return R.layout.widget_thin; }
    @Override protected int maxHours() { return 0; }
}
