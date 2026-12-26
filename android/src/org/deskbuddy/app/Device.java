package org.deskbuddy.app;

import android.content.Context;
import android.content.Intent;
import android.database.ContentObserver;
import android.hardware.camera2.CameraAccessException;
import android.hardware.camera2.CameraCharacteristics;
import android.hardware.camera2.CameraManager;
import android.os.Handler;
import android.os.Looper;
import android.os.Vibrator;
import android.provider.Settings;
import android.speech.tts.TextToSpeech;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import java.util.Locale;

/** What the page may ask of the tablet itself (window.DeskApp): speech, torch, this window's brightness, a buzz. */
class Device {
    final MainActivity app;
    final Handler ui = new Handler(Looper.getMainLooper());
    TextToSpeech tts;
    boolean ready;
    final Ear ear = new Ear(this);
    final Slider slider = new Slider(this);

    Device(MainActivity app) {
        this.app = app;
        app.getContentResolver().registerContentObserver(Settings.System.getUriFor(Settings.System.SCREEN_BRIGHTNESS), false, slider);
        tts = new TextToSpeech(app.getApplicationContext(), status -> {
            ready = status == TextToSpeech.SUCCESS;
            if (ready) { tts.setLanguage(Locale.getDefault()); tts.setPitch(1.5f); tts.setSpeechRate(1.05f); }
        });
    }

    @JavascriptInterface public boolean say(String text) {
        return ready && text != null && tts.speak(text.substring(0, Math.min(300, text.length())), TextToSpeech.QUEUE_FLUSH, null, "say") == TextToSpeech.SUCCESS;
    }

    @JavascriptInterface public void quiet() { if (ready) tts.stop(); }

    @JavascriptInterface public boolean micAllowed() { return app.checkSelfPermission(android.Manifest.permission.RECORD_AUDIO) == android.content.pm.PackageManager.PERMISSION_GRANTED; }
    @JavascriptInterface public void askMic() { app.requestPermissions(new String[] { android.Manifest.permission.RECORD_AUDIO }, 1); }
    @JavascriptInterface public boolean calendarAllowed() { return Calendar.allowed(app); }
    @JavascriptInterface public void askCalendar() { app.requestPermissions(new String[] { android.Manifest.permission.READ_CALENDAR }, 2); }
    /** What is on in the next hours: [{title, start, end, allDay, place, color}]. */
    @JavascriptInterface public String events(int hours) { return Calendar.events(app, hours); }
    /** Records one sentence (always false), or one after another (always true); each goes to the page as onHeard(base64 WAV). */
    @JavascriptInterface public void listen(boolean always) { ear.start(always); }
    @JavascriptInterface public void deaf() { ear.stop(); }
    /** Hold to talk: records until release(); deaf() throws it away. */
    @JavascriptInterface public void hold() { ear.hold(); }
    @JavascriptInterface public void release() { ear.release(); }

    /** The drawer's app tiles, opened here on the tablet: no link to the Mac needed. */
    Intent find(String app) {
        Intent main = new Intent(Intent.ACTION_MAIN);
        switch (app) {
            case "browser": return main.addCategory(Intent.CATEGORY_APP_BROWSER);
            case "settings": return new Intent(Settings.ACTION_SETTINGS);
            case "home": return main.addCategory(Intent.CATEGORY_HOME);
            case "files": case "termux":
                for (String p : app.equals("files") ? new String[] { "com.sec.android.app.myfiles", "com.android.documentsui" } : new String[] { "com.termux" }) {
                    Intent i = this.app.getPackageManager().getLaunchIntentForPackage(p);
                    if (i != null) return i;
                }
        }
        return null;
    }
    @JavascriptInterface public boolean has(String app) { Intent i = find(app); return i != null && i.resolveActivity(this.app.getPackageManager()) != null; }
    @JavascriptInterface public boolean open(String app) {
        try { this.app.startActivity(find(app).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)); return true; }
        catch (RuntimeException e) { return false; }
    }

    /** 1-100: this app only, until somebody moves the tablet's own brightness slider. 0: back to that slider. */
    @JavascriptInterface public void brightness(int level) { ui.post(() -> apply(level)); }

    void apply(int level) {
        WindowManager.LayoutParams p = app.getWindow().getAttributes();
        p.screenBrightness = level <= 0 ? WindowManager.LayoutParams.BRIGHTNESS_OVERRIDE_NONE : Math.min(100, level) / 100f;
        app.getWindow().setAttributes(p);
    }

    static class Slider extends ContentObserver {
        final Device d;
        Slider(Device d) { super(d.ui); this.d = d; }
        @Override public void onChange(boolean self) { d.apply(0); }
    }

    void close() { app.getContentResolver().unregisterContentObserver(slider); ear.stop(); tts.shutdown(); }

    String flash() throws CameraAccessException {
        CameraManager m = (CameraManager) app.getSystemService(Context.CAMERA_SERVICE);
        for (String id : m.getCameraIdList()) if (Boolean.TRUE.equals(m.getCameraCharacteristics(id).get(CameraCharacteristics.FLASH_INFO_AVAILABLE))) return id;
        return null;
    }

    @JavascriptInterface public boolean hasTorch() {
        try { return flash() != null; } catch (CameraAccessException | RuntimeException e) { return false; }
    }

    @JavascriptInterface public boolean torch(boolean on) {
        try {
            String id = flash();
            if (id == null) return false;
            ((CameraManager) app.getSystemService(Context.CAMERA_SERVICE)).setTorchMode(id, on);
            return true;
        } catch (CameraAccessException | RuntimeException e) { return false; }
    }

    @JavascriptInterface public void buzz(int ms) {
        Vibrator v = (Vibrator) app.getSystemService(Context.VIBRATOR_SERVICE);
        if (v != null && v.hasVibrator()) v.vibrate(Math.max(1, Math.min(1000, ms)));
    }
}
