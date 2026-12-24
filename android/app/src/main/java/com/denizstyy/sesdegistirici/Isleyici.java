package com.denizstyy.sesdegistirici;

import java.util.Arrays;
import java.util.Random;

/**
 * ses_degistirici.py içindeki Isleyici'nin Java karşılığı; H örneklik bloklar işler.
 * Android'e bağımlı değildir, testler/test.py iki sürümün aynı sesi ürettiğini denetler.
 */
public final class Isleyici {
    public static final int N = 2048, H = 512, GECIKME = N - H;
    private static final int M = N / 2 + 1;

    private static final class Hat {
        final double[] b;
        int i;
        Hat(double ornek) { b = new double[Math.max((int) ornek, H)]; }
    }

    private final double hiz;
    private final double[] pencere = new double[N], giris = new double[N], cikis = new double[N];
    private final double[] sonFaz = new double[M], sentez = new double[M];
    private final double[] telsiz = new double[M], fKhz = new double[M], nefesF = new double[M];
    private final double[] re = new double[N], im = new double[N];
    private final double[] gen = new double[M], faz = new double[M], fark = new double[M];
    private final double[] duz = new double[M], zarf = new double[M], zarf2 = new double[M];
    private final double[] duz2 = new double[M], faz2 = new double[M];
    private final double[] xr = new double[M], xi = new double[M];
    private final int[] tepe = new int[M], yeni = new int[M], alt = new int[M], ust = new int[M];
    private final Fft fft = new Fft(N);
    private final Random rastgele = new Random();
    private final int lif;
    private long t;
    private double kapiK = 1;
    private int kapiAcik;
    private final Hat yanki;
    private final Hat[] tarak, gecir;
    private static final double[] GERI = {0.84, 0.82, 0.80, 0.78};

    public Isleyici(double hiz) {
        this.hiz = hiz;
        lif = (int) (hiz / 530);
        for (int i = 0; i < N; i++) pencere[i] = Math.sqrt(0.5 - 0.5 * Math.cos(2 * Math.PI * i / N));
        for (int k = 0; k < M; k++) {
            double f = k * hiz / N;
            telsiz[k] = 1 / (1 + Math.pow(350 / Math.max(f, 1), 8)) / (1 + Math.pow(f / 3200, 10));
            fKhz[k] = Math.max(f, 100) / 1000;
            nefesF[k] = Math.min(Math.max(f / 2500, 0.1), 1);
        }
        yanki = new Hat(0.28 * hiz);
        tarak = new Hat[]{new Hat(0.0297 * hiz), new Hat(0.0371 * hiz), new Hat(0.0411 * hiz), new Hat(0.0437 * hiz)};
        gecir = new Hat[]{new Hat(0.0127 * hiz), new Hat(0.0173 * hiz)};
    }

    private void kapi(double[] x, double esik) {
        double hedef = 1;
        if (esik > 0) {
            double top = 0;
            for (double v : x) top += v * v;
            double db = 20 * Math.log10(Math.sqrt(top / H) + 1e-9);
            if (db > -70 + 40 * esik) kapiAcik = (int) (0.2 * hiz / H);
            else if (kapiAcik > 0) kapiAcik--;
            hedef = kapiAcik > 0 ? 1 : 0;
        }
        double son = kapiK + (hedef - kapiK) * (hedef > 0 ? 0.7 : 0.15);
        for (int i = 0; i < H; i++) x[i] *= kapiK + (son - kapiK) * i / (H - 1);
        kapiK = son;
    }

    private void spektrum(Ayar a) {
        for (int i = 0; i < N; i++) {
            int j = (i + N / 2) % N;                    // pencerenin ortası sıfır fazda
            re[i] = giris[j] * pencere[j];
            im[i] = 0;
        }
        fft.donustur(re, im, false);
        for (int k = 0; k < M; k++) {
            xr[k] = re[k];
            xi[k] = im[k];
            gen[k] = Math.hypot(re[k], im[k]);
            faz[k] = Math.atan2(im[k], re[k]);
            fark[k] = faz[k] - sonFaz[k] - 2 * Math.PI * H / N * k;
            sonFaz[k] = faz[k];
        }
        double[] cikFaz = faz;
        if (a.kip != Ayar.NORMAL || Math.abs(a.perde) > 0.01 || Math.abs(a.tini) > 0.01
                || a.nefes > 0 || a.parlak != 0) {
            // Zarf (ağız/boğaz rezonansı) ile kaynağı (ses telleri) ayır
            for (int k = 0; k < M; k++) re[k] = Math.log(gen[k] + 1e-7);
            for (int k = M; k < N; k++) re[k] = re[N - k];
            Arrays.fill(im, 0);
            fft.donustur(re, im, true);
            Arrays.fill(re, lif + 1, N - lif, 0);
            Arrays.fill(im, 0);
            fft.donustur(re, im, false);
            double enerji = 0;
            for (int k = 0; k < M; k++) {
                zarf[k] = Math.exp(re[k]);
                duz[k] = gen[k] / zarf[k];
                enerji += gen[k] * gen[k];
            }
            double tini = a.tini;
            double[] kaynak = duz;
            if (a.kip != Ayar.NORMAL) {
                tini += a.perde * 0.5;
                Arrays.fill(duz, 1);
                for (int k = 0; k < M; k++)
                    faz2[k] = a.kip == Ayar.ROBOT ? 0 : (rastgele.nextDouble() * 2 - 1) * Math.PI;
                cikFaz = faz2;
            } else if (Math.abs(a.perde) > 0.01) {
                perde(Math.pow(2, a.perde / 12));
                kaynak = duz2;
                cikFaz = faz2;
            }
            double oran = Math.pow(2, tini / 12), toplam = 0;
            for (int k = 0; k < M; k++) {
                double p = k / oran;
                int q = (int) p;
                double z = p > M - 1 ? 0 : q >= M - 1 ? zarf[M - 1] : zarf[q] + (zarf[q + 1] - zarf[q]) * (p - q);
                if (a.parlak != 0) z *= Math.pow(fKhz[k], a.parlak);
                xr[k] = kaynak[k] * Math.cos(cikFaz[k]);
                xi[k] = kaynak[k] * Math.sin(cikFaz[k]);
                if (a.nefes > 0) {
                    double g = nefesF[k] * a.nefes, s = 1 - 0.5 * a.nefes;
                    xr[k] = xr[k] * s + rastgele.nextGaussian() * g;
                    xi[k] = xi[k] * s + rastgele.nextGaussian() * g;
                }
                xr[k] *= z;
                xi[k] *= z;
                toplam += xr[k] * xr[k] + xi[k] * xi[k];
            }
            double olcek = Math.sqrt(enerji / (toplam + 1e-12)) * (a.kip == Ayar.FISILTI ? 1.6 : 1);
            for (int k = 0; k < M; k++) {
                xr[k] *= olcek;
                xi[k] *= olcek;
            }
        }
        System.arraycopy(cikFaz, 0, sentez, 0, M);
        for (int k = 0; k < M; k++) {
            double s = a.telsiz ? telsiz[k] : 1;
            re[k] = xr[k] * s;
            im[k] = k == 0 || k == M - 1 ? 0 : xi[k] * s;
        }
        for (int k = M; k < N; k++) {
            re[k] = re[N - k];
            im[k] = -im[N - k];
        }
        fft.donustur(re, im, true);
        for (int i = 0; i < N; i++) cikis[i] += re[(i + N / 2) % N] * pencere[i] * (2.0 * H / N);
    }

    /** Tepe kilitli faz vokoderi: duz/faz -> duz2/faz2 */
    private void perde(double r) {
        int n = 0, onceki = -1;
        for (int k = 2; k < M - 2; k++) {
            if (gen[k] > gen[k - 1] && gen[k] >= gen[k + 1] && gen[k] > gen[k - 2] && gen[k] >= gen[k + 2]) {
                int altSinir = onceki < 0 ? 0 : (onceki + k) / 2 + 1;
                if (onceki >= 0 && n > 0 && tepe[n - 1] == onceki) ust[n - 1] = (onceki + k) / 2;
                onceki = k;
                int y = (int) Math.rint(k * r);
                if (y < M) {
                    tepe[n] = k;
                    yeni[n] = y;
                    alt[n] = altSinir;
                    ust[n++] = M - 1;
                }
            }
        }
        if (n == 0) {
            Arrays.fill(duz2, 0);
            System.arraycopy(faz, 0, faz2, 0, M);
            return;
        }
        int i = 0;
        for (int k = 0; k < M; k++) {
            while (i < n - 1 && (yeni[i] + yeni[i + 1]) / 2.0 < k) i++;
            int p = tepe[i], s = p + k - yeni[i];
            boolean gecerli = s >= alt[i] && s <= ust[i];
            s = Math.min(Math.max(s, 0), M - 1);
            double f = fark[p] - 2 * Math.PI * Math.rint(fark[p] / (2 * Math.PI));
            double gercek = p + f * N / (2 * Math.PI * H);
            double y = sentez[yeni[i]] + 2 * Math.PI * H / N * gercek * r + faz[s] - faz[p];
            faz2[k] = y - 2 * Math.PI * Math.rint(y / (2 * Math.PI));
            duz2[k] = gecerli ? duz[s] : 0;
        }
    }

    /** x: H örnek (-1..1), yerinde işlenir. */
    public void isle(double[] x, Ayar a) {
        double kaz = Math.pow(10, a.kazanc / 20);
        for (int i = 0; i < H; i++) x[i] *= kaz;
        kapi(x, a.kapi);
        System.arraycopy(giris, H, giris, 0, N - H);
        System.arraycopy(x, 0, giris, N - H, H);
        System.arraycopy(cikis, H, cikis, 0, N - H);
        Arrays.fill(cikis, N - H, N, 0);
        spektrum(a);
        double boz = 1 + 24 * a.bozulma, bozOlcek = Math.pow(boz, 0.65);
        for (int i = 0; i < H; i++) {
            double y = cikis[i];
            if (a.metal > 0)
                y = y * (1 - a.metal) + y * Math.sin(2 * Math.PI * 70 * ((t + i) / hiz)) * a.metal * 1.4;
            if (a.bozulma > 0) y = Math.tanh(y * boz) / bozOlcek;
            double d = yanki.b[yanki.i];
            yanki.b[yanki.i] = y * a.yanki + d * 0.45;
            yanki.i = (yanki.i + 1) % yanki.b.length;
            y += d * 0.8;
            double top = 0, g = y * a.mekan;
            for (int j = 0; j < tarak.length; j++) {
                Hat h = tarak[j];
                d = h.b[h.i];
                h.b[h.i] = g + d * GERI[j];
                h.i = (h.i + 1) % h.b.length;
                top += d * 0.16;
            }
            for (Hat h : gecir) {
                d = h.b[h.i];
                double v = top + d * 0.6;
                h.b[h.i] = v;
                h.i = (h.i + 1) % h.b.length;
                top = d - v * 0.6;
            }
            y += top;
            double b = Math.abs(y);
            x[i] = b > 0.7 ? Math.signum(y) * (0.7 + 0.3 * Math.tanh((b - 0.7) / 0.3)) : y;
        }
        t = (t + H) % (long) (hiz * 60);
    }

    /** Konuşmanın ortanca perdesi (Hz); yeterli sesli bölüm yoksa 0. */
    public static double perdeOlc(short[] x, int uzunluk, double hiz) {
        int n = (int) (hiz * 0.05), boy = 4096;
        while (boy < 2 * n) boy *= 2;
        int alt = (int) (hiz / 450), ust = (int) (hiz / 65);
        Fft f = new Fft(boy);
        double[] pen = new double[n], r = new double[boy], m = new double[boy], duzelt = new double[ust + 1];
        for (int i = 0; i < n; i++) r[i] = pen[i] = 0.5 - 0.5 * Math.cos(2 * Math.PI * i / (n - 1));
        ozilinti(f, r, m);
        for (int i = 0; i <= ust; i++) duzelt[i] = r[i] / r[0];
        double top = 0;
        for (int i = 0; i < uzunluk; i++) top += (x[i] / 32768.0) * (x[i] / 32768.0);
        double esik = Math.max(0.003, 0.3 * Math.sqrt(top / Math.max(uzunluk, 1)));
        double[] bulunan = new double[uzunluk / (n / 2) + 1];
        int say = 0;
        for (int b = 0; b + n <= uzunluk; b += n / 2) {
            double ort = 0, guc = 0;
            for (int i = 0; i < n; i++) ort += x[b + i] / 32768.0 / n;
            Arrays.fill(r, 0);
            Arrays.fill(m, 0);
            for (int i = 0; i < n; i++) {
                double v = x[b + i] / 32768.0 - ort;
                guc += v * v;
                r[i] = v * pen[i];
            }
            if (Math.sqrt(guc / n) < esik) continue;
            ozilinti(f, r, m);
            double sifir = r[0] + 1e-12, enb = 0;
            for (int i = 0; i <= ust; i++) r[i] = r[i] / sifir / duzelt[i];
            for (int i = alt + 1; i < ust - 1; i++)
                if (r[i] > r[i - 1] && r[i] >= r[i + 1]) enb = Math.max(enb, r[i]);
            if (enb <= 0.6) continue;
            for (int i = alt + 1; i < ust - 1; i++)
                if (r[i] > r[i - 1] && r[i] >= r[i + 1] && r[i] > 0.88 * enb) {
                    bulunan[say++] = hiz / i;
                    break;
                }
        }
        if (say < 12) return 0;
        Arrays.sort(bulunan, 0, say);
        return (bulunan[say / 2] + bulunan[(say - 1) / 2]) / 2;
    }

    private static void ozilinti(Fft f, double[] r, double[] m) {
        f.donustur(r, m, false);
        for (int i = 0; i < r.length; i++) {
            r[i] = r[i] * r[i] + m[i] * m[i];
            m[i] = 0;
        }
        f.donustur(r, m, true);
    }

    /** Yerinde, 2'nin kuvveti uzunlukta karmaşık FFT. */
    static final class Fft {
        private final int n;
        private final double[] c, s;
        private final int[] ters;

        Fft(int n) {
            this.n = n;
            c = new double[n / 2];
            s = new double[n / 2];
            ters = new int[n];
            for (int i = 0; i < n / 2; i++) {
                c[i] = Math.cos(2 * Math.PI * i / n);
                s[i] = Math.sin(2 * Math.PI * i / n);
            }
            for (int i = 1; i < n; i++) ters[i] = (ters[i >> 1] >> 1) | ((i & 1) == 1 ? n >> 1 : 0);
        }

        void donustur(double[] re, double[] im, boolean geri) {
            for (int i = 0; i < n; i++) {
                int j = ters[i];
                if (j > i) {
                    double a = re[i]; re[i] = re[j]; re[j] = a;
                    a = im[i]; im[i] = im[j]; im[j] = a;
                }
            }
            for (int b = 2; b <= n; b <<= 1) {
                int y = b / 2, adim = n / b;
                for (int i = 0; i < n; i += b)
                    for (int j = 0; j < y; j++) {
                        double wr = c[j * adim], wi = geri ? s[j * adim] : -s[j * adim];
                        int p = i + j, q = p + y;
                        double ar = re[q] * wr - im[q] * wi, ai = re[q] * wi + im[q] * wr;
                        re[q] = re[p] - ar; im[q] = im[p] - ai;
                        re[p] += ar; im[p] += ai;
                    }
            }
            if (geri) for (int i = 0; i < n; i++) {
                re[i] /= n;
                im[i] /= n;
            }
        }
    }
}
