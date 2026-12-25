# Kramponomi

Futbolcu piyasa değerleri, kulüp kadro değerleri, transferler ve puan durumları.
Şu an: Trendyol Süper Lig (18), Premier Lig (20), La Liga (20), Serie A (20), Bundesliga (18), Ligue 1 (18) ve Liga Portugal (18 kulüp).
Avrupa ikinci ligleri (ESPN): Championship (24), LaLiga 2 (22), Serie B (20), 2. Bundesliga (18), Ligue 2 (18); Liga Portugal 2 (18, kaynak Liga Portugal resmî verisi: `tools/lp_fetch.py init|fetch|standings`, sonra `espn_fetch.py apply liga-portugal-2`). Yeni ESPN ligi: `python3 tools/espn_new_league.py <lig>` (kulüp dosyaları, ESPN renkleri, Vikipedi stat/şehir), sonra `espn_fetch.py map/fetch/apply/standings`, seviyeler `tools/second_tiers.py`.
Türkiye alt ligleri: Trendyol 1. Lig (20 kulüp), Nesine 2. Lig Beyaz (18) ve Kırmızı (17) grup, Nesine 3. Lig 1., 2. ve 3. grup (53 kulüp). Alt ligler ana menüde değil, ana sayfadaki "Alt ligler" bölümünde (`leagues.json` içinde `tier: 2`).

## Yapı
- `data/leagues.json` ligler (lig tabanı katsayısı dahil)
- `data/clubs/<lig>/<kulüp>.json` kadrolar: ad, no, mevki, yaş, uyruk, maç, yedek, gol, asist, dakika, seviye (1-10)
- `data/standings/<lig>.json` puan durumu
- `tools/espn_fetch.py` **ana veri kaynağı (ESPN API)**: `map`, `fetch`, `diff`, `apply`, `standings` komutları, `all` ile 7 lig birden. ESPN takım kimlikleri `data/espn_teams.json`, ESPN'deki doğrulanmış kayıt hataları betikteki `FIXES` listesinde
- `tools/update_squad.py` mevcut kulübü yeni ham kadroyla günceller (seviyeler korunur); `tools/<lig>.py` lig içe aktarma betikleri
- `data/editor_log.json` olay bazlı seviye değişiklikleri, `data/editor_notes.json` olay sayılmayan notlar, `data/transfers.json` transferler
- `data/values.json` dondurulmuş piyasa değerleri. Değerler yılda iki kez, transfer dönemi öncesi gece `python3 build.py --revalue` ile yeniden hesaplanır; normal derleme değerleri değiştirmez
- `data/value_history.json` her değer güncellemesinin kaydı (değer grafiği)
- `valuation.py` değer formülü, `build.py` site üretici, `tools_import.py` ham kadro dönüştürücü

## Veri güncelleme (ESPN)
```
python3 tools/espn_fetch.py fetch all      # kadroları çek -> tools/raw/<lig>/
python3 tools/espn_fetch.py diff all       # sitedekiyle karşılaştır (yazmaz)
python3 tools/espn_fetch.py apply all      # uygula (seviyeler ve değerler korunur)
python3 tools/espn_fetch.py standings all  # puan durumları
```
Farklı yazılan aynı oyuncular (ör. Emirhan Topçu / Emir Han Topcu) yaş ve forma numarasıyla eşlenir; eski ad ve seviye korunur. Yeni Türk oyuncuların adları ESPN'de Türkçe karaktersiz gelir, elle düzeltilir.

## Veri güncelleme (TFF, Türkiye alt ligleri)
ESPN Türkiye alt liglerini kapsamaz; kaynak tff.org.
```
python3 tools/tff_fetch.py fetch tff-1-lig      # maç raporları, kadrolar, oyuncu sayfaları (önbellekli) -> tools/raw/tff-1-lig/
python3 tools/tff_fetch.py espn tff-1-lig       # mevki/uyruk için ESPN eşleşmesi (sadece doğum tarihi birebir tutarsa)
python3 tools/tff_1_lig.py                      # kulüp dosyaları (seviyeler korunur)
# 2. Lig: aynı komutlar tff-2-lig-beyaz / tff-2-lig-kirmizi ile, sonra python3 tools/tff_2_lig.py
# 3. Lig: tff-3-lig-1/2/3, sonra python3 tools/tff_3_lig.py
python3 tools/tff_fetch.py raw <lig>             # indirmeden, önbellekten ham dosyaları yeniden üretir
python3 tools/wiki_enrich.py <lig> ...           # Vikipedi: kulüp renkleri ve kadro mevkileri -> tools/raw/wiki/
python3 tools/tff_fetch.py standings tff-1-lig  # puan durumu
```
- Maç, yedek ve gol TFF maç raporlarından sayılır; TFF asist kaydetmez (formül bu liglerde performansı sadece gole göre ölçer, `no_assists`).
- Mevki TFF'de yazmaz. Öncelik: ESPN (doğum tarihi eşleşmeli) > İngilizce Vikipedi kadrosu (ad + forma no) > mevki sırasıyla yazılmış ilk 11'ler > orta saha varsayımı.
- TFF kadro listesi maçlarda oynayanların %60'ından azını kapsıyorsa (bazı 3. Lig kulüpleri) güncel kadro olarak son 6 maçın kadroları alınır. Kadrosu olmayan kulüp (ör. ligden çekilmiş) sadece puan durumunda görünür.
- Değerlerin alt sınırı €25 bin (€100 bin altı 25 binlik adımla). Oyuncu kaydındaki `pos_src` alanı kaynağı gösterir.
- Varsayılan seviye 1. Lig'de 4 (19 yaş ve altı 3,5), 2. Lig'de 3,5 (3); seviye ölçeği tüm liglerde ortak.
- Uyrukta TFF lisansı esas (yabancı sayısı buna göre); ESPN uyruğu sadece TFF kodu belirsizse (GBR, PRK) kullanılır.

## Günlük puan durumu (otomatik)
GitHub Actions (`.github/workflows/gunluk-puan-durumu.yml`) her gece 01:07'de (Türkiye) `tools/update_standings.py` ile 18 ligin puan durumunu çeker, siteyi derler ve değişiklik varsa `main`'e gönderir. Elle çalıştırmak için: Actions sekmesi → Günlük puan durumu → Run workflow. Kadrolar otomatik güncellenmez: transfer dönemlerinde ve fesih/transfer gibi haberlerde elle güncellenir.

## Maçlar
`python3 tools/matches.py` (ESPN) son ve gelecek 8 günün maçlarını `data/matches/<lig>.json`'a yazar: 7 üst ligde muhtemel/resmî 11 ve formla birlikte, ESPN'deki diğer liglerde sadece fikstür ve skor (hafif mod, `light: true`; TFF ve resmî site ligleri yok); `match_pages.py` maç sayfalarını, `match_model.py` kazanma ihtimalini (açık formül, bahis oranı kullanmaz) üretir. Günlük görev günde 3 kez çalıştırır.

## Haberler
`tools/news_fetch.py` ESPN lig haber akışlarından aday haberleri ve metinlerini toplar (`tools/raw/news/candidates.json`, sitede yayınlanmaz). Editör (Claude, zamanlanmış görev, günde 3 kez) önemli adayları **kendi cümleleriyle** Türkçe yazar: `data/news/<tarih>-<slug>.json` (başlık, tek cümle giriş, 3-4 paragraf, ilgili oyuncu/kulüp slug'ları, kaynak bağlantısı). `news_pages.py` haber listesini, haber sayfalarını (haberde geçen oyuncuların değerleriyle "Kramponomi notu"), kulüp sayfalarında "Son haberler" bölümünü ve `api/v1/haberler.json`'u üretir. Kaynak metin kopyalanmaz, çevrilmez; her haberde kaynak bağlantısı bulunur.

## Veri API ve uygulama
Site ve uygulama tek kaynaktan beslenir: derleme `docs/api/v1/` altında JSON da üretir, site ayrıca PWA (yüklenebilir, çevrimdışı). Ayrıntı: `API.md`.

## Derleme
`python3 build.py` → `docs/` (GitHub Pages buradan yayınlar)

## Olay bazlı değerleme
Her oyuncu siteye eklendiği gün ilk değerini alır. Sonra değer sadece iki durumda değişir:
1. **Transfer dönemlerinden önceki gece** tüm oyuncular (`python3 build.py --revalue`).
2. **Önemli bir olayda** sadece o oyuncu: `data/revalue_requests.json` dosyasına `{"slug": "...", "reason": "kısa Türkçe gerekçe"}` eklenir, sonraki normal `python3 build.py` sadece o oyuncunun değerini yeniden hesaplar, değer geçmişine nedeniyle birlikte yazar ve talebi siler.

Geçerli olaylar (iki kaynakla doğrulanmış olmalı):
- Resmîleşmiş transfer veya kiralık (oyuncu yeni kulübüne taşınır, değer yeni ligin tabanıyla hesaplanır). Talep nedeni "Transfer: ..." ile başlamalı: oyuncu başka bir lige geçtiyse build.py eski ve yeni lig/kulüp çarpanlarının oranını `data/transfer_carry.json`'a bir kez yazar ve değere "Geldiği lig" çarpanı (oran^0,60) girer. Seviye kendi liginin ortalamasına göre olduğu için bu olmadan Premier Lig'den Süper Lig'e geçen oyuncunun değeri onda birine iniyordu (Richarlison €21 mn -> €2,1 mn); ödenmiş bedeller fiyatın lig değişiminde kopmadığını gösteriyor (`python3 tools/transfer_carry.py`, gamma 0,40). Bu dosya elle yazılmaz.
- Resmî açıklamayla en az 3 ay sürecek sakatlık (seviye en fazla -0,5).
- Kariyer değiştiren gelişme: ilk A milli takım çağrısı, emeklilik kararı (seviye en fazla ±0,5).
Serbest oyuncular (`data/free_agents.json`): sitedeki bir kulüpten resmî açıklamayla ayrılan (sözleşme feshi, sözleşme bitişi, kulübün duyurduğu ayrılık) oyuncu kulüp JSON'undan çıkarılırken kaydı silinmez; `items` listesine `{"name", "last_club": <kulüp slug>, "date", "reason", "record": <kulüp JSON'undaki oyuncu kaydı aynen>}` olarak eklenir. Değerini build.py son kulübüyle formülden bir kez hesaplar; elle değer yazılmaz. Oyuncu yeni kulübüne imza atınca normal transfer gibi işlenir (sitedeki kulübe eklenirse build.py onu serbest listesinden kendiliğinden çıkarır; site dışı kulübe giderse listeden elle silinir ve transfers.json'a yazılır).
Form dalgalanması, söylenti ve tek maçlık performans olay sayılmaz; transfer dönemini bekler. Transfer dışında bir oyuncu 30 günde en fazla bir kez olayla yeniden değerlenir. Seviye değişiklikleri `data/editor_log.json`'a yazılır.
