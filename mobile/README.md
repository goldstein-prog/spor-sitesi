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

## İmzalı Play paketi (AAB)
1. Depo ayarları → Secrets and variables → Actions → **New repository secret**: ad `KEYSTORE_PASSWORD`, değer en az 20
   karakterlik, sadece sahibin bildiği bir şifre (bir yere not edilmeli: kaybolursa yeni yükleme anahtarı gerekir).
2. Actions → "Android yükleme anahtarı oluştur" → Run workflow (bir kez). Anahtar şifrelenip `mobile/upload-key.enc` olarak depoya konur.
3. Ardından "Android uygulaması" kendiliğinden çalışır; "kramponomi-play-aab" çıktısı Play'e yüklenecek pakettir. Derleme başarılıysa paket kapalı teste kendiliğinden gönderilir (`PLAY_SERVICE_ACCOUNT_JSON` secret'ı gerekir; göndermemek için commit mesajına `[play-yok]` yaz).
Play App Signing açık olacağı için bu yalnız **yükleme** anahtarıdır; kaybolursa Play Console'dan sıfırlatılabilir.

## Mağaza malzemesi
`magaza/`: simge (512), öne çıkan görsel (1024×500), 6 telefon ekran görüntüsü (1080×1920), metinler ve davet mesajı (`metinler.md`).
