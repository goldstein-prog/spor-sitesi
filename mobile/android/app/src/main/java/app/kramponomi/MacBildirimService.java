package app.kramponomi;

import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.os.Build;
import androidx.core.app.NotificationCompat;
import androidx.core.content.ContextCompat;
import com.google.firebase.messaging.FirebaseMessagingService;
import com.google.firebase.messaging.RemoteMessage;

/** Uygulama arka plandayken bildirimi sistem gösterir; ekran açıkken gelen iletiyi burada biz gösteririz. */
public class MacBildirimService extends FirebaseMessagingService {

    static final String KANAL = "mac";

    static void kanalAc(Context c) {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.O) return;
        NotificationChannel k = new NotificationChannel(KANAL, "Maç bildirimleri", NotificationManager.IMPORTANCE_HIGH);
        k.setDescription("Takip ettiğin takımların maç başlangıcı, golleri ve sonuçları");
        c.getSystemService(NotificationManager.class).createNotificationChannel(k);
    }

    @Override
    public void onMessageReceived(RemoteMessage m) {
        RemoteMessage.Notification n = m.getNotification();
        if (n == null) return;
        kanalAc(this);
        String etiket = n.getTag() != null ? n.getTag() : "mac";
        Intent i = new Intent(this, MainActivity.class)
            .addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP | Intent.FLAG_ACTIVITY_SINGLE_TOP)
            .putExtra("url", m.getData().get("url"));
        PendingIntent p = PendingIntent.getActivity(
            this, etiket.hashCode(), i, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        NotificationCompat.Builder b = new NotificationCompat.Builder(this, KANAL)
            .setSmallIcon(R.drawable.ic_bildirim)
            .setColor(ContextCompat.getColor(this, R.color.bildirim))
            .setContentTitle(n.getTitle())
            .setContentText(n.getBody())
            .setPriority(NotificationCompat.PRIORITY_HIGH)
            .setAutoCancel(true)
            .setContentIntent(p);
        getSystemService(NotificationManager.class).notify(etiket, 0, b.build());
    }
}
