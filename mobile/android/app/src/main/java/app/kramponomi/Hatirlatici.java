package app.kramponomi;

import android.app.AlarmManager;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.net.Uri;
import android.os.Build;
import androidx.annotation.NonNull;
import androidx.core.app.NotificationCompat;
import androidx.core.app.NotificationManagerCompat;
import androidx.core.content.ContextCompat;
import androidx.work.Constraints;
import androidx.work.ExistingPeriodicWorkPolicy;
import androidx.work.ExistingWorkPolicy;
import androidx.work.NetworkType;
import androidx.work.OneTimeWorkRequest;
import androidx.work.PeriodicWorkRequest;
import androidx.work.WorkManager;
import androidx.work.Worker;
import androidx.work.WorkerParameters;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.text.DateFormat;
import java.text.ParseException;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.HashSet;
import java.util.Locale;
import java.util.Set;
import java.util.TimeZone;
import java.util.concurrent.TimeUnit;
import org.json.JSONArray;
import org.json.JSONObject;

/**
 * Maç hatırlatmaları. Takip listesi telefonda durur; günde birkaç kez sitenin herkese açık maç listesi
 * (api/v1/maclar.json) indirilir ve takip edilen takımların maçlarına başlamadan 15 dakika önce hatırlatma kurulur.
 */
public final class Hatirlatici {

    static final String SITE = "https://goldstein-prog.github.io/spor-sitesi/";
    static final String KANAL = "mac";
    static final long ONCE = 15 * 60 * 1000L;
    private static final String PREF = "mac_hatirlatma", TAKIM = "takimlar", KURULU = "kurulu";
    private static final String IS = "mac-hatirlatma", IS_DONEM = "mac-hatirlatma-donem";

    private Hatirlatici() {}

    static SharedPreferences pref(Context c) {
        return c.getSharedPreferences(PREF, Context.MODE_PRIVATE);
    }

    static void kanalAc(Context c) {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.O) return;
        NotificationChannel k = new NotificationChannel(KANAL, "Maç hatırlatmaları", NotificationManager.IMPORTANCE_HIGH);
        k.setDescription("Takip ettiğin takımların maçı başlamadan önce");
        c.getSystemService(NotificationManager.class).createNotificationChannel(k);
    }

    /** Takım ekler ya da çıkarır, sonra hatırlatmaları yeniler. */
    static synchronized void takimlar(Context c, String slug, boolean ekle) {
        Set<String> s = new HashSet<>(pref(c).getStringSet(TAKIM, new HashSet<>()));
        if (ekle) s.add(slug);
        else s.remove(slug);
        pref(c).edit().putStringSet(TAKIM, s).apply();
        planla(c);
    }

    /** Hemen bir yenileme ve (takım varsa) 8 saatte bir düzenli yenileme. */
    static void planla(Context c) {
        WorkManager wm = WorkManager.getInstance(c);
        Constraints ag = new Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build();
        wm.enqueueUniqueWork(IS, ExistingWorkPolicy.REPLACE,
            new OneTimeWorkRequest.Builder(Yenile.class).setConstraints(ag).build());
        if (pref(c).getStringSet(TAKIM, new HashSet<>()).isEmpty()) {
            wm.cancelUniqueWork(IS_DONEM);
        } else {
            wm.enqueueUniquePeriodicWork(IS_DONEM, ExistingPeriodicWorkPolicy.KEEP,
                new PeriodicWorkRequest.Builder(Yenile.class, 8, TimeUnit.HOURS).setConstraints(ag).build());
        }
    }

    static long zaman(String s) {
        for (String f : new String[] { "yyyy-MM-dd'T'HH:mm'Z'", "yyyy-MM-dd'T'HH:mm:ss'Z'" }) {
            SimpleDateFormat d = new SimpleDateFormat(f, Locale.US);
            d.setTimeZone(TimeZone.getTimeZone("UTC"));
            d.setLenient(false);
            try {
                return d.parse(s).getTime();
            } catch (ParseException e) {
                // sonraki biçimi dene
            }
        }
        return -1;
    }

    static String al(String adres) throws Exception {
        HttpURLConnection h = (HttpURLConnection) new URL(adres).openConnection();
        h.setConnectTimeout(15000);
        h.setReadTimeout(20000);
        try (InputStream in = h.getInputStream()) {
            if (h.getResponseCode() != 200) throw new Exception("HTTP " + h.getResponseCode());
            ByteArrayOutputStream b = new ByteArrayOutputStream();
            byte[] tampon = new byte[8192];
            for (int n; (n = in.read(tampon)) > 0; ) b.write(tampon, 0, n);
            return b.toString("UTF-8");
        } finally {
            h.disconnect();
        }
    }

    private static PendingIntent alarm(Context c, String id, Intent ekler, int bayrak) {
        Intent i = new Intent(c, Goster.class).setData(Uri.parse("kramponomi://mac/" + id));
        if (ekler != null) i.putExtras(ekler);
        return PendingIntent.getBroadcast(c, 0, i, bayrak | PendingIntent.FLAG_IMMUTABLE);
    }

    /** İndirilen maç listesine göre hatırlatmaları kurar; artık gerekmeyenleri siler. */
    static void kur(Context c, JSONArray maclar, JSONObject adlar) throws Exception {
        Set<String> takim = pref(c).getStringSet(TAKIM, new HashSet<>());
        Set<String> eski = new HashSet<>(pref(c).getStringSet(KURULU, new HashSet<>())), yeni = new HashSet<>();
        AlarmManager am = c.getSystemService(AlarmManager.class);
        long simdi = System.currentTimeMillis();
        DateFormat saat = android.text.format.DateFormat.getTimeFormat(c);
        for (int i = 0; i < maclar.length(); i++) {
            JSONObject m = maclar.getJSONObject(i);
            String ev = m.optString("home"), dep = m.optString("away"), id = m.optString("id");
            long ko = zaman(m.optString("date"));
            if (id.isEmpty() || ko < 0 || m.optBoolean("completed") || ko - simdi < 2 * 60 * 1000L) continue;
            if (!takim.contains(ev) && !takim.contains(dep)) continue;
            String evAd = adlar.optString(ev, ev), depAd = adlar.optString(dep, dep);
            Intent ek = new Intent()
                .putExtra("baslik", evAd + " - " + depAd)
                .putExtra("metin", "Maç " + saat.format(new Date(ko)) + "'de başlıyor")
                .putExtra("url", SITE + "tr/mac/" + ev + "-" + dep + "-" + id + "/");
            am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, Math.max(ko - ONCE, simdi + 1000),
                alarm(c, id, ek, PendingIntent.FLAG_UPDATE_CURRENT));
            yeni.add(id);
        }
        eski.removeAll(yeni);
        for (String id : eski) {
            PendingIntent p = alarm(c, id, null, PendingIntent.FLAG_NO_CREATE);
            if (p != null) {
                am.cancel(p);
                p.cancel();
            }
        }
        pref(c).edit().putStringSet(KURULU, yeni).apply();
    }

    /** Arka planda maç listesini indirir. */
    public static class Yenile extends Worker {
        public Yenile(@NonNull Context c, @NonNull WorkerParameters p) {
            super(c, p);
        }

        @NonNull
        @Override
        public Result doWork() {
            Context c = getApplicationContext();
            try {
                if (pref(c).getStringSet(TAKIM, new HashSet<>()).isEmpty()) {
                    kur(c, new JSONArray(), new JSONObject());
                    return Result.success();
                }
                JSONArray maclar = new JSONArray(al(SITE + "api/v1/maclar.json"));
                JSONObject adlar = new JSONObject(al(SITE + "api/v1/bildirim.json")).optJSONObject("kulup");
                kur(c, maclar, adlar != null ? adlar : new JSONObject());
                return Result.success();
            } catch (Exception e) {
                return getRunAttemptCount() < 3 ? Result.retry() : Result.failure();
            }
        }
    }

    /** Hatırlatma vakti gelince bildirimi gösterir. */
    public static class Goster extends BroadcastReceiver {
        @Override
        public void onReceive(Context c, Intent alinan) {
            if (!NotificationManagerCompat.from(c).areNotificationsEnabled()) return;
            kanalAc(c);
            String etiket = String.valueOf(alinan.getData());
            Intent ac = new Intent(c, MainActivity.class)
                .addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP | Intent.FLAG_ACTIVITY_SINGLE_TOP)
                .putExtra("url", alinan.getStringExtra("url"));
            PendingIntent p = PendingIntent.getActivity(c, etiket.hashCode(), ac,
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
            NotificationCompat.Builder b = new NotificationCompat.Builder(c, KANAL)
                .setSmallIcon(R.drawable.ic_bildirim)
                .setColor(ContextCompat.getColor(c, R.color.bildirim))
                .setContentTitle(alinan.getStringExtra("baslik"))
                .setContentText(alinan.getStringExtra("metin"))
                .setPriority(NotificationCompat.PRIORITY_HIGH)
                .setCategory(NotificationCompat.CATEGORY_EVENT)
                .setAutoCancel(true)
                .setContentIntent(p);
            c.getSystemService(NotificationManager.class).notify(etiket, 0, b.build());
        }
    }

    /** Telefon yeniden başlayınca ya da uygulama güncellenince kurulu alarmlar silinir: yeniden kur. */
    public static class Acilis extends BroadcastReceiver {
        @Override
        public void onReceive(Context c, Intent i) {
            String a = i.getAction();
            if (Intent.ACTION_BOOT_COMPLETED.equals(a) || Intent.ACTION_MY_PACKAGE_REPLACED.equals(a)) {
                if (!pref(c).getStringSet(TAKIM, new HashSet<>()).isEmpty()) planla(c);
            }
        }
    }
}
