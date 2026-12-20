package app.kramponomi;

import android.Manifest;
import android.os.Build;
import androidx.core.app.NotificationManagerCompat;
import com.getcapacitor.JSObject;
import com.getcapacitor.PermissionState;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;
import com.getcapacitor.annotation.Permission;
import com.getcapacitor.annotation.PermissionCallback;
import com.google.firebase.FirebaseApp;
import com.google.firebase.messaging.FirebaseMessaging;

/**
 * Maç bildirimleri: telefonu Firebase konusuna (t_kulüp) abone eder. Firebase kimliği, kullanıcı ilk takımı
 * seçene kadar oluşturulmaz (AndroidManifest: firebase_messaging_auto_init_enabled=false).
 */
@CapacitorPlugin(
    name = "MacBildirim",
    permissions = { @Permission(alias = "bildirim", strings = { Manifest.permission.POST_NOTIFICATIONS }) }
)
public class MacBildirimPlugin extends Plugin {

    @Override
    public void load() {
        MacBildirimService.kanalAc(getContext());
    }

    /** google-services.json olmadan derlenmişse Firebase yoktur; çağırmak uygulamayı çökertir. */
    private boolean hazir() {
        return !FirebaseApp.getApps(getContext()).isEmpty();
    }

    private boolean izinVar() {
        return NotificationManagerCompat.from(getContext()).areNotificationsEnabled();
    }

    private String konu(PluginCall call) {
        String k = call.getString("konu", "");
        return k != null && k.matches("t_[a-z0-9-]{1,80}") ? k : null;
    }

    @PluginMethod
    public void durum(PluginCall call) {
        JSObject r = new JSObject();
        r.put("hazir", hazir());
        r.put("izin", izinVar());
        call.resolve(r);
    }

    @PluginMethod
    public void takip(PluginCall call) {
        if (!hazir() || konu(call) == null) {
            call.reject("kullanılamıyor");
            return;
        }
        if (Build.VERSION.SDK_INT >= 33 && getPermissionState("bildirim") != PermissionState.GRANTED) {
            requestPermissionForAlias("bildirim", call, "izinSonucu");
            return;
        }
        abone(call);
    }

    @PermissionCallback
    private void izinSonucu(PluginCall call) {
        abone(call);
    }

    private void abone(PluginCall call) {
        if (!izinVar()) {
            JSObject r = new JSObject();
            r.put("izin", false);
            call.resolve(r);
            return;
        }
        FirebaseMessaging fm = FirebaseMessaging.getInstance();
        fm.setAutoInitEnabled(true);
        fm.subscribeToTopic(konu(call)).addOnCompleteListener(t -> {
            if (!t.isSuccessful()) {
                call.reject("abone olunamadı");
                return;
            }
            JSObject r = new JSObject();
            r.put("izin", true);
            call.resolve(r);
        });
    }

    /** son=true: bırakılan son takım; Firebase kimliği de silinir. */
    @PluginMethod
    public void birak(PluginCall call) {
        if (!hazir() || konu(call) == null) {
            call.reject("kullanılamıyor");
            return;
        }
        boolean son = Boolean.TRUE.equals(call.getBoolean("son", false));
        FirebaseMessaging fm = FirebaseMessaging.getInstance();
        fm.unsubscribeFromTopic(konu(call)).addOnCompleteListener(t -> {
            if (!t.isSuccessful()) {
                call.reject("bırakılamadı");
                return;
            }
            if (!son) {
                call.resolve();
                return;
            }
            fm.setAutoInitEnabled(false);
            fm.deleteToken().addOnCompleteListener(x -> call.resolve());
        });
    }
}
