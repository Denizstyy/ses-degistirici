package com.denizstyy.sesdegistirici;

import android.Manifest;
import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.BroadcastReceiver;
import android.content.ContentResolver;
import android.content.ContentValues;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.pm.PackageManager;
import android.media.AudioDeviceInfo;
import android.media.AudioManager;
import android.net.Uri;
import android.os.Bundle;
import android.os.Environment;
import android.os.ParcelFileDescriptor;
import android.provider.MediaStore;
import android.webkit.JavascriptInterface;
import android.webkit.WebView;

import org.json.JSONException;
import org.json.JSONObject;

import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;

/** Arayüz assets/index.html içindedir; bu sınıf onu ses motoruna bağlar. İnternet izni yoktur. */
public final class MainActivity extends Activity {
    private final Ses ses = new Ses();
    private WebView web;
    private String bekleyen;                               // izin verilince başlayacak iş
    private volatile boolean aktariliyor;

    private final BroadcastReceiver kulaklikCikti = new BroadcastReceiver() {
        @Override
        public void onReceive(Context c, Intent i) {
            ses.durdur();                                  // ses hoparlöre geçip ötmesin
        }
    };

    @SuppressLint("SetJavaScriptEnabled")
    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        web = new WebView(this);
        web.setBackgroundColor(0xFF17211F);
        web.getSettings().setJavaScriptEnabled(true);
        web.addJavascriptInterface(new Kopru(), "Kopru");
        setContentView(web);
        web.loadUrl("file:///android_asset/index.html");
        registerReceiver(kulaklikCikti, new IntentFilter(AudioManager.ACTION_AUDIO_BECOMING_NOISY));
    }

    @Override
    protected void onPause() {
        super.onPause();
        ses.durdur();
        web.onPause();
    }

    @Override
    protected void onResume() {
        super.onResume();
        web.onResume();
    }

    @Override
    protected void onDestroy() {
        unregisterReceiver(kulaklikCikti);
        ses.durdur();
        web.destroy();
        super.onDestroy();
    }

    @Override
    public void onRequestPermissionsResult(int kod, String[] izinler, int[] sonuc) {
        String is = bekleyen;
        bekleyen = null;
        if (sonuc.length > 0 && sonuc[0] == PackageManager.PERMISSION_GRANTED) {
            if (is != null) ses.baslat(is);
        } else {
            ses.mesaj = "Mikrofon izni gerekli. Telefon ayarlarından bu uygulamaya izin verebilirsin.";
        }
    }

    private boolean kulaklikVar() {
        AudioManager am = getSystemService(AudioManager.class);
        for (AudioDeviceInfo d : am.getDevices(AudioManager.GET_DEVICES_OUTPUTS)) {
            switch (d.getType()) {
                case AudioDeviceInfo.TYPE_WIRED_HEADSET:
                case AudioDeviceInfo.TYPE_WIRED_HEADPHONES:
                case AudioDeviceInfo.TYPE_USB_HEADSET:
                case AudioDeviceInfo.TYPE_USB_DEVICE:
                case AudioDeviceInfo.TYPE_BLUETOOTH_A2DP:
                case AudioDeviceInfo.TYPE_HEARING_AID:
                case 26:                                   // TYPE_BLE_HEADSET (Android 12+)
                    return true;
                default:
            }
        }
        return false;
    }

    private void aktar() {
        ContentResolver cr = getContentResolver();
        Uri uri = null;
        try {
            ContentValues v = new ContentValues();
            v.put(MediaStore.MediaColumns.DISPLAY_NAME,
                    "ses-" + new SimpleDateFormat("yyyyMMdd-HHmmss", Locale.US).format(new Date()) + ".m4a");
            v.put(MediaStore.MediaColumns.MIME_TYPE, "audio/mp4");
            v.put(MediaStore.MediaColumns.RELATIVE_PATH, Environment.DIRECTORY_MUSIC + "/SesDegistirici");
            v.put(MediaStore.MediaColumns.IS_PENDING, 1);
            uri = cr.insert(MediaStore.Audio.Media.getContentUri(MediaStore.VOLUME_EXTERNAL_PRIMARY), v);
            try (ParcelFileDescriptor f = cr.openFileDescriptor(uri, "rw")) {
                ses.disaAktar(f.getFileDescriptor());
            }
            v.clear();
            v.put(MediaStore.MediaColumns.IS_PENDING, 0);
            cr.update(uri, v, null, null);
            ses.mesaj = "Müzik/SesDegistirici klasörüne kaydedildi.";
            final Intent i = new Intent(Intent.ACTION_SEND).setType("audio/mp4")
                    .putExtra(Intent.EXTRA_STREAM, uri).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
            runOnUiThread(() -> startActivity(Intent.createChooser(i, "Sesi paylaş")));
        } catch (Exception e) {
            if (uri != null) cr.delete(uri, null, null);
            ses.mesaj = "Ses dosyası oluşturulamadı.";
        } finally {
            aktariliyor = false;
        }
    }

    /** JavaScript'in çağırdığı yöntemler (arka plan iş parçacığında çalışır). */
    private final class Kopru {
        @JavascriptInterface
        public void ayarla(String json) throws JSONException {
            JSONObject j = new JSONObject(json);
            Ayar a = new Ayar();
            a.perde = j.getDouble("perde");
            a.tini = j.getDouble("tini");
            a.nefes = j.getDouble("nefes");
            a.parlak = j.getDouble("parlak");
            a.metal = j.getDouble("metal");
            a.bozulma = j.getDouble("bozulma");
            a.yanki = j.getDouble("yanki");
            a.mekan = j.getDouble("mekan");
            a.kazanc = j.getDouble("kazanc");
            a.kapi = j.getDouble("kapi");
            a.telsiz = j.getBoolean("telsiz");
            String kip = j.getString("kip");
            a.kip = kip.equals("robot") ? Ayar.ROBOT : kip.equals("fisilti") ? Ayar.FISILTI : Ayar.NORMAL;
            ses.ayar = a;
        }

        @JavascriptInterface
        public void baslat(final String is) {
            if (Ses.CANLI.equals(is) && !kulaklikVar()) {
                ses.mesaj = "Canlı dinleme için kulaklık tak. Hoparlörde ses mikrofona dönüp öter.";
                return;
            }
            runOnUiThread(() -> {
                if (!Ses.OYNAT.equals(is) && checkSelfPermission(Manifest.permission.RECORD_AUDIO)
                        != PackageManager.PERMISSION_GRANTED) {
                    bekleyen = is;
                    requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, 1);
                } else {
                    ses.baslat(is);
                }
            });
        }

        @JavascriptInterface
        public void durdur() {
            ses.durdur();
        }

        @JavascriptInterface
        public void paylas() {
            if (aktariliyor || ses.uzunluk == 0) return;
            aktariliyor = true;
            ses.durdur();
            new Thread(MainActivity.this::aktar, "aktar").start();
        }

        @JavascriptInterface
        public String durum() throws JSONException {
            return new JSONObject()
                    .put("is", aktariliyor ? "aktar" : ses.is).put("mesaj", ses.mesaj)
                    .put("seviye", ses.seviye).put("olculen", ses.olculen)
                    .put("sure", ses.uzunluk / (double) Ses.HIZ)
                    .put("konum", ses.konum / (double) Ses.HIZ).toString();
        }
    }
}
