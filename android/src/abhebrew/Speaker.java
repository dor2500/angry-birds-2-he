package abhebrew;

import android.content.Context;
import android.media.AudioAttributes;
import android.speech.tts.TextToSpeech;
import android.util.Log;
import android.widget.Toast;
import java.io.BufferedReader;
import java.io.FileReader;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.util.Locale;

/**
 * Reads the game's speech bubbles and banners aloud with the phone's own Hebrew voice.
 * The patched game code copies each text to a small spare area of libil2cpp.so (see tools/rtlpatch.py):
 *   int sequence (odd while writing), int kind (1 bubble, 2 banner), int length, UTF-16 text.
 */
class Speaker implements TextToSpeech.OnInitListener {
    static final long BUFFER = 0xB395900L;                // same as SPEECH in tools/rtlpatch.py
    private final Context ctx;
    private TextToSpeech tts;
    private boolean ready, failed, google;
    private long address;
    private int seen, tries;
    private Object unsafe;
    private Method getInt;

    Speaker(Context c) { ctx = c; }

    void start() { if (tts == null) tts = new TextToSpeech(ctx, this); }

    void quiet() { if (ready) tts.stop(); }

    @Override public void onInit(int status) {
        int ok = -9;
        if (status == TextToSpeech.SUCCESS) for (String l : new String[]{"he", "iw"}) if (ok < 0) ok = tts.setLanguage(new Locale(l, "IL"));
        Log.i(App.TAG, "voice engine " + tts.getDefaultEngine() + (google ? " -> google" : "") + ", status " + status + ", hebrew " + ok);
        if (ok < 0 && !google) {                          // some phones' own engine has no Hebrew, Google's does
            google = true; tts.shutdown(); tts = new TextToSpeech(ctx, this, "com.google.android.tts"); return;
        }
        if (ok < 0) { Toast.makeText(ctx, "כדי לשמוע הקראה צריך להתקין קול עברי בהגדרות הטלפון", Toast.LENGTH_LONG).show(); return; }
        tts.setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_GAME).setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build());
        tts.setSpeechRate(1.05f);
        ready = true;
    }

    /** find the text area: it must be readable and writable memory of the game library */
    private void locate() {
        if (++tries % 7 != 1) return;
        try (BufferedReader r = new BufferedReader(new FileReader("/proc/self/maps"))) {
            long base = 0, want = 0; String s;
            while ((s = r.readLine()) != null) {
                String[] f = s.split("\\s+");
                int d = f[0].indexOf('-');
                long lo = Long.parseUnsignedLong(f[0].substring(0, d), 16), hi = Long.parseUnsignedLong(f[0].substring(d + 1), 16);
                if (base == 0 && s.endsWith("/libil2cpp.so") && Long.parseLong(f[2], 16) == 0) { base = lo; want = lo + BUFFER; }
                if (base != 0 && lo <= want && want + 1700 <= hi && f[1].startsWith("rw")) {
                    Class<?> u = Class.forName("sun.misc.Unsafe");
                    Field t = u.getDeclaredField("theUnsafe"); t.setAccessible(true); unsafe = t.get(null);
                    getInt = u.getMethod("getInt", long.class);
                    address = want; Log.i(App.TAG, "speech area found");
                    return;
                }
            }
        } catch (Throwable e) { failed = true; Log.w(App.TAG, "speech area", e); }
    }

    private int i(long off) throws Exception { return (Integer) getInt.invoke(unsafe, address + off); }

    void poll(boolean speak) {
        if (failed) return;
        if (address == 0) { locate(); return; }
        try {
            int seq = i(0);
            if (seq == seen || (seq & 1) != 0) return;
            int kind = i(4), n = i(8);
            if (n <= 0 || n > 800) { seen = seq; return; }
            char[] c = new char[n + 1];
            for (int k = 0; k < n; k += 2) { int v = i(12 + 2L * k); c[k] = (char) v; c[k + 1] = (char) (v >>> 16); }
            if (i(0) != seq) return;                      // changed while reading: next time
            seen = seq;
            String s = clean(new String(c, 0, n));
            Log.i(App.TAG, "text " + kind + " (" + s.length() + ")");
            if (speak && ready && !s.isEmpty())
                tts.speak(s, kind == 1 ? TextToSpeech.QUEUE_FLUSH : TextToSpeech.QUEUE_ADD, null, "t" + seq);
        } catch (Throwable e) { failed = true; Log.w(App.TAG, "speech", e); }
    }

    /** drop colour codes, tags and line breaks */
    static String clean(String s) {
        return s.replaceAll("\\[[^\\]\\s]{0,24}\\]|<[^<>]{1,60}>", "").replaceAll("[\\s\\u200e\\u200f]+", " ").trim();
    }
}
