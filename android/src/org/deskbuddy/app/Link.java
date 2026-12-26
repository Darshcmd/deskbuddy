package org.deskbuddy.app;

import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.SharedPreferences;
import android.os.BatteryManager;
import android.os.Build;
import android.util.Base64;
import java.io.BufferedReader;
import java.io.ByteArrayOutputStream;
import java.io.FileReader;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.Inet4Address;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.InterfaceAddress;
import java.net.NetworkInterface;
import java.net.ServerSocket;
import java.net.Socket;
import java.security.MessageDigest;
import java.security.cert.CertificateException;
import java.security.cert.X509Certificate;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicReference;
import javax.net.ssl.SSLContext;
import javax.net.ssl.SSLSocket;
import javax.net.ssl.TrustManager;
import javax.net.ssl.X509TrustManager;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/**
 * The way to the Mac. The page always talks to 127.0.0.1 here; each connection goes on over the USB cable when there is one
 * (adb reverse, ports 18080/18765), else over Wi-Fi to laptop/wifi.py, else over Bluetooth (Blue). Wi-Fi is TLS: the Mac is known by its certificate and
 * this tablet by a secret key, both fetched once over the cable (/pair).
 */
class Link {
    static final int CABLE = 10000, RECEIVER = 51820;
    static Link running;
    final Context app;
    final SharedPreferences store;
    volatile String host = "";
    volatile boolean wifi;
    final Blue blue;

    static synchronized void start(Context c) { if (running == null) running = new Link(c.getApplicationContext()); }

    Link(Context app) {
        this.app = app;
        store = app.getSharedPreferences("link", 0);
        host = store.getString("host", "");
        blue = new Blue(this);
        run(() -> serve(8080));
        run(() -> serve(8765));
        run(this::pairing);
        run(this::control);
    }

    static void run(Runnable r) { Thread t = new Thread(r); t.setDaemon(true); t.start(); }
    static void nap(long ms) { try { Thread.sleep(ms); } catch (InterruptedException e) { Thread.currentThread().interrupt(); } }
    static void shut(Socket... all) { for (Socket s : all) if (s != null) try { s.close(); } catch (IOException e) { } }

    void serve(int port) {
        while (true) {
            try (ServerSocket server = new ServerSocket()) {
                server.setReuseAddress(true);
                server.bind(new InetSocketAddress("127.0.0.1", port), 50);
                while (true) { Socket s = server.accept(); run(() -> carry(s, port)); }
            } catch (IOException e) { nap(1000); }
        }
    }

    void carry(Socket page, int port) {
        try { join(page, open(port)); } catch (IOException e) { shut(page); }
    }

    Socket open(int port) throws IOException {
        Socket s = new Socket();
        try { s.connect(new InetSocketAddress("127.0.0.1", CABLE + port), 1000); return s; } catch (IOException noCable) { shut(s); }
        if (wifi) return dial(host, String.valueOf(port));
        return blue.open(String.valueOf(port));
    }

    static void join(Socket a, Socket b) throws IOException {
        a.setTcpNoDelay(true); b.setTcpNoDelay(true);
        run(() -> pump(a, b));
        run(() -> pump(b, a));
    }

    static void pump(Socket from, Socket to) {
        byte[] buf = new byte[65536];
        try {
            InputStream in = from.getInputStream(); OutputStream out = to.getOutputStream();
            for (int n; (n = in.read(buf)) >= 0; ) { out.write(buf, 0, n); out.flush(); }
        } catch (IOException e) { }
        shut(from, to);
    }

    // ---- pairing, over the cable
    void pairing() {
        while (true) {
            try (Socket s = new Socket()) {
                s.connect(new InetSocketAddress("127.0.0.1", CABLE + 8080), 1000);
                s.setSoTimeout(4000);
                s.getOutputStream().write(("GET /pair?bluetooth=" + android.net.Uri.encode(Blue.name()) + " HTTP/1.0\r\nHost: 127.0.0.1:8080\r\n\r\n").getBytes());
                ByteArrayOutputStream all = new ByteArrayOutputStream();
                byte[] buf = new byte[4096];
                for (int n; (n = s.getInputStream().read(buf)) >= 0 && all.size() < 20000; ) all.write(buf, 0, n);
                String t = all.toString("UTF-8");
                JSONObject d = new JSONObject(t.substring(t.indexOf("\r\n\r\n") + 4));
                store.edit().putString("key", d.getString("key")).putString("cert", d.getString("cert")).putString("hosts", d.getJSONArray("hosts").toString()).apply();
                nap(60000);
            } catch (IOException | JSONException | RuntimeException e) { nap(5000); }
        }
    }

    // ---- Wi-Fi
    static class Pin implements X509TrustManager {  // only the Mac this tablet was paired with
        final String cert;
        Pin(String cert) { this.cert = cert; }
        @Override public void checkClientTrusted(X509Certificate[] c, String a) throws CertificateException { throw new CertificateException(); }
        @Override public void checkServerTrusted(X509Certificate[] c, String a) throws CertificateException {
            try {
                String got = Base64.encodeToString(MessageDigest.getInstance("SHA-256").digest(c[0].getEncoded()), Base64.NO_WRAP);
                if (cert.isEmpty() || !cert.equals(got)) throw new CertificateException("not the paired Mac");
            } catch (java.security.NoSuchAlgorithmException e) { throw new CertificateException(e); }
        }
        @Override public X509Certificate[] getAcceptedIssuers() { return new X509Certificate[0]; }
    }

    SSLContext tls;
    String tlsFor = "";

    synchronized SSLContext context() throws IOException {
        String cert = store.getString("cert", "");
        if (cert.isEmpty()) throw new IOException("not paired");
        if (!cert.equals(tlsFor)) {
            try {
                tls = SSLContext.getInstance("TLS");
                tls.init(null, new TrustManager[] { new Pin(cert) }, null);
                tlsFor = cert;
            } catch (java.security.GeneralSecurityException e) { throw new IOException(e); }
        }
        return tls;
    }

    Socket dial(String to, String what) throws IOException {
        SSLContext c = context();
        Socket raw = new Socket();
        try {
            raw.connect(new InetSocketAddress(to, 8790), 1500);
            raw.setSoTimeout(6000);
            SSLSocket s = (SSLSocket) c.getSocketFactory().createSocket(raw, to, 8790, true);
            s.startHandshake();  // checks the certificate before the key is sent
            s.getOutputStream().write((store.getString("key", "") + " " + what + "\n").getBytes());
            s.setSoTimeout(0);
            return s;
        } catch (IOException e) { shut(raw); throw e; }
    }

    List<String> candidates() {
        List<String> l = new ArrayList<>();
        if (!host.isEmpty()) l.add(host);
        try { JSONArray a = new JSONArray(store.getString("hosts", "[]")); for (int i = 0; i < a.length(); i++) if (!l.contains(a.getString(i))) l.add(a.getString(i)); } catch (JSONException e) { }
        l.add("127.0.0.1");
        return l;
    }

    /** The Mac got another address: who on this Wi-Fi network answers on our port? */
    String search() {
        AtomicReference<String> found = new AtomicReference<>();
        ExecutorService pool = Executors.newFixedThreadPool(32);
        try {
            for (NetworkInterface n : Collections.list(NetworkInterface.getNetworkInterfaces())) {
                if (!n.isUp() || n.isLoopback() || !n.getName().matches("(s?wlan|ap).*")) continue;
                for (InterfaceAddress a : n.getInterfaceAddresses()) {
                    if (!(a.getAddress() instanceof Inet4Address)) continue;
                    byte[] ip = a.getAddress().getAddress();
                    for (int i = 1; i < 255; i++) {
                        if (i == (ip[3] & 255)) continue;
                        String to = (ip[0] & 255) + "." + (ip[1] & 255) + "." + (ip[2] & 255) + "." + i;
                        pool.execute(() -> {
                            if (found.get() != null) return;
                            Socket s = new Socket();
                            try { s.connect(new InetSocketAddress(to, 8790), 500); } catch (IOException e) { return; } finally { shut(s); }
                            try { shut(dial(to, "hello")); found.compareAndSet(null, to); } catch (IOException e) { }
                        });
                    }
                }
            }
        } catch (IOException e) { }
        pool.shutdown();
        try { pool.awaitTermination(15, TimeUnit.SECONDS); } catch (InterruptedException e) { Thread.currentThread().interrupt(); }
        return found.get();
    }

    void control() {
        int misses = 0;
        while (true) {
            for (String to : candidates()) {
                try (Socket s = dial(to, "control")) {
                    converse(s, to);
                } catch (IOException | JSONException | RuntimeException e) { }
                if (wifi) { wifi = false; misses = 0; break; }
            }
            if (blue.ready()) try (Socket s = blue.open("control")) { converse(s, null); } catch (IOException | JSONException | RuntimeException e) { }
            if (misses++ % 6 == 2 && !store.getString("cert", "").isEmpty()) { String to = search(); if (to != null) host = to; }
            nap(misses < 3 ? 1000 : 5000);
        }
    }

    /** Answers the Mac until the line drops. to: its Wi-Fi address, null over Bluetooth. */
    void converse(Socket s, String to) throws IOException, JSONException {
        s.setSoTimeout(15000);  // the Mac asks something every 4 s
        BufferedReader in = new BufferedReader(new InputStreamReader(s.getInputStream(), "UTF-8"));
        for (String line; (line = in.readLine()) != null; ) {
            if (to != null && !wifi) { host = to; wifi = true; store.edit().putString("host", to).apply(); }
            s.getOutputStream().write((answer(new JSONObject(line)) + "\n").getBytes("UTF-8"));
        }
    }

    JSONObject answer(JSONObject q) throws JSONException {
        JSONObject a = new JSONObject().put("id", q.optInt("id"));
        switch (q.optString("do")) {
            case "open": return a.put("ok", open(q.optString("what")));
            case "tcp": return a.put("tcp", receiver());
            case "relay":
                run(() -> {
                    Socket near = new Socket();
                    try { near.connect(new InetSocketAddress("127.0.0.1", RECEIVER), 2000); join(near, dial(host, "relay")); } catch (IOException e) { shut(near); }
                });
                return a.put("ok", true);
            default:
                Intent b = app.registerReceiver(null, new IntentFilter(Intent.ACTION_BATTERY_CHANGED));
                if (b != null) a.put("battery", b.getIntExtra(BatteryManager.EXTRA_LEVEL, 0)).put("charging", b.getIntExtra(BatteryManager.EXTRA_PLUGGED, 0) != 0).put("temp", b.getIntExtra(BatteryManager.EXTRA_TEMPERATURE, 0) / 10.0);
                return a.put("model", Build.MANUFACTURER + " " + Build.MODEL);
        }
    }

    boolean open(String what) {  // a fixed list: the Mac cannot start anything else
        Intent i = null;
        if ("receiver".equals(what)) i = app.getPackageManager().getLaunchIntentForPackage("com.bettercast.receiver");
        else if ("deskbuddy".equals(what)) i = new Intent(app, MainActivity.class);
        else if ("settings".equals(what)) i = new Intent(android.provider.Settings.ACTION_SETTINGS);
        else if ("home".equals(what)) i = new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_HOME);
        else if ("browser".equals(what)) i = new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_APP_BROWSER);
        if (i == null) return false;
        try { app.startActivity(i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)); return true; } catch (RuntimeException e) { return false; }
    }

    /** BetterCast's port on this tablet: the lines of /proc/net/tcp that mention it. */
    static String receiver() {
        StringBuilder b = new StringBuilder();
        for (String f : new String[] { "/proc/net/tcp", "/proc/net/tcp6" }) {
            try (BufferedReader r = new BufferedReader(new FileReader(f))) {
                for (String line; (line = r.readLine()) != null; ) if (line.contains(":CA6C ")) b.append(line).append('\n');
            } catch (IOException e) { }
        }
        return b.toString();
    }
}
