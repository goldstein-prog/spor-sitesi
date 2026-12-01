# Fantezi lig: araştırma ve tasarım (1 Aralık 2026)

Kendi kurallarımız ve tasarımımızla; TFF Fantezi Lig'in adı, logosu ve görünümü kullanılmaz. Sunucu yok, ödül yok.

## 1. Veri yeterli mi? — Evet
ESPN maç özetinde (zaten maç sayfaları için çektiğimiz `summary`) her oyuncu için maç başına şunlar var:
ilk 11 / yedek, oyuna giriş-çıkış (dakikası olay akışından), gol, asist, sarı/kırmızı kart, kendi kalesine gol,
kurtarış, yenilen gol, isabetli şut, faul. Bunlar klasik fantezi puanlamasına yetiyor.
Eksik: dakika doğrudan yok (oyuncu değişikliği dakikasından hesaplanır), "bonus puan" türü gelişmiş istatistik yok.

## 2. Puanlama (taslak, kendi kurallarımız)
| Olay | KL | DF | OS | FV |
|---|---|---|---|---|
| Oynadı (1-59 dk) | 1 | 1 | 1 | 1 |
| 60+ dakika | 2 | 2 | 2 | 2 |
| Gol | 6 | 6 | 5 | 4 |
| Asist | 3 | 3 | 3 | 3 |
| Gol yemedi (60+ dk) | 4 | 4 | 1 | – |
| Her 3 kurtarış | 1 | – | – | – |
| Her 2 yenilen gol | -1 | -1 | – | – |
| Sarı / kırmızı kart | -1 / -3 | | | |
| Kendi kalesine gol | -2 | | | |
| Kaptan | puan x2 | | | |

## 3. Oyun kurgusu (sunucusuz)
- **Kadro**: 15 oyuncu (2 KL, 5 DF, 5 OS, 3 FV), aynı kulüpten en fazla 3; ilk 11 + kaptan.
- **Bütçe**: Kramponomi piyasa değerinden türetilen "oyun fiyatı" (ör. 4,0-13,0 arası ölçek). Sitenin değerleri oyunun
  ekonomisi olur: bu, oyunu sitemize bağlayan özgün fikir.
- **Hafta**: ligin haftası; son işlem saati = haftanın ilk maçının başlangıcı. Haftada 1 ücretsiz transfer, fazlası -4.
- **Saklama**: kadro telefonda/tarayıcıda (localStorage). Kaybolmasın diye "kadro kodu" ile dışa/içe aktarma.
- **Arkadaş ligi, sunucusuz**: herkesin kadro kodu kısa bir metin. Kodları bir "mini lig" sayfasına yapıştırınca puanlar
  aynı herkese açık veriden hesaplanır ve sıralama çıkar. Hesap ve sunucu gerekmez.
- **Puan verisi**: günlük otomatik güncelleme (GitHub Actions) maç özetlerinden `api/v1/fantezi/<lig>/<hafta>.json`
  üretir (oyuncu başına olay listesi ve puan). Site ve uygulama aynı dosyayı okur.

## 4. Sınırlar ve riskler
- Son işlem saati tarayıcıda denetlenir; hile mümkün. Ödül olmadığı için kabul edilebilir.
- Telefon değişince kadro kodu ile taşınır; kod saklanmazsa kadro kaybolur.
- Herkese açık genel sıralama sunucu ister: sonraya (abonelik aşaması).
- Veri lisansı: ESPN verisi; reklamlı yayından önce lisanslı kaynak kararı (YUKUMLULUKLER.md).

## 5. Uygulama planı
1. `tools/matches.py`: maç özetlerinden oyuncu satırlarını sakla (dakika hesabıyla).
2. `tools/fantasy.py`: haftalık puan dosyaları + oyun fiyatları.
3. Site: /fantezi/ (kadro kurma, haftalık puan, kadro kodu, mini lig). Önce yalnız Süper Lig.
4. Bir hafta gölge modda puan hesaplayıp elle kontrol; sonra yayın.
Tahmini iş: 3-4 oturum.
