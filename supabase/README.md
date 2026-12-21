# Tahmin oyunu sunucusu (Supabase)

Proje: **Kramponomi** (`kphoeoluvwkvqrnrpyuh`, Frankfurt). Şema ve yetkiler Supabase'in migration geçmişinde
(`tahmin_oyunu`, `tahmin_kolon_yetkileri`, `mac_senkron_zamanlama`, `pg_net_extensions_semasi`).

- Tablolar: `profiles` (takma ad), `matches` (sitedeki maçlar + model ihtimalleri), `predictions` (1/X/2, puan).
- RLS: tahmin yalnız maç başlamadan eklenir/değişir; `points` alanını yalnız sunucu yazar.
- Puan: doğru tahmin = round(1 / modelin o sonuca verdiği ihtimal), 1-10; yanlış 0 (`settle_match`).
- `sync-matches` Edge Function: her saat :05'te (pg_cron) sitenin `api/v1/maclar.json` dosyasını alır, maçları günceller, bitenleri puanlar.
- Herkese açık RPC'ler yalnız toplu veri döndürür: `leaderboard` (takma ad + puan), `pick_counts` (1/X/2 sayıları). `delete_my_account` kişinin kendi hesabını siler.
- Sayfa: `tahmin_page.py` → `/tr/tahmin/`. `config.json` → `tahmin.public: false` iken menüde yok, arama motorlarına kapalı.
- Google girişi Supabase panelinden açılır (Authentication → Providers → Google; Google Cloud OAuth istemcisi gerekir).

# Maç bildirimleri (mac-bildirim): DURDURULDU

ESPN, Supabase sunucusundan gelen istekleri 403 ile reddediyor; pg_cron görevi `mac-bildirim` pasif. Uygulama bunun yerine
telefonda maç öncesi hatırlatma kuruyor (mobile/android/.../Hatirlatici.java). Aşağıdaki FCM tasarımı ileride izinli bir veri
kaynağıyla yeniden açmak için duruyor; Android tarafındaki FCM kodu git geçmişinde (d68778c).


- Uygulama telefonu doğrudan Firebase (FCM) konusuna abone eder: `t_<kulüp slug>`. Kimin hangi takımı takip ettiği bizde **tutulmaz**.
- `mac-bildirim` Edge Function: pg_cron (`mac-bildirim`) her dakika, yalnız başlamasına 10 dk kalan / son 4 saatte başlamış ve bitmemiş maç varsa çağırır.
  ESPN skorunu `mac_durum` tablosundaki son durumla karşılaştırır; başlangıç, gol, gol iptali ve maç sonunu gönderir.
- Lig kodları ve kulüp adları siteden gelir: `api/v1/bildirim.json` (build.py üretir).
- Secret: `FCM_SERVICE_ACCOUNT` = Firebase hizmet hesabı JSON'u (Supabase → Edge Functions → Secrets). Yoksa durum izlenir, bildirim gönderilmez.
- Android: `mobile/android/app/google-services.json` (Firebase → Android uygulaması `app.kramponomi`). Yoksa takip düğmeleri uygulamada görünmez.
- Test: `node --test supabase/functions/mac-bildirim/core.test.mjs`
