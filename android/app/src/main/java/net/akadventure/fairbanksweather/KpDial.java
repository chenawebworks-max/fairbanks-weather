package net.akadventure.fairbanksweather;

import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.Typeface;

/** Samsung-safe 0-9 Kp arc gauge drawn as a bitmap for RemoteViews and the main screen. */
public final class KpDial {
    private KpDial() {}

    public static String chance(Double kp) {
        if (kp == null) return null;
        if (kp < 2) return "Low";
        if (kp < 3.5) return "Fair";
        if (kp < 5) return "Good";
        return "Great";
    }

    public static int chanceColor(String chance) {
        if (chance == null) return 0xFFC5D4E8;
        switch (chance) {
            case "Fair": return 0xFFB8FFC4;
            case "Good": return 0xFFD4FF6A;
            case "Great": return 0xFFFF9AE3;
            default: return 0xFFC5D4E8;
        }
    }

    public static String fmt(Double kp) {
        if (kp == null) return "—";
        double v = Math.round(kp * 10.0) / 10.0;
        if (Math.abs(v - Math.rint(v)) < 0.05) return String.valueOf((int) Math.rint(v));
        return String.format(java.util.Locale.US, "%.1f", v);
    }

    public static int bandColor(double kp) {
        if (kp < 2) return 0xFF22C55E;
        if (kp < 3) return 0xFF4ADE80;
        if (kp < 3.5) return 0xFFA3E635;
        if (kp < 4) return 0xFFFACC15;
        if (kp < 5) return 0xFFF59E0B;
        if (kp < 6) return 0xFFF97316;
        if (kp < 7) return 0xFFEF4444;
        if (kp < 8) return 0xFFDC2626;
        return 0xFFC026D3;
    }

    public static Bitmap draw(Double kp, int size) {
        float value = kp == null ? 0f : (float) Math.max(0, Math.min(9, kp));
        boolean has = kp != null;
        Bitmap bm = Bitmap.createBitmap(size, size, Bitmap.Config.ARGB_8888);
        Canvas c = new Canvas(bm);
        float cx = size / 2f;
        float cy = size * 0.58f;
        float stroke = size * 0.11f;
        float r = size * 0.38f;
        RectF oval = new RectF(cx - r, cy - r, cx + r, cy + r);
        // 240° arc, open at the bottom: start 150°, sweep 240° (Android: 0° = 3 o'clock, clockwise)
        float start = 150f;
        float sweep = 240f;

        Paint track = new Paint(Paint.ANTI_ALIAS_FLAG);
        track.setStyle(Paint.Style.STROKE);
        track.setStrokeCap(Paint.Cap.ROUND);
        track.setStrokeWidth(stroke);
        track.setColor(0x33202A36);
        c.drawArc(oval, start, sweep, false, track);

        float[] stops = {0, 2, 3, 3.5f, 4, 5, 6, 7, 8, 9};
        int[] colors = {
                0xFF22C55E, 0xFF22C55E, 0xFF4ADE80, 0xFFA3E635, 0xFFFACC15,
                0xFFF59E0B, 0xFFF97316, 0xFFEF4444, 0xFFDC2626, 0xFFC026D3
        };
        Paint band = new Paint(Paint.ANTI_ALIAS_FLAG);
        band.setStyle(Paint.Style.STROKE);
        band.setStrokeCap(Paint.Cap.BUTT);
        band.setStrokeWidth(stroke);
        for (int i = 0; i < stops.length - 1; i++) {
            float a0 = start + sweep * (stops[i] / 9f);
            float a1 = start + sweep * (stops[i + 1] / 9f);
            band.setColor(colors[i + 1]);
            c.drawArc(oval, a0, a1 - a0, false, band);
        }
        // round caps at the ends
        band.setStrokeCap(Paint.Cap.ROUND);
        band.setColor(colors[1]);
        float capSweep = Math.min(8f, sweep * 0.02f);
        c.drawArc(oval, start, capSweep, false, band);
        band.setColor(colors[colors.length - 1]);
        c.drawArc(oval, start + sweep - capSweep, capSweep, false, band);

        if (has) {
            float ang = start + sweep * (value / 9f);
            double rad = Math.toRadians(ang);
            float inner = r - stroke * 1.15f;
            float outer = r + stroke * 0.85f;
            float x1 = cx + inner * (float) Math.cos(rad);
            float y1 = cy + inner * (float) Math.sin(rad);
            float x2 = cx + outer * (float) Math.cos(rad);
            float y2 = cy + outer * (float) Math.sin(rad);
            Paint needle = new Paint(Paint.ANTI_ALIAS_FLAG);
            needle.setStyle(Paint.Style.STROKE);
            needle.setStrokeCap(Paint.Cap.ROUND);
            needle.setStrokeWidth(Math.max(3f, size * 0.035f));
            needle.setColor(0xFFFFFFFF);
            c.drawLine(x1, y1, x2, y2, needle);
            Paint tip = new Paint(Paint.ANTI_ALIAS_FLAG);
            tip.setColor(0xFFFFFFFF);
            c.drawCircle(x2, y2, Math.max(3f, size * 0.03f), tip);
        }

        Paint text = new Paint(Paint.ANTI_ALIAS_FLAG);
        text.setColor(0xFFFFFFFF);
        text.setTypeface(Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD));
        text.setTextAlign(Paint.Align.CENTER);
        text.setTextSize(size * 0.28f);
        String num = has ? fmt(kp) : "—";
        c.drawText(num, cx, cy + size * 0.02f, text);
        Paint sub = new Paint(Paint.ANTI_ALIAS_FLAG);
        sub.setColor(0xFFD8E8F2);
        sub.setTypeface(Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD));
        sub.setTextAlign(Paint.Align.CENTER);
        sub.setTextSize(size * 0.11f);
        c.drawText("Kp", cx, cy + size * 0.16f, sub);
        return bm;
    }
}
