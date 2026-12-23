package abhebrew;

import android.app.Activity;
import android.app.AlertDialog;
import android.app.Application;
import android.content.SharedPreferences;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.view.KeyEvent;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Proxy;

/** Replaces the game's Application class: adds the DVD screen saver and the Hebrew voice around the game's own window. */
public class App extends Application implements Application.ActivityLifecycleCallbacks {
    static final String TAG = "abhebrew", GAME = "com.rovio.abba.vkquality.VkQualityActivity";
    static final long IDLE = 45000;
    private final Handler ui = new Handler(Looper.getMainLooper());
    private SharedPreferences prefs;
    private Activity game;
    private DvdView dvd;
    private Speaker speaker;
    private Object hooked;
    private long lastTouch;
    private boolean swallow, menuOpen;

    private final Runnable tick = new Runnable() {
        @Override public void run() {
            if (game == null) return;
            if (dvd == null && !menuOpen && prefs.getBoolean("dvd", true) && SystemClock.uptimeMillis() - lastTouch >= IDLE) showDvd();
            speaker.poll(prefs.getBoolean("tts", true) && dvd == null);
            ui.postDelayed(this, 150);
        }
    };

    @Override public void onCreate() {
        super.onCreate();
        if (!getPackageName().equals(getProcessName())) return;
        prefs = getSharedPreferences("abhebrew", MODE_PRIVATE);
        speaker = new Speaker(this);
        registerActivityLifecycleCallbacks(this);
    }

    @Override public void onActivityResumed(Activity a) {
        if (!a.getClass().getName().equals(GAME)) return;
        game = a; lastTouch = SystemClock.uptimeMillis();
        hook(a.getWindow());
        speaker.start();
        ui.removeCallbacks(tick); ui.post(tick);
    }

    @Override public void onActivityPaused(Activity a) {
        if (a != game) return;
        ui.removeCallbacks(tick); hideDvd(); speaker.quiet(); game = null;
    }

    /** see every touch before the game does */
    private void hook(Window w) {
        final Window.Callback old = w.getCallback();
        if (old == null || old == hooked) return;
        hooked = Proxy.newProxyInstance(getClassLoader(), new Class<?>[]{Window.Callback.class}, (p, m, args) -> {
            String n = m.getName();
            if (n.equals("dispatchTouchEvent") && touch((MotionEvent) args[0])) return true;
            if (n.equals("dispatchKeyEvent")) {
                lastTouch = SystemClock.uptimeMillis();
                if (dvd != null) { if (((KeyEvent) args[0]).getAction() == KeyEvent.ACTION_UP) hideDvd(); return true; }
            }
            try { return m.invoke(old, args); } catch (InvocationTargetException e) { throw e.getCause(); }
        });
        w.setCallback((Window.Callback) hooked);
    }

    private boolean touch(MotionEvent e) {
        lastTouch = SystemClock.uptimeMillis();
        int a = e.getActionMasked();
        if (a == MotionEvent.ACTION_DOWN) { swallow = dvd != null; if (swallow) hideDvd(); }
        if (a == MotionEvent.ACTION_POINTER_DOWN && e.getPointerCount() == 3 && !swallow) {
            MotionEvent c = MotionEvent.obtain(e); c.setAction(MotionEvent.ACTION_CANCEL);
            game.dispatchTouchEvent(c); c.recycle();
            swallow = true; ui.post(this::menu);
        }
        return swallow;
    }

    private void menu() {
        if (game == null || menuOpen) return;
        menuOpen = true;
        final boolean[] on = {prefs.getBoolean("tts", true), prefs.getBoolean("dvd", true)};
        AlertDialog d = new AlertDialog.Builder(game).setTitle("המוד בעברית")
            .setMultiChoiceItems(new CharSequence[]{"הקראה בעברית", "שומר מסך DVD"}, on, (x, i, v) -> {
                prefs.edit().putBoolean(i == 0 ? "tts" : "dvd", v).apply();
                if (i == 0 && !v) speaker.quiet();
            })
            .setPositiveButton("סגירה", null).setNeutralButton("הפעלת שומר המסך", (x, i) -> showDvd()).create();
        d.setOnDismissListener(x -> { menuOpen = false; lastTouch = SystemClock.uptimeMillis(); });
        d.getWindow().getDecorView().setLayoutDirection(View.LAYOUT_DIRECTION_RTL);
        d.show();
    }

    private void showDvd() {
        if (game == null || dvd != null) return;
        dvd = new DvdView(game);
        game.addContentView(dvd, new ViewGroup.LayoutParams(-1, -1));
        dvd.setAlpha(0); dvd.animate().alpha(1).setDuration(600);
    }

    private void hideDvd() {
        if (dvd == null) return;
        final DvdView v = dvd; dvd = null;
        v.animate().alpha(0).setDuration(200).withEndAction(() -> { if (v.getParent() != null) ((ViewGroup) v.getParent()).removeView(v); });
    }

    @Override public void onActivityCreated(Activity a, Bundle b) { }
    @Override public void onActivityStarted(Activity a) { }
    @Override public void onActivityStopped(Activity a) { }
    @Override public void onActivitySaveInstanceState(Activity a, Bundle b) { }
    @Override public void onActivityDestroyed(Activity a) { }
}
