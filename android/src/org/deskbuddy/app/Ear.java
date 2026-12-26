package org.deskbuddy.app;

import android.media.AudioFormat;
import android.media.AudioRecord;
import android.media.MediaRecorder;
import android.util.Base64;
import java.io.ByteArrayOutputStream;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;

/** The microphone: cuts out a sentence (starts at speech, ends at a short silence) and hands it to the page as a WAV. */
class Ear {
    static final int RATE = 16000, FRAME = 480;  // 30 ms
    final Device device;
    volatile int run;  // goes up at every start and stop: an older thread sees that it is over, and the next one waits for its microphone

    Ear(Device device) { this.device = device; }

    void start(boolean always) { int mine = ++run; Link.run(() -> { synchronized (this) { record(mine, always); } }); }
    void stop() { run++; }

    volatile int let_go;  // the hold() that has ended
    /** Dictation: everything from now until release(), at most a minute. The page gets onLevel(0..1, seconds), then onDictated(base64 WAV). */
    void hold() { int mine = ++run; Link.run(() -> { synchronized (this) { dictate(mine); } }); }
    void release() { let_go = run; }

    static AudioRecord open() {
        int size = Math.max(AudioRecord.getMinBufferSize(RATE, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT), FRAME * 20);
        return new AudioRecord(MediaRecorder.AudioSource.VOICE_RECOGNITION, RATE, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT, size);
    }

    void dictate(int mine) {
        AudioRecord mic = null;
        ByteArrayOutputStream said = new ByteArrayOutputStream();
        try {
            mic = open();
            mic.startRecording();
            short[] f = new short[FRAME];
            double peak = 0;
            for (int n = 1; run == mine && let_go != mine && n <= 60 * RATE / FRAME; n++) {
                if (mic.read(f, 0, FRAME) != FRAME) break;
                add(said, f);
                double sum = 0;
                for (short v : f) sum += (double) v * v;
                peak = Math.max(peak, Math.min(1, Math.sqrt(sum / FRAME) / 3277));  // the scale of phone/dictation.py
                if (n % 5 == 0) { tell("window.onLevel&&onLevel(" + Math.round(peak * 100) / 100.0 + "," + n * FRAME / (double) RATE + ")"); peak = 0; }
            }
        } catch (RuntimeException e) { said.reset(); }
        finally { if (mic != null) mic.release(); }
        if (run == mine) tell("window.onDictated&&onDictated('" + (said.size() == 0 ? "" : wav(said.toByteArray())) + "')");
    }

    void tell(String js) { device.ui.post(() -> { if (device.app.web != null) device.app.web.evaluateJavascript(js, null); }); }

    void record(int mine, boolean always) {
        AudioRecord mic = null;
        try {
            mic = open();
            mic.startRecording();
            short[] f = new short[FRAME];
            short[][] before = new short[12][];  // the 360 ms before speech is noticed
            double noise = 150;
            ByteArrayOutputStream said = null;
            int loud = 0, quiet = 0, waited = 0, n = 0;
            while (run == mine) {
                if (mic.read(f, 0, FRAME) != FRAME) break;
                double sum = 0;
                for (short v : f) sum += (double) v * v;
                double rms = Math.sqrt(sum / FRAME);
                boolean speech = rms > Math.max(350, noise * 3);
                if (said == null) {
                    noise = noise * 0.95 + Math.min(rms, 2000) * 0.05;
                    before[n++ % before.length] = f.clone();
                    loud = speech ? loud + 1 : 0;
                    if (loud >= 4) {
                        said = new ByteArrayOutputStream();
                        for (int i = 0; i < before.length; i++) { short[] b = before[(n + i) % before.length]; if (b != null) add(said, b); }
                        quiet = 0;
                        tell("window.onHearing&&onHearing(1)");
                    } else if (!always && ++waited > 200) { tell("window.onHeard&&onHeard('')"); break; }  // 6 s of nothing
                } else {
                    add(said, f);
                    quiet = speech ? 0 : quiet + 1;
                    if (quiet > 28 || said.size() > RATE * 2 * 12) {  // 0.85 s of silence, or 12 s
                        if (run != mine) break;
                        tell("window.onHeard&&onHeard('" + wav(said.toByteArray()) + "')");
                        if (!always) break;
                        said = null; loud = 0; n = 0; before = new short[12][];
                    }
                }
            }
        } catch (RuntimeException e) { tell("window.onHeard&&onHeard('')"); }
        finally { if (mic != null) mic.release(); }
    }

    static void add(ByteArrayOutputStream o, short[] f) {
        ByteBuffer b = ByteBuffer.allocate(f.length * 2).order(ByteOrder.LITTLE_ENDIAN);
        for (short v : f) b.putShort(v);
        o.write(b.array(), 0, b.capacity());
    }

    static String wav(byte[] pcm) {
        ByteBuffer b = ByteBuffer.allocate(44 + pcm.length).order(ByteOrder.LITTLE_ENDIAN);
        b.put("RIFF".getBytes()).putInt(36 + pcm.length).put("WAVEfmt ".getBytes()).putInt(16).putShort((short) 1).putShort((short) 1)
            .putInt(RATE).putInt(RATE * 2).putShort((short) 2).putShort((short) 16).put("data".getBytes()).putInt(pcm.length).put(pcm);
        return Base64.encodeToString(b.array(), Base64.NO_WRAP);
    }
}
