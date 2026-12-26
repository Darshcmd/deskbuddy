package org.deskbuddy.app;

import android.app.Activity;
import android.content.Intent;
import android.graphics.Color;
import android.net.Uri;
import android.os.Bundle;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowManager;
import android.webkit.RenderProcessGoneDetail;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

/** The face page, full screen, with the display kept on. It never closes by itself; Back does nothing. */
public class MainActivity extends Activity {
    static final String PAGE = "http://127.0.0.1:8080/";
    static final String WAITING = "<body style='background:#000;color:#2ee6f2;font:28px monospace;display:flex;height:95vh;"
        + "align-items:center;justify-content:center;text-align:center'>( -_-) zzz<br><br>looking for your computer<br><br><small>Bluetooth, the same Wi-Fi, or the USB cable</small>";
    WebView web;
    Device device;
    boolean failed;
    final Runnable retry = () -> web.loadUrl(PAGE);

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        overLock();
        startForegroundService(this);
        Link.start(this);
        WebView.setWebContentsDebuggingEnabled(true);  // reachable over the USB debugging cable only
        device = new Device(this);
        open();
    }

    /** Clears a lock screen that is only a swipe, also for the apps opened from here. With a PIN or pattern it stays behind it: the Deck controls the computer. */
    void overLock() {
        int flag = WindowManager.LayoutParams.FLAG_SHOW_WHEN_LOCKED;
        boolean secure = ((android.app.KeyguardManager) getSystemService(KEYGUARD_SERVICE)).isKeyguardSecure();
        if (secure) getWindow().clearFlags(flag); else getWindow().addFlags(flag);
    }

    @Override protected void onStart() { super.onStart(); overLock(); }

    @Override protected void onResume() {
        super.onResume();
        android.app.KeyguardManager lock = (android.app.KeyguardManager) getSystemService(KEYGUARD_SERVICE);
        if (android.os.Build.VERSION.SDK_INT >= 26 && lock.isKeyguardLocked() && !lock.isKeyguardSecure()) lock.requestDismissKeyguard(this, null);
    }

    @Override protected void onStop() { overLock(); super.onStop(); }  // the display went off: a PIN may be new

    static void startForegroundService(android.content.Context c) {
        Intent i = new Intent(c, KeepAlive.class);
        if (android.os.Build.VERSION.SDK_INT >= 26) c.startForegroundService(i); else c.startService(i);
    }

    void open() {
        web = new WebView(this);
        web.setBackgroundColor(Color.BLACK);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        web.addJavascriptInterface(device, "DeskApp");  // safe: only the face page can open here (Client)
        web.setWebViewClient(new Client(this));
        setContentView(web);
        web.loadUrl(PAGE);
    }

    @Override public void onWindowFocusChanged(boolean focus) {
        if (focus) getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY | View.SYSTEM_UI_FLAG_FULLSCREEN
            | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_LAYOUT_STABLE | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
            | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
    }

    @Override public void onBackPressed() { }

    @Override public void onRequestPermissionsResult(int code, String[] names, int[] answers) {
        if (code == 2) web.evaluateJavascript("window.onCalendar && onCalendar()", null);
    }

    @Override protected void onDestroy() { device.close(); super.onDestroy(); }

    static class Client extends WebViewClient {  // named, not anonymous: d8 34 fails on what newer javac writes for those
        final MainActivity app;
        Client(MainActivity app) { this.app = app; }
        @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
            Uri u = r.getUrl();
            return !("127.0.0.1".equals(u.getHost()) && u.getPort() == 8080);  // nothing but the face page opens here
        }
        @Override public void onPageStarted(WebView v, String url, android.graphics.Bitmap icon) { if (url.startsWith(PAGE)) app.failed = false; }
        @Override public void onReceivedError(WebView v, WebResourceRequest r, WebResourceError e) {
            if (!r.isForMainFrame() || app.failed) return;
            app.failed = true;
            v.loadDataWithBaseURL(null, WAITING, "text/html", "utf-8", null);
            v.removeCallbacks(app.retry);
            v.postDelayed(app.retry, 3000);
        }
        @Override public boolean onRenderProcessGone(WebView v, RenderProcessGoneDetail d) {  // low memory: start the page again
            v.removeCallbacks(app.retry);
            ((ViewGroup) v.getParent()).removeView(v);
            v.destroy();
            app.open();
            return true;
        }
    }
}
