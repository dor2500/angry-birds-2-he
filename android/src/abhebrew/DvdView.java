package abhebrew;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.graphics.Typeface;
import android.os.SystemClock;
import android.view.View;
import java.util.Random;

/** The bouncing logo. Drawn here from scratch, no picture file. */
class DvdView extends View {
    private static final int[] COLORS = {0xFFFF3B3B, 0xFFFFC400, 0xFF35E06F, 0xFF29C5FF, 0xFF8C6BFF, 0xFFFF5FD2, 0xFFFF8A1F, 0xFFFFFFFF};
    private final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG), t = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Path disc = new Path();
    private final RectF r = new RectF();
    private final Random rnd = new Random();
    private float x = -1, y, dx = 1, dy = 1;
    private int color = rnd.nextInt(COLORS.length), corners;
    private long last, party;

    DvdView(Context c) {
        super(c);
        setBackgroundColor(Color.BLACK);
        p.setTypeface(Typeface.create("sans-serif-black", Typeface.BOLD_ITALIC));
        p.setTextAlign(Paint.Align.CENTER);
        t.setTextAlign(Paint.Align.CENTER); t.setTypeface(Typeface.DEFAULT_BOLD);
    }

    @Override protected void onDraw(Canvas c) {
        super.onDraw(c);
        float W = getWidth(), H = getHeight(), w = H * .36f, h = w * .56f, mx = W - w, my = H - h;
        long now = SystemClock.uptimeMillis();
        if (x < 0) { x = rnd.nextFloat() * mx; y = rnd.nextFloat() * my; dx = rnd.nextBoolean() ? 1 : -1; dy = rnd.nextBoolean() ? 1 : -1; last = now; }
        float step = H * .22f * Math.min(now - last, 50) / 1000f; last = now;
        x += dx * step; y += dy * step;
        boolean hx = x <= 0 || x >= mx, hy = y <= 0 || y >= my;
        if (hx || hy) {
            float near = H * .012f;
            boolean corner = (x <= near || x >= mx - near) && (y <= near || y >= my - near);
            if (hx) dx = x <= 0 ? 1 : -1;
            if (hy) dy = y <= 0 ? 1 : -1;
            x = Math.max(0, Math.min(mx, x)); y = Math.max(0, Math.min(my, y));
            color = (color + 1 + rnd.nextInt(COLORS.length - 1)) % COLORS.length;
            if (corner && now - party > 1000) { corners++; party = now; }
        }
        if (corners > 0 && now - party < 3000) {
            t.setColor(COLORS[(int) (now / 120 % COLORS.length)]); t.setTextSize(H * .13f);
            c.drawText("פגע בפינה!", W / 2, H * .5f, t);
            t.setTextSize(H * .05f); t.setColor(Color.WHITE);
            c.drawText("פינות עד עכשיו: " + corners, W / 2, H * .6f, t);
        }
        logo(c, x, y, w, h, now - party < 3000 && corners > 0 ? COLORS[(int) (now / 90 % COLORS.length)] : COLORS[color]);
        postInvalidateOnAnimation();
    }

    private void logo(Canvas c, float x, float y, float w, float h, int col) {
        p.setColor(col);
        p.setTextSize(h * .74f); p.setTextScaleX(1);
        p.setTextScaleX(w * .94f / p.measureText("DVD"));
        c.drawText("DVD", x + w / 2, y + h * .56f, p);
        disc.reset(); disc.setFillType(Path.FillType.EVEN_ODD);          // flat disc with a hole
        r.set(x, y + h * .64f, x + w, y + h); disc.addOval(r, Path.Direction.CW);
        r.set(x + w * .41f, y + h * .775f, x + w * .59f, y + h * .865f); disc.addOval(r, Path.Direction.CW);
        c.drawPath(disc, p);
    }
}
