# Henüz yayınlanmayan / eksik kulüpler (28 Kasım 2026)

Ham kadro dosyaları ESPN API'den `tools/espn_fetch.py fetch` ile alınır (Ad|No|Mevki|Yaş|Uyruk|Maç|Yedek|Gol|Asist). Süper Lig'in eski elle alınmış dosyaları kökte, güncel olanlar `super-lig/` klasöründe.

- **Aralık değerlemesi notu**: Sevilla'daki Pepe Carmona (José Ángel Carmona) kaydı yanlıştı (31 yaş, forvet). 28 Kasım'da düzeltildi (24 yaş, defans), değeri Aralık sonu toplu değerlemede düzelecek.

- **Ligue 1**: 27 Kasım 2026'da yayınlandı (18/18 kulüp, PSG dahil).
- **Bundesliga**: tamamlandı (18/18).
- **Serie A**: tamamlandı (20/20).
- **La Liga**: tamamlandı (20/20). Málaga 28 Kasım'da eklendi (ESPN'in lige özel kadro sayfası `/team/squad/_/id/99/league/ESP.1` 2026-27 LALIGA verisini veriyor; genel kadro sayfası hâlâ geçen sezonun toplamlarını gösteriyor).

Eksik kulüp yok. Yeni lig açmak kullanıcı onayı gerektirir (bkz. data/expansion_queue.json).

Kural: doğrulanmamış veya geçen sezona ait veri eklenmez.

## Türkiye alt ligleri
- **Trendyol 1. Lig**: 28 Kasım 2026'da yayınlandı (20/20 kulüp, 561 oyuncu). 111 oyuncunun mevkisi doğrulanamadı (`pos_src: tahmin`, orta saha varsayıldı); en çok Pendikspor, İstanbulspor ve Manisa FK'da.
- Puan durumu bölgeleri (2 direkt yükselme, 3-6 play-off, son 4 düşme) 2025-26 düzenine göre; 2026-27 statüsü doğrulanmalı.
- **Nesine 2. Lig**: 28 Kasım 2026'da yayınlandı. Beyaz Grup 18 kulüp/444 oyuncu, Kırmızı Grup 17 kulüp/423 oyuncu (TFF tablosunda Kırmızı Grup 17 takım). 249 oyuncunun mevkisi tahmin (%29). Adana Demirspor -55 ve Hatayspor -5 puanla TFF tablosundaki gibi (puan silme).
- Bölgeler: 2. Lig'de lider direkt yükselme, 2-5 play-off, son 3 düşme.
- Sıradaki: Nesine 3. Lig grupları.
