package org.deskbuddy.app;

import android.bluetooth.BluetoothAdapter;
import android.bluetooth.BluetoothServerSocket;
import android.bluetooth.BluetoothSocket;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.io.IOException;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.ServerSocket;
import java.net.Socket;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.zip.Deflater;
import java.util.zip.DeflaterOutputStream;
import java.util.zip.InflaterInputStream;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

/**
 * The way to the Mac without cable or Wi-Fi. The Mac (deskbuddy.app --bluetooth) calls this paired tablet; both prove they know
 * the key from /pair, then all connections share the one Bluetooth channel as compressed frames: type, stream, length, bytes.
 */
class Blue {
    static final UUID SERVICE = UUID.fromString("6b0f3c52-8d1e-4a57-9c1b-de5cb0dd7001");
    static final int OPEN = 1, DATA = 2, CLOSE = 3;
    final Link link;
    final Map<Integer, Socket> streams = new ConcurrentHashMap<>();
    volatile DataOutputStream out;
    int next;

    Blue(Link link) { this.link = link; Link.run(this::serve); }

    static String name() {
        BluetoothAdapter a = BluetoothAdapter.getDefaultAdapter();
        return a == null || a.getName() == null ? "" : a.getName();
    }

    boolean ready() { return out != null; }

    void serve() {
        while (true) {
            BluetoothAdapter a = BluetoothAdapter.getDefaultAdapter();
            String key = link.store.getString("key", "");
            if (a == null || !a.isEnabled() || key.isEmpty()) { Link.nap(5000); continue; }
            try (BluetoothServerSocket server = a.listenUsingRfcommWithServiceRecord("deskbuddy", SERVICE); BluetoothSocket s = server.accept()) {
                talk(s, key);
            } catch (IOException | java.security.GeneralSecurityException | RuntimeException e) { }
            out = null;
            for (Socket s : streams.values()) Link.shut(s);
            streams.clear();
            Link.nap(1000);
        }
    }

    static byte[] sign(String key, String who, byte[] nonce) throws java.security.GeneralSecurityException {
        Mac m = Mac.getInstance("HmacSHA256");
        m.init(new SecretKeySpec(key.getBytes(), "HmacSHA256"));
        m.update(who.getBytes());
        return m.doFinal(nonce);
    }

    void talk(BluetoothSocket s, String key) throws IOException, java.security.GeneralSecurityException {
        byte[] mine = new byte[16], theirs = new byte[16], proof = new byte[32];
        new SecureRandom().nextBytes(mine);
        DataInputStream raw = new DataInputStream(s.getInputStream());
        s.getOutputStream().write(mine);
        raw.readFully(proof);
        raw.readFully(theirs);
        if (!MessageDigest.isEqual(proof, sign(key, "mac", mine))) return;
        s.getOutputStream().write(sign(key, "tablet", theirs));
        out = new DataOutputStream(new DeflaterOutputStream(s.getOutputStream(), new Deflater(6), 4096, true));
        DataInputStream in = new DataInputStream(new InflaterInputStream(raw));
        while (true) {
            int type = in.readUnsignedByte(), id = in.readUnsignedShort(), n = in.readInt();
            if (n < 0 || n > 1 << 20) return;
            byte[] data = new byte[n];
            in.readFully(data);
            Socket to = streams.get(id);
            if (to == null) continue;
            if (type == DATA) try { to.getOutputStream().write(data); } catch (IOException e) { Link.shut(to); }
            else if (type == CLOSE) { streams.remove(id); Link.shut(to); }
        }
    }

    synchronized void send(int type, int id, byte[] data, int n) throws IOException {
        DataOutputStream o = out;
        if (o == null) throw new IOException("no Bluetooth");
        byte[] f = new byte[7 + n];
        f[0] = (byte) type; f[1] = (byte) (id >> 8); f[2] = (byte) id;
        f[3] = (byte) (n >> 24); f[4] = (byte) (n >> 16); f[5] = (byte) (n >> 8); f[6] = (byte) n;
        System.arraycopy(data, 0, f, 7, n);
        o.write(f);
        o.flush();
    }

    /** A new stream to the Mac, as an ordinary socket. */
    Socket open(String kind) throws IOException {
        Socket near = new Socket(), far;
        try (ServerSocket s = new ServerSocket(0, 1, InetAddress.getByName("127.0.0.1"))) {
            near.connect(new InetSocketAddress("127.0.0.1", s.getLocalPort()), 1000);
            far = s.accept();
            if (far.getPort() != near.getLocalPort()) { Link.shut(far, near); throw new IOException("somebody else"); }
        }
        far.setTcpNoDelay(true);
        int id;
        synchronized (this) { do next = next % 60000 + 1; while (streams.containsKey(next)); id = next; streams.put(id, far); }
        byte[] k = kind.getBytes();
        try { send(OPEN, id, k, k.length); } catch (IOException e) { streams.remove(id); Link.shut(far, near); throw e; }
        Link.run(() -> {
            byte[] buf = new byte[16384];
            try { for (int n; (n = far.getInputStream().read(buf)) >= 0; ) send(DATA, id, buf, n); } catch (IOException e) { }
            if (streams.remove(id) != null) try { send(CLOSE, id, new byte[0], 0); } catch (IOException e) { }
            Link.shut(far);
        });
        return near;
    }
}
