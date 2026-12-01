# Kramponomi yol haritası

Sıra kullanıcıyla birlikte belirlendi (1 Aralık 2026). Bir adım bitmeden sonrakine geçilmez.

## Kramponomi
1. **Değer düzeltmesi**: göreli küçük kulüplerin şişmesini önle (kulüp gücü göstergesi, yalnızca aşağı çeker). *Sürüyor.*
2. **Arayüz güncellemesi**: canlı bakarak birlikte düzenleme (yazı tipi, renkler, boşluklar).
   - Tıklamalı menüleri ekranın altına taşı (telefonda başparmakla erişilen alt sekme çubuğu).
3. **Fantezi lig oyunu (araştırma)**: TFF Fantezi Lig benzeri bir oyun yapılabilir mi araştırılacak.
   - Kramponomi değerleriyle kadro kurma / bütçe fikri; kendi kurallarımız ve tasarımımız (TFF'nin adı, logosu, görünümü kullanılmaz).
   - Sunucu şimdilik yok: oyun sunucusuz kurgulanacak. Kadro telefonda/tarayıcıda saklanır, puanlar sitenin günlük güncellenen verisinden hesaplanır. Hesap, ortak sıralama ve arkadaş ligleri sunucu gerektirir; sonraya kalır.
   - Araştırılacak: puanlama için gereken veri (gol, asist, kart, dakika) kaynaklarımızda var mı; ödül verilmeyecek (yasal yük olmasın).
4. **Mobil uygulama**: mağazaya konacak sürüm, siteyle aynı kaynaktan (API) beslenir. En son aşama.
   - **Gelir modeli: freemium.** Uygulama ücretsiz ve reklamlı; tek seferlik uygulama içi satın almayla reklamsız sürüm.
   - Reklam: uygulamada AdMob, sitede AdSense (trafik oluşunca). Reklamlar yazıları/bilgileri kapatmayacak.
   - **Yerleşim (kullanıcının tasarımı)**:
     - Açılışta tam ekran reklam (AdMob "uygulama açılış" biçimi). Kurallar: ilk kurulumdaki ilk açılışta gösterme, sıklık sınırı (ör. 4 saatte bir), uygulamaya geri dönüşte arka arkaya çıkmasın, kapatma düğmesi net.
     - Kaydırdıkça içerik arasında ekranın ~1/3'ü kadar reklam kutusu (orta dikdörtgen / yerel reklam). Kurallar: bir ekranda en fazla bir tane, içerik her zaman reklamdan fazla, tıklanabilir öğelerin (oyuncu satırı, düğme) hemen yanına konmaz, "Reklam" etiketi görünür.
     - Gösterim, reklamın en az yarısı 1 saniye ekranda kalınca sayılır; aşağı kaydırma gösterim artırır ama sıklık abartılırsa reklam başına kazanç düşer ve politika uyarısı riski doğar.
     - Sitede: mobil web'de giriş öncesi geri sayımlı tam ekran yasak (Better Ads); bunun yerine sayfa geçişlerinde Google'ın "vignette" tam ekranı ve içerik arası kutular.
   - Gerekirse lisanslı veri sağlayıcı (reklamlı yayına geçmeden önce karar).
   - "Reklamsız" satın alma mağazanın kendi ödeme sistemiyle (Google Play Billing / Apple uygulama içi satın alma); sunucu gerekmez, satın alma mağaza hesabına bağlı kalır, cihaz değişince geri yüklenir. Mağaza payı küçük geliştiricide %15.
   - KVKK/GDPR: kişiselleştirilmiş reklam için onay ekranı; iOS'ta izleme izni (ATT). Gizlilik politikası sayfası gerekecek.

## Sonra
- **mobil-butce-app-1**: çökmelerin nedeni bulunup düzeltilecek; mobil-butce-app ile karşılaştırılıp (onayla) arşivlenecek.
- **Oyun (Steam)**: mobil mağazaya taşınması duruma göre konuşulacak.

## Onay bekleyen
- Bölgesel Amatör Lig (beklemede), diğer ülkelerin alt ligleri.
