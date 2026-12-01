# Kramponomi veri API'si (v1)

Site ve uygulama **tek kaynaktan** beslenir: `data/` klasörü. `python3 build.py` her derlemede hem HTML sayfalarını hem bu JSON dosyalarını üretir (`docs/api/v1/`), GitHub Pages ikisini birlikte yayınlar. Site güncellendiği anda uygulama da güncel veriyi görür; veri değişikliği için mağazaya yeni sürüm gerekmez.

Kök: `https://goldstein-prog.github.io/spor-sitesi/api/v1/`

| Dosya | İçerik |
|---|---|
| `meta.json` | `version` (verinin parmak izi; değişmediyse yeniden indirmeye gerek yok), `data_date`, `value_date`, `next_revalue`, `season`, `counts`, `feedback` (geri bildirim formu), `feedback_prefill` (önceden doldurma için form adresi ve alan kimlikleri: konu, ilgili, mesaj, eposta) |
| `ligler.json` | ligler: `id`, `name`, `short`, `country`, `flag`, `tier` (1 = üst lig), `clubs`, `players` |
| `lig/<id>.json` | lig bilgisi + `standings` (puan durumu) + `clubs` (kulüp özetleri, kadro değerine göre sıralı) |
| `kulup/<slug>.json` | kulüp özeti + `squad` (oyuncular, değere göre sıralı) + `source` |
| `maclar.json` | son 8 gün ve önümüzdeki 8 günün maçları: `id, league, date, completed, home, away, score, prob {home, draw, away}` |
| `mac/<id>.json` | maç önizlemesi: kazanma ihtimali, beklenen gol (`xg`), takım başına `teams.<slug>`: `source` (son maç / resmî), `formation`, `xi` (`name, slug, jersey, line` 0=kaleci 1=defans 2=orta saha 3=forvet, `value`), `out` (son maçın kadrosunda olmayan düzenli oyuncular), `banned` (kırmızı kart), `form` (G/B/M) |
| `haberler.json` | son 200 haber: `id, date, league, title, lead, body (paragraflar), players, clubs, source {name, url}` |
| `oyuncular.json` | tüm oyuncular (kısa kayıt + `club`, `league`), arama ve sıralama için |

Oyuncu kaydı: `slug, name, num, pos (KL/DF/OS/FV), age, nat, apps, sub, goals, assists (yoksa null), value (milyon €), url`.
Kulüp özeti: `slug, name, league, city, stadium, total (milyon €), avg_age, foreign, players, kit ([ana renk, ikinci renk]), url`.

## Uygulama için önerilen akış
1. Açılışta `meta.json` indir; `version` önbellektekiyle aynıysa önbellekten göster.
2. Farklıysa ihtiyaç duyulan dosyaları yeniden indir (önce `ligler.json`, açılan ekrana göre `lig/…`, `kulup/…`).
3. Bağlantı yoksa son indirilen veriyi göster.

## PWA
Site yüklenebilir uygulamadır (`manifest.webmanifest`, `sw.js`): sayfalar ve API ağdan alınır, bağlantı yoksa önbellekten gösterilir; statik dosyalar (yazı tipi, forma, stil) önbellekten. Service worker sürümü veri parmak iziyle değişir, site güncellenince eski önbellek silinir.

Alan eklemek geriye uyumludur; alan silmek veya anlamını değiştirmek gerekirse `v2` açılır, `v1` bir süre yayında kalır.
