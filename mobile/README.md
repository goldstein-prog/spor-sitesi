# Kramponomi Android uygulaması

Capacitor kabuğu: uygulama canlı siteyi (`https://goldstein-prog.github.io/spor-sitesi/tr/`) açar. Site güncellenince
uygulama da güncellenmiş olur (tek kaynak); uygulamayı yeniden derlemek yalnızca bu klasör değişince gerekir.

- Bağlantı yoksa `www/offline.html` gösterilir; daha önce açılan sayfalar sitenin çevrimdışı önbelleğinden gelir.
- Simge ve açılış ekranı kaynakları: `assets/` → `npm run icons` (Android çıktısı `android/app/src/main/res`).
- Derleme: GitHub Actions `.github/workflows/android.yml` (Android araçları bu bulut ortamında indirilemiyor).
  Main'e `mobile/` değişikliği gelince ya da Actions'tan elle "Run workflow" ile çalışır; deneme APK'sı
  "kramponomi-deneme-apk" çıktısı olarak indirilir.
- Play Store için imzalı AAB: yükleme anahtarı (upload keystore) GitHub secret olarak eklenince workflow'a eklenecek.
- Uygulama kimliği: `app.kramponomi` (Play'e yüklendikten sonra değiştirilemez).
