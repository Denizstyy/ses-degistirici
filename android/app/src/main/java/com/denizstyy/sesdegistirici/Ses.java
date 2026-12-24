package com.denizstyy.sesdegistirici;

import android.annotation.SuppressLint;
import android.media.AudioAttributes;
import android.media.AudioFormat;
import android.media.AudioRecord;
import android.media.AudioTrack;
import android.media.MediaCodec;
import android.media.MediaCodecInfo;
import android.media.MediaFormat;
import android.media.MediaMuxer;
import android.media.MediaRecorder;
import android.os.Process;

import java.io.FileDescriptor;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.util.Arrays;

/** Mikrofon, hoparlör ve kayıt. Aynı anda tek iş yapar: kayıt, oynatma, canlı ya da ölçüm. */
final class Ses {
    static final int HIZ = 48000;
    static final String BOS = "bos", KAYIT = "kayit", OYNAT = "oynat", CANLI = "canli", OLC = "olc";
    private static final int H = Isleyici.H;
    private static final int EN_UZUN = HIZ * 180;          // 3 dakika

    volatile Ayar ayar = new Ayar();
    volatile String is = BOS;
    volatile String mesaj = "";
    volatile double seviye;
    volatile double olculen;                               // son ölçüm, Hz
    volatile int uzunluk;                                  // kaydın örnek sayısı
    volatile int konum;                                    // oynatma konumu
    private volatile boolean dur;
    private short[] kayit = new short[0];
    private Thread isParcasi;

    synchronized void baslat(final String yeni) {
        durdur();
        if (OYNAT.equals(yeni) && uzunluk == 0) return;
        dur = false;
        mesaj = "";
        is = yeni;
        isParcasi = new Thread(() -> {
            Process.setThreadPriority(Process.THREAD_PRIORITY_URGENT_AUDIO);
            try {
                if (OYNAT.equals(yeni)) oynat();
                else dinle(yeni);
            } catch (Exception e) {
                mesaj = CANLI.equals(yeni) || OYNAT.equals(yeni)
                        ? "Ses açılamadı. Başka bir uygulama sesi kullanıyor olabilir."
                        : "Mikrofon açılamadı. Başka bir uygulama kullanıyor olabilir.";
            } finally {
                seviye = 0;
                is = BOS;
            }
        }, "ses");
        isParcasi.start();
    }

    synchronized void durdur() {
        dur = true;
        if (isParcasi != null) {
            try {
                isParcasi.join(2000);
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            }
            isParcasi = null;
        }
    }

    private static AudioTrack cikisAc() {
        int en = AudioTrack.getMinBufferSize(HIZ, AudioFormat.CHANNEL_OUT_MONO, AudioFormat.ENCODING_PCM_16BIT);
        return new AudioTrack.Builder()
                .setAudioAttributes(new AudioAttributes.Builder()
                        .setUsage(AudioAttributes.USAGE_MEDIA)
                        .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build())
                .setAudioFormat(new AudioFormat.Builder()
                        .setEncoding(AudioFormat.ENCODING_PCM_16BIT)
                        .setSampleRate(HIZ)
                        .setChannelMask(AudioFormat.CHANNEL_OUT_MONO).build())
                .setBufferSizeInBytes(Math.max(en, H * 4))
                .setPerformanceMode(AudioTrack.PERFORMANCE_MODE_LOW_LATENCY)
                .build();
    }

    @SuppressLint("MissingPermission")                     // izin MainActivity'de alınır
    private void dinle(String tur) {
        boolean canli = CANLI.equals(tur), olc = OLC.equals(tur);
        int en = AudioRecord.getMinBufferSize(HIZ, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT);
        AudioRecord mik = new AudioRecord(MediaRecorder.AudioSource.MIC, HIZ, AudioFormat.CHANNEL_IN_MONO,
                AudioFormat.ENCODING_PCM_16BIT, Math.max(en, canli ? H * 4 : HIZ));
        AudioTrack cikis = null;
        try {
            if (mik.getState() != AudioRecord.STATE_INITIALIZED) throw new IllegalStateException();
            short[] blok = new short[H], yazilan = new short[canli ? 0 : HIZ * 10];
            double[] x = new double[H];
            Isleyici isleyici = new Isleyici(HIZ);
            int say = 0, sinir = olc ? HIZ * 5 : EN_UZUN;
            if (canli) {
                cikis = cikisAc();
                cikis.play();
            }
            mik.startRecording();
            while (!dur && (canli || say + H <= sinir)) {
                int n = 0;
                while (n < H) {
                    int o = mik.read(blok, n, H - n);
                    if (o <= 0) throw new IllegalStateException();
                    n += o;
                }
                seviyeOlc(blok);
                if (canli) {
                    for (int i = 0; i < H; i++) x[i] = blok[i] / 32768.0;
                    isleyici.isle(x, ayar);
                    for (int i = 0; i < H; i++) blok[i] = (short) (x[i] * 32767);
                    if (cikis.write(blok, 0, H) < 0) throw new IllegalStateException();
                } else {
                    if (say + H > yazilan.length) yazilan = Arrays.copyOf(yazilan, yazilan.length * 2);
                    System.arraycopy(blok, 0, yazilan, say, H);
                    say += H;
                    if (!olc) {
                        kayit = yazilan;
                        uzunluk = say;
                    }
                }
            }
            if (olc && !dur) {
                olculen = Isleyici.perdeOlc(yazilan, say, HIZ);
                if (olculen == 0) mesaj = "Yeterince ses duyamadım. Tekrar dene ve 5 saniye boyunca konuş.";
            }
            if (KAYIT.equals(tur) && !dur) mesaj = "En uzun kayıt 3 dakika.";
        } finally {
            mik.release();
            if (cikis != null) cikis.release();
        }
    }

    private void oynat() throws InterruptedException {
        AudioTrack cikis = cikisAc();
        try {
            Isleyici isleyici = new Isleyici(HIZ);
            double[] x = new double[H];
            short[] blok = new short[H], kaynak = kayit;
            int son = uzunluk;
            cikis.play();
            // Kaydın ardından yankı kuyruğu için yarım saniye daha
            for (int b = 0; b < son + HIZ / 2 && !dur; b += H) {
                for (int i = 0; i < H; i++) x[i] = b + i < son ? kaynak[b + i] / 32768.0 : 0;
                isleyici.isle(x, ayar);
                for (int i = 0; i < H; i++) blok[i] = (short) (x[i] * 32767);
                if (cikis.write(blok, 0, H) < 0) throw new IllegalStateException();
                seviyeOlc(blok);
                konum = Math.min(b, son);
            }
            if (!dur) {
                cikis.stop();
                Thread.sleep(150);
            }
        } finally {
            konum = 0;
            cikis.release();
        }
    }

    private void seviyeOlc(short[] b) {
        int en = 0;
        for (short v : b) en = Math.max(en, Math.abs(v));
        seviye = Math.max(en / 32768.0, seviye * 0.85);
    }

    /** Kaydı seçili ayarla işleyip AAC (.m4a) olarak yazar. */
    void disaAktar(FileDescriptor hedef) throws IOException {
        Ayar a = ayar;
        short[] kaynak = kayit;
        int son = uzunluk;
        int toplam = son + (a.yanki > 0 || a.mekan > 0 ? HIZ : 0);
        Isleyici isleyici = new Isleyici(HIZ);
        double[] x = new double[H];

        MediaFormat bicim = MediaFormat.createAudioFormat(MediaFormat.MIMETYPE_AUDIO_AAC, HIZ, 1);
        bicim.setInteger(MediaFormat.KEY_AAC_PROFILE, MediaCodecInfo.CodecProfileLevel.AACObjectLC);
        bicim.setInteger(MediaFormat.KEY_BIT_RATE, 128000);
        bicim.setInteger(MediaFormat.KEY_MAX_INPUT_SIZE, 16384);
        MediaCodec kodlayici = MediaCodec.createEncoderByType(MediaFormat.MIMETYPE_AUDIO_AAC);
        MediaMuxer kap = null;
        try {
            kodlayici.configure(bicim, null, null, MediaCodec.CONFIGURE_FLAG_ENCODE);
            kodlayici.start();
            kap = new MediaMuxer(hedef, MediaMuxer.OutputFormat.MUXER_OUTPUT_MPEG_4);
            MediaCodec.BufferInfo bilgi = new MediaCodec.BufferInfo();
            int iz = -1, okunan = 0, yazilan = 0;
            boolean girisBitti = false, bitti = false;
            while (!bitti) {
                if (!girisBitti) {
                    int g = kodlayici.dequeueInputBuffer(10000);
                    if (g >= 0) {
                        ByteBuffer tampon = kodlayici.getInputBuffer(g);
                        tampon.clear();
                        tampon.order(ByteOrder.nativeOrder());
                        int say = 0;
                        while (yazilan + say < toplam && tampon.remaining() >= H * 2) {
                            for (int i = 0; i < H; i++, okunan++) x[i] = okunan < son ? kaynak[okunan] / 32768.0 : 0;
                            isleyici.isle(x, a);
                            if (okunan <= Isleyici.GECIKME) continue;   // işleyicinin gecikmesini kırp
                            for (int i = 0; i < H; i++) tampon.putShort((short) (x[i] * 32767));
                            say += H;
                        }
                        girisBitti = yazilan + say >= toplam;
                        kodlayici.queueInputBuffer(g, 0, say * 2, yazilan * 1000000L / HIZ,
                                girisBitti ? MediaCodec.BUFFER_FLAG_END_OF_STREAM : 0);
                        yazilan += say;
                    }
                }
                int c = kodlayici.dequeueOutputBuffer(bilgi, 10000);
                if (c == MediaCodec.INFO_OUTPUT_FORMAT_CHANGED) {
                    iz = kap.addTrack(kodlayici.getOutputFormat());
                    kap.start();
                } else if (c >= 0) {
                    boolean yapilandirma = (bilgi.flags & MediaCodec.BUFFER_FLAG_CODEC_CONFIG) != 0;
                    if (bilgi.size > 0 && !yapilandirma) kap.writeSampleData(iz, kodlayici.getOutputBuffer(c), bilgi);
                    bitti = (bilgi.flags & MediaCodec.BUFFER_FLAG_END_OF_STREAM) != 0;
                    kodlayici.releaseOutputBuffer(c, false);
                }
            }
            kap.stop();
        } finally {
            kodlayici.release();
            if (kap != null) kap.release();
        }
    }
}
