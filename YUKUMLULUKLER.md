# Yayın öncesi kurallar ve yükümlülükler (Google Play + reklam + Türkiye)

Araştırma: 1 Aralık 2026. App Store şimdilik yok. Bunlar hukuki görüş değildir; vergi ve KVKK adımları için mali müşavire / avukata danışılmalı. Kaynak bağlantıları en altta.

## 1. Google Play geliştirici hesabı
- Bireysel hesap, bir kerelik 25 $.
- **Kapalı test şartı**: 13 Kasım 2023'ten sonra açılan bireysel hesaplar, uygulamayı herkese açmadan önce **en az 12 test kullanıcısıyla 14 gün kesintisiz** kapalı test yapmalı. Test kullanıcıları erkenden toplanmalı (arkadaş/aile). Kurumsal (şirket) hesaplar bu şarttan muaf.
- Ödeme alabilmek için Play Console'da ödeme profili (Türkiye destekleniyor) ve banka hesabı.

## 2. Play Console beyanları
- **Gizlilik politikası**: hem Play Console'daki alanda hem uygulamanın içinde bağlantı olarak. Veri toplamasak bile zorunlu.
- **Veri güvenliği formu**: uygulamanın ve içindeki SDK'ların (AdMob) topladığı verileri beyan; gizlilik politikasıyla tutarlı olmalı.
- **Hedef kitle**: yaş grubu beyanı. Çocukları hedeflemeyeceğiz (13+ / 18+ seçimi); çocuk yaş grubu seçilirse Aileler politikası devreye girer, kişiselleştirilmiş reklam yasak olur.
- "Reklam içerir" beyanı, içerik derecelendirme anketi.

## 3. Reklam (AdMob uygulamada, AdSense sitede)
- Avrupa (AB/AEA), İngiltere ve İsviçre kullanıcılarına kişiselleştirilmiş reklam için **Google sertifikalı onay yönetimi (CMP)** zorunlu. Google'ın kendi UMP SDK'sı ücretsiz ve yeterli; AdMob panelinden onay mesajı ayarlanır.
- **Bahis reklamları kapatılacak**: Türkiye'de yasa dışı bahis reklamı suç; futbol içeriğinde bu tür reklam çıkma riski yüksek. AdMob/AdSense'te "kumar ve bahis" kategorisi engellenecek.
- Reklamlar içeriği kapatmayacak, yanlışlıkla tıklatmaya yönelik yerleşim olmayacak (politika ihlali hesabı kapattırır).

## 4. KVKK (Türkiye)
- Uygulama/sitede **aydınlatma metni** ve reklam için **açık rıza** (onay ekranı) gerekli.
- **VERBİS**: Kurul'un 2025/1572 sayılı kararıyla (1 Ekim 2025'ten itibaren) küçük veri sorumlularına kayıt muafiyeti genişledi; uygulama esasları 2025/2393 sayılı kararda. Muafiyet yalnız kayıt yükümlülüğünü kaldırır; aydınlatma, güvenlik, saklama-imha yükümlülükleri sürer. Muafiyet şartlarımıza uyup uymadığımız kontrol edilecek.
- **Yurt dışına aktarım**: reklam SDK'sı veriyi yurt dışına (Google) gönderir. Bu düzenli bir aktarım; standart sözleşme ve Kurul'a bildirim gerekip gerekmediği uzman görüşüyle netleştirilecek. Kişisel veriyi asgaride tutarak (hesap yok, sunucu yok) yükü küçültüyoruz.

## 5. Vergi (Türkiye)
- **GVK mükerrer 20/B — mobil uygulama geliştiriciliği istisnası**: gerçek kişi olarak, mağaza üzerinden elde edilen uygulama kazancı için. Şartlar: Vergi dairesinden (İnteraktif Vergi Dairesi) **istisna belgesi** + bu iş için açılmış **özel banka hesabı**; banka gelen tutardan %15 stopaj keser. Yıllık sınır (2026 için kaynaklarda 5.300.000 TL) aşılırsa beyanname gerekir. Şirketler yararlanamaz. KDV istisnası da kaynaklarda geçiyor.
- Kapsam: mağaza (Google Play) üzerinden gelen uygulama içi satın alma ve uygulama reklam geliri. **Site (web) reklam geliri bu istisnaya girmeyebilir**; AdSense geliri için ayrıca danışılmalı.

## 6. İçerik ve veri hakları (bizim tarafımız)
- Değerler kendi formülümüz; Transfermarkt değeri kullanılmaz (mevcut kural).
- Haberler kendi cümlelerimizle, kaynak bağlantısıyla (mevcut kural).
- Kulüp logoları ve oyuncu fotoğrafları kullanılmıyor (forma avatarı) — korunacak.
- **Açık konu**: veri kaynaklarımızın (ESPN API, TFF, Liga Portugal, Vikipedi) **ticari kullanım (reklamlı yayın) koşulları** incelenecek. Vikipedi içeriği CC BY-SA ile atıf şartlı; ESPN API'nin resmî/açık bir kullanım izni yok — reklam gelirine geçmeden önce risk değerlendirmesi ve gerekirse lisanslı veri sağlayıcı seçeneği araştırılacak.
- Site: iletişim / künye sayfası (içerik sağlayıcı olarak tanınabilirlik), gizlilik politikası, çerez bildirimi.

## Yapılacaklar (sıra)
1. Gizlilik politikası + aydınlatma metni + çerez bildirimi sayfaları (site ve uygulamada).
2. Veri kaynaklarının ticari kullanım koşulları incelemesi.
3. 12 test kullanıcısı listesi (kapalı test için).
4. Mali müşavirle 20/B istisna belgesi ve banka hesabı.
5. AdMob: UMP onay mesajı, bahis/kumar kategorisi engeli.

## Kaynaklar
- Google Play test şartı: https://support.google.com/googleplay/android-developer/answer/14151465
- Veri güvenliği: https://support.google.com/googleplay/android-developer/answer/10787469 · AdMob beyanı: https://developers.google.com/admob/android/privacy/play-data-disclosure
- Aileler politikası / hedef kitle: https://support.google.com/googleplay/android-developer/answer/9893335 · https://support.google.com/googleplay/android-developer/answer/9285070
- Google onay yönetimi şartı (AEA/BK/İsviçre): https://support.google.com/admob/answer/13554116
- Ödeme (Türkiye): https://support.google.com/googleplay/android-developer/answer/2700656
- VERBİS muafiyeti: https://cms.law/en/tur/legal-updates/expanded-verbis-exemptions-for-small-scale-data-controllers · https://www.alomaliye.com/2026/01/13/kisisel-verileri-koruma-kurulunun-2025-1572-sayili-kararinin-uygulama-esaslari/
- 20/B istisnası: https://www.muhasebenews.com/muhasebenews-haber-43436/ · https://fatiharas.com/gvk-madde-mukerrer-20-b-sosyal-icerik-ureticiligi-istisnasi
