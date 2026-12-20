package app.kramponomi;

import android.content.Intent;
import android.os.Bundle;
import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {

    private static final String SITE = "https://goldstein-prog.github.io/spor-sitesi/";

    @Override
    public void onCreate(Bundle savedInstanceState) {
        registerPlugin(MacBildirimPlugin.class);
        super.onCreate(savedInstanceState);
        if (savedInstanceState == null) bildirimdenAc(getIntent());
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
