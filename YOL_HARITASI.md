# Kramponomi yol haritası

Sıra kullanıcıyla birlikte belirlendi (1 Aralık 2026). Bir adım bitmeden sonrakine geçilmez.

## Kramponomi
1. **Değer düzeltmesi**: göreli küçük kulüplerin şişmesini önle (kulüp gücü göstergesi, yalnızca aşağı çeker). *Sürüyor.*
2. **Geri bildirim**: sitede/uygulamada "Bize yazın" sayfası (sunucusuz: form hizmeti veya e-posta). KVKK aydınlatma notu eklenir.
3. **Arayüz güncellemesi**: canlı bakarak birlikte düzenleme (yazı tipi, renkler, boşluklar).
   - Tıklamalı menüleri ekranın altına taşı (telefonda başparmakla erişilen alt sekme çubuğu).
4. **Fantezi lig oyunu** — *ERTELENDİ (kullanıcı kararı, 1 Ara 2026): gelir gelip sunucu kurulunca baştan, temiz kurulacak. Araştırma ve taslak: FANTEZI.md.*: TFF Fantezi Lig benzeri bir oyun yapılabilir mi araştırılacak.
   - Kramponomi değerleriyle kadro kurma / bütçe fikri; kendi kurallarımız ve tasarımımız (TFF'nin adı, logosu, görünümü kullanılmaz).
   - Sunucu şimdilik yok: oyun sunucusuz kurgulanacak. Kadro telefonda/tarayıcıda saklanır, puanlar sitenin günlük güncellenen verisinden hesaplanır. Hesap, ortak sıralama ve arkadaş ligleri sunucu gerektirir; sonraya kalır.
   - Araştırılacak: puanlama için gereken veri (gol, asist, kart, dakika) kaynaklarımızda var mı; ödül verilmeyecek (yasal yük olmasın).
5. **Mobil uygulama**: mağazaya konacak sürüm, siteyle aynı kaynaktan (API) beslenir. En son aşama.
   - **Gelir modeli: freemium.** Uygulama ücretsiz ve reklamlı.
     - **Şimdi: tek seferlik satın alma** — tek özelliği reklamları kaldırmak.
     - **Sonra: abonelik** — sunucu gerektiren / sürekli hizmetler gelince: bildirimler, forum, fantezi lig kozmetikleri (ileride çeşitlenecek). Abonelikte reklamsız kullanım da dahil.
     - Tek seferlik alım yapmış kullanıcı abonelik özelliklerini isterse kırılmaz: geri bildirimden yazdığında Play promosyon koduyla ücretsiz abonelik süresi verilir.
   - Reklam: uygulamada AdMob, sitede AdSense (trafik oluşunca). Reklamlar yazıları/bilgileri kapatmayacak.
   - **Reklam kuralları (kullanıcının şartı: kullanıcı sürekli reklam görmez, bilgi kapatılmaz)**:
     1. **Açılış tam ekranı**: en fazla **4 saatte bir**. İlk kurulumdaki ilk açılışta yok; uygulamaya geri dönüşlerde 4 saat dolmadıkça yok; kapatma düğmesi net.
     2. **Üst/alt küçük reklam şeridi**: ekranın tamamı değil, küçük bir şerit (uyarlanabilir banner, ~50-60 px yüksekliğinde). Sabit durmaz; sayfayla birlikte kayar, aşağı inildikçe yukarı çıkıp kaybolur. Alt menü çubuğunun üstüne/yanına yapışık konmaz (yanlışlıkla tıklama).
     3. **Bilgi arası reklam**: yalnızca yeterince içerik okunduktan sonra. Başlangıç ölçüsü **~1000 kelime** (haber/yöntem gibi yazılarda); liste sayfalarında (kadro, puan durumu, maçlar) karşılığı **yaklaşık 3 ekran boyu** içerik. Sayfada bu kadar içerik yoksa bilgi arası reklam hiç çıkmaz. Eşik canlı veriye göre artırılıp azaltılabilir (tek bir ayardan).
     4. Her reklamda görünür "Reklam" etiketi; reklam bir ekranda en fazla bir tane; tıklanabilir öğelerin dibine konmaz; içerik her zaman reklamdan fazla.
     5. Reklamsız sürüm satın alınınca hepsi kalkar.
     6. Sitede: girişte geri sayımlı tam ekran yok (Better Ads); tam ekran yalnızca sayfa geçişinde (Google vignette), aynı 4 saat sınırıyla; şerit ve bilgi arası kurallar aynı.
   - Gerekirse lisanslı veri sağlayıcı (reklamlı yayına geçmeden önce karar).
   - "Reklamsız" satın alma mağazanın kendi ödeme sistemiyle (Google Play Billing / Apple uygulama içi satın alma); sunucu gerekmez, satın alma mağaza hesabına bağlı kalır, cihaz değişince geri yüklenir. Mağaza payı küçük geliştiricide %15.
   - KVKK/GDPR: kişiselleştirilmiş reklam için onay ekranı; iOS'ta izleme izni (ATT). Gizlilik politikası sayfası gerekecek.

## Sonra
- **mobil-butce-app-1**: çökmelerin nedeni bulunup düzeltilecek; mobil-butce-app ile karşılaştırılıp (onayla) arşivlenecek.
- **Oyun (Steam)**: mobil mağazaya taşınması duruma göre konuşulacak.

## Onay bekleyen
- Bölgesel Amatör Lig (beklemede), diğer ülkelerin alt ligleri.

## Eklenenler (2 Ara 2026)
- **Karşılaştır**: oyuncu-oyuncu, kulüp-kulüp, lig-lig (farklı tür seçilince uyarı); alt bantta seçim; /karsilastir/ sayfası API'den okur.

## Değer çarpanı sorunu (2 Ara 2026) — YAPILDI
- Örnek: Başakşehir kadro toplamı €26,9 mn, en değerlisi Skov Olsen €2,9 mn: gerçekçi değil.
- Teşhis: kulüp gücü Başakşehir'de sorun değil (x1,18). Sorun Süper Lig tabanının ortanca kulüp için çok düşük
  olması (0,91; TFF 1. Lig tabanı 1,06'dan bile düşük) ve kulüp gücü üssünün dik olması (GS x8,1).
  Kalibrasyondaki bedellerin çoğu orta kulüplerin bedelsiz/ucuz transferleri olduğu için orta sınıf aşağı çekiliyor.
- Seçenekler: (1) kariyer çarpanı: oyuncunun önceki kulüp/lig düzeyi (data/careers.json) — büyük ligden gelen
  oyuncu değerini kısmen taşır; (2) kulüp gücü üssünü yumuşatıp tabanı yeniden uydurmak; (3) bedelsiz transferleri
  kalibrasyondan çıkarıp yalnız ödenmiş bonservislerle uydurmak; (4) milli takım oyuncusu çarpanı (veri kaynağı aranacak).
- Ölçüt: kişisel görüş değil; ödenmiş bedellerle uyum (hata) ve lig toplamı/dağılımı birlikte.
- **Sonuç (2 Ara gece)**: 231 ödenmiş bedelle test. Kulüp gücü üssü 0,92 en iyi (yumuşatmak hatayı artırıyor).
  Yeni çarpan: milli oyuncu x1,11. Lig tabanları bedellere göre: SL x1,13, Championship x0,46, Serie A x0,75, diğer
  üst ligler x0,79-0,87. Yaş/mevki küçük düzeltmeler. Dışarıda bırakmalı doğrulama RMS 0,629 -> 0,566.
  Başakşehir 26,9 -> 31,8 mn; bedel verisi orta sınıf SL için daha fazlasını desteklemiyor.

## Formül v2 yayında (2 Ara 2026)
- Rol ağırlıklı kulüp gücü, performans 0,80-1,30, seviye 1,43, bedel kanıtıyla seviye harmanlama (orta kural), milli x1,11.
- Araçlar: tools/fit.py (bedel testi), tools/fees.py (bedel verisi), tools/level_check.py (seviye kanıtı), tools/v2_bases.py, tools/v2_compare.py.
- Sırada: lig lig gözden geçirme (kullanıcıyla), kanıtı olmayan oyuncuların seviyeleri.
