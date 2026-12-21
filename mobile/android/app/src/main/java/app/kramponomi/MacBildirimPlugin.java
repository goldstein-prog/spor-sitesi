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

/**
 * Maç hatırlatmaları: takip edilen takımların listesi yalnız bu telefonda tutulur. Hatırlatmaları telefon
 * kendisi kurar (Hatirlatici); sunucu ya da bildirim servisi kullanılmaz.
 */
@CapacitorPlugin(
    name = "MacBildirim",
    permissions = { @Permission(alias = "bildirim", strings = { Manifest.permission.POST_NOTIFICATIONS }) }
)
public class MacBildirimPlugin extends Plugin {

    @Override
    public void load() {
        Hatirlatici.kanalAc(getContext());
    }

    private boolean izinVar() {
        return NotificationManagerCompat.from(getContext()).areNotificationsEnabled();
    }

    private String takim(PluginCall call) {
        String k = call.getString("takim", "");
        return k != null && k.matches("[a-z0-9-]{1,80}") ? k : null;
    }

    @PluginMethod
    public void durum(PluginCall call) {
        JSObject r = new JSObject();
        r.put("hazir", true);
        r.put("izin", izinVar());
        call.resolve(r);
    }

    @PluginMethod
    public void takip(PluginCall call) {
        if (takim(call) == null) {
            call.reject("geçersiz takım");
            return;
        }
        if (Build.VERSION.SDK_INT >= 33 && getPermissionState("bildirim") != PermissionState.GRANTED) {
            requestPermissionForAlias("bildirim", call, "izinSonucu");
            return;
        }
        ekle(call);
    }

    @PermissionCallback
    private void izinSonucu(PluginCall call) {
        ekle(call);
    }

    private void ekle(PluginCall call) {
        JSObject r = new JSObject();
        boolean izin = izinVar();
        r.put("izin", izin);
        if (izin) Hatirlatici.takimlar(getContext(), takim(call), true);
        call.resolve(r);
    }

    @PluginMethod
    public void birak(PluginCall call) {
        if (takim(call) == null) {
            call.reject("geçersiz takım");
            return;
        }
        Hatirlatici.takimlar(getContext(), takim(call), false);
        call.resolve();
    }
}
