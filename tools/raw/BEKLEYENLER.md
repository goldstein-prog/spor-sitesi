# Henüz yayınlanmayan / eksik kulüpler (30 Kasım 2026)

Ham kadro dosyaları ESPN API'den `tools/espn_fetch.py fetch` ile alınır (Ad|No|Mevki|Yaş|Uyruk|Maç|Yedek|Gol|Asist). Süper Lig'in eski elle alınmış dosyaları kökte, güncel olanlar `super-lig/` klasöründe.

## DEĞER GÜNCELLEMESİ GÖREVİ İÇİN GÜNCEL KURALLAR (12 Aralık 2026, kullanıcı kararı — görev talimatıyla çelişirse bunlar geçerli)
- **API-Football kullanılmaz.** Görev talimatındaki API-Football adımını atla.
- Sitede **45 lig** var. Polonya, Çekya, İsviçre, Ukrayna ve Romanya ESPN'de değil; resmî lig sitelerinden gelir. Kadro tazelemede ESPN liglerine ek olarak:
  `python3 tools/resmi_ligler.py fetch all --yeniden` ve ardından `python3 tools/resmi_ligler.py apply all` (sonra `tools/europe_tiers.py`). Bir site hata verirse o ligi eski hâliyle bırak, rapora yaz.
- Yeni sezonda tools/resmi_ligler.py'deki sezon kimlikleri (Cekya.SEASON, Ukrayna.SEASON/TOUR, Isvicre.COMP) sitelerden doğrulanıp güncellenmeli.
- Romanya'da resmî kaynakta mevkisi ya da yaşı belirtilmeyen oyuncular bilinçli olarak gizlidir (kulüp sayfasında not var). Romanya'da uyruk ve asist yok; Ukrayna ve Romanya'da asist yok (no_assists).
- Yıldız seviyesi kuralında (talimat adım 2) asisti olmayan liglerde yalnız gol kullanılır.
- **Haber seçimi önceliğe göre** (haber görevi için): sabit sayı yok; "en fazla 6" bir üst sınırdır, hedef değildir. Yalnızca önemli haberleri yaz: sitedeki ligleri, kulüpleri ve oyuncuları doğrudan ilgilendiren resmî gelişmeler (transfer, fesih, teknik direktör değişikliği, uzun sakatlık, rekor, büyük maç), öncelik Türk kulüpleri, Türk oyuncular ve Süper Lig. Yabancı transfer söylentileri ve önemsiz açıklamalar yazılmaz; önemli bir şey yoksa o çalışmada haber yazmamak doğrudur.
- **Yeni lig eklenmez** (kullanıcı kararı, 12 Aralık 2026): mevcut 45 lig korunur, genişleme durduruldu.
- **Serbest oyuncular** (haber görevi için): sözleşme feshi/bitişinde oyuncuyu kulüpten çıkarırken `data/free_agents.json`'a ekle (README "Olay bazlı değerleme" bölümündeki şema). Serbest oyuncu imza atınca listeden çıkar (sitedeki kulübe gidiyorsa build.py kendisi çıkarır).
- Bu beş ligin tabanları tahminidir (base_src "tahmin"); yeterli ödenmiş bedel birikirse kanıtla güncellenip yöntem sayfasındaki not düzeltilir.

- **Aralık değerlemesi notu**: Sevilla'daki Pepe Carmona (José Ángel Carmona) kaydı yanlıştı (31 yaş, forvet). 28 Kasım'da düzeltildi (24 yaş, defans), değeri Aralık sonu toplu değerlemede düzelecek.

- **Ligue 1**: 27 Kasım 2026'da yayınlandı (18/18 kulüp, PSG dahil).
- **Bundesliga**: tamamlandı (18/18).
- **Serie A**: tamamlandı (20/20).
- **La Liga**: tamamlandı (20/20). Málaga 28 Kasım'da eklendi (ESPN'in lige özel kadro sayfası `/team/squad/_/id/99/league/ESP.1` 2026-27 LALIGA verisini veriyor; genel kadro sayfası hâlâ geçen sezonun toplamlarını gösteriyor).

Eksik kulüp yok. Not (30 Kasım): Amed, Gençlerbirliği, Samsunspor ve Gaziantep FK güncellendi. Borussia Dortmund, FC Augsburg, RB Leipzig ve SC Freiburg kadro istatistikleri güncellenmedi; ESPN kadro verisi 27 Kasım'dakiyle aynıydı (11. hafta maçları yok, gol toplamı tutmadı). Sonraki günlük güncellemede yeniden denenecek. Yeni lig açmak kullanıcı onayı gerektirir (bkz. data/expansion_queue.json).

Kural: doğrulanmamış veya geçen sezona ait veri eklenmez.

## Türkiye alt ligleri
- **Trendyol 1. Lig**: 28 Kasım 2026'da yayınlandı (20/20 kulüp, 561 oyuncu). 111 oyuncunun mevkisi doğrulanamadı (`pos_src: tahmin`, orta saha varsayıldı); en çok Pendikspor, İstanbulspor ve Manisa FK'da.
- Puan durumu bölgeleri (2 direkt yükselme, 3-6 play-off, son 4 düşme) 2025-26 düzenine göre; 2026-27 statüsü doğrulanmalı.
- **Nesine 2. Lig**: 28 Kasım 2026'da yayınlandı. Beyaz Grup 18 kulüp/444 oyuncu, Kırmızı Grup 17 kulüp/423 oyuncu (TFF tablosunda Kırmızı Grup 17 takım). 249 oyuncunun mevkisi tahmin (%29). Adana Demirspor -55 ve Hatayspor -5 puanla TFF tablosundaki gibi (puan silme).
- Bölgeler: 2. Lig'de lider direkt yükselme, 2-5 play-off, son 3 düşme.
- **Nesine 3. Lig**: 28 Kasım 2026'da yayınlandı. 3 grup, 53 kulüp, 1315 oyuncu. Yeni Malatyaspor'un TFF'de kadrosu yok (maçlara çıkmıyor, -3 puan): sadece puan durumunda.
- **Vikipedi** (28 Kasım): 109 kulüpten 93'ünde renk, 46'sında mevkili kadro. Yanlış eşleşen 3 sayfa iptal edildi (Kartal Bulvarspor, Sebat Spor, Niğde Belediyespor). Renksiz kalan 16 kulüp varsayılan forma ile.
- Tahmini mevki kalanlar: 1. Lig 15, 2. Lig 191, 3. Lig 396.
- 3. Lig'de editör seviyesi verilmedi (hepsi varsayılan 3 / genç 2,5).
- Türkiye alt ligleri profesyonel kademede tamam. Sonraki adaylar: Bölgesel Amatör Lig (onay gerekir) veya diğer ülkelerin alt ligleri (onay gerekir).

## Avrupa ikinci ligleri (28 Kasım 2026)
- Championship, LaLiga 2, Serie B, 2. Bundesliga, Ligue 2 yayında (102 kulüp, 2621 oyuncu, kaynak ESPN).
- **Liga Portugal 2**: 30 Kasım 2026'da yayınlandı (18 kulüp, 572 oyuncu). Kaynak: ligaportugal.pt'nin veri sunucusu (ağ izni + bu araca kullanıcı izni gerekir). Çekim yavaştır (oyuncu başına 2 istek, ~45 dk); araç kesintide kaldığı yerden devam eder.
- Puan durumu bölgeleri (direkt/play-off/düşme): Championship 2/3-6/3, LaLiga 2 2/3-6/4, Serie B 2/3-8/3, 2. Bundesliga 2/3 (baraj)/2, Ligue 2 2/3-5/2.

## Diğer Avrupa ligleri (1 Aralık 2026)
- Yayında (ESPN, 2026-27 / 2026 sezonu): Eredivisie, Belçika Pro Lig, İskoçya Premiership, Avusturya Bundesliga, Yunanistan Süper Lig, Danimarka Superliga, Norveç Eliteserien, İsveç Allsvenskan, Rusya Premier Ligi (129 kulüp, 3385 oyuncu).
- Kulüp kademeleri: `tools/europe_tiers.py` (büyük kulüplere +0,5/+1 seviye). `espn_fetch.py apply` sonrası yeniden çalıştırılmalı (yeni oyuncular varsayılan seviyeyle gelir).
- Tabanlar: Eredivisie/Belçika/İskoçya ödenen bedellerden; Rusya, Yunanistan, Danimarka, Avusturya, Norveç, İsveç **tahmin** (bkz. yöntem sayfası). Kalibrasyon bedelleri: Sano, Mijnans, Marcos Leonardo, Caio Henrique, Nacho Ferri, Lammers (Eredivisie); Durosinmi, Antman (Belçika); Høgh, Durán (İskoçya); Felipe Augusto (Rusya, tek bedel, kullanılmadı); Balbo, Matoshi (Avusturya); Slisz (Danimarka).
- Stat/şehir/kapasite Vikipedi'den yavaş doluyor (`tools/espn_new_league.py fill <lig>`); kapasite olmadan kulüp gücü yalnızca puan sırasıyla.
- **Bekleyen**: İsviçre, Romanya, Kıbrıs (ESPN geçen sezon verisi veriyor), Polonya, Çekya, Hırvatistan, Sırbistan, Ukrayna, Macaristan, Bulgaristan (ESPN'de yok) — başka kaynak gerekiyor. İsrail kullanıcı kararıyla eklenmiyor.
- Not: oyuncu adresleri ø/æ harflerini düşürüyor (ör. "kasper-hgh"); mevcut adresleri bozmamak için değiştirilmedi.

## Amerika, Asya, Afrika (1 Aralık 2026)
- Yayında (ESPN): MLS, Brezilya Série A, Arjantin LPF, Liga MX, Kolombiya, Şili, Suudi Pro Lig, J1 Lig, Çin Süper Lig, A-League, Hindistan Süper Lig, Güney Afrika Premiership (233 kulüp, 6409 oyuncu).
- MLS kadrosu `?season=2026` ile (yoksa istatistiksiz geliyor); Kolombiya puan durumu `?seasontype=5` (Clausura); MLS ve Arjantin grupları tek tabloda puana göre.
- Uruguay eklenmedi: ESPN kadro istatistiği vermiyor.
- Arjantin'de 8 kulübün (River Plate, Independiente, Lanús, Rosario Central, Huracán, Gimnasia LP, Belgrano, Independiente Rivadavia) ESPN maç sayıları eksik: istatistik "doğrulanamadı" sayılıyor (`stats_note`). River/Boca bu yüzden olması gerekenden düşük; veri düzelince yeniden değerlendirilecek.
- Tabanlar: yalnız Liga MX ödenen bedellerden (lig içi transferler). Suudi/MLS/Brezilya kulüplerinin Avrupa'dan aldığı oyuncuların bedelleri Avrupa piyasasını yansıttığı için kullanılmadı; diğerleri tahmin.
- Yıldızlar: `tools/europe_tiers.py` STARS (Suudi, MLS, Brezilya, Meksika).
- Milford FC (Güney Afrika): ESPN'de kadro yok.
