package app.kramponomi;

import android.content.Intent;
import android.os.Bundle;
import android.webkit.WebView;
import androidx.activity.OnBackPressedCallback;
import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {

    private static final String SITE = "https://goldstein-prog.github.io/spor-sitesi/";

    @Override
    public void onCreate(Bundle savedInstanceState) {
        registerPlugin(MacBildirimPlugin.class);
        super.onCreate(savedInstanceState);
        if (savedInstanceState == null) bildirimdenAc(getIntent());
        // Telefonun geri tuşu önce bir önceki sayfaya döner; geri gidecek sayfa yoksa uygulamadan çıkar
        getOnBackPressedDispatcher().addCallback(this, new OnBackPressedCallback(true) {
            @Override
            public void handleOnBackPressed() {
                WebView w = getBridge() == null ? null : getBridge().getWebView();
                if (w != null && w.canGoBack()) {
                    w.goBack();
                } else {
                    setEnabled(false);
                    getOnBackPressedDispatcher().onBackPressed();
                    setEnabled(true);
                }
            }
        });
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        bildirimdenAc(intent);
    }

    /** Bildirime dokununca ilgili maç sayfasını açar; yalnız kendi sitemizin adresleri kabul edilir. */
    private void bildirimdenAc(Intent intent) {
        String url = intent == null ? null : intent.getStringExtra("url");
        if (url == null || !url.startsWith(SITE) || getBridge() == null) return;
        intent.removeExtra("url");
        getBridge().getWebView().post(() -> getBridge().getWebView().loadUrl(url));
    }
}
