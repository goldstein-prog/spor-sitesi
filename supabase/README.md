# Tahmin oyunu sunucusu (Supabase)

Proje: **Kramponomi** (`kphoeoluvwkvqrnrpyuh`, Frankfurt). Şema ve yetkiler Supabase'in migration geçmişinde
(`tahmin_oyunu`, `tahmin_kolon_yetkileri`, `mac_senkron_zamanlama`, `pg_net_extensions_semasi`).

- Tablolar: `profiles` (takma ad), `matches` (sitedeki maçlar + model ihtimalleri), `predictions` (1/X/2, puan).
- RLS: tahmin yalnız maç başlamadan eklenir/değişir; `points` alanını yalnız sunucu yazar.
- Puan: doğru tahmin = round(1 / modelin o sonuca verdiği ihtimal), 1-10; yanlış 0 (`settle_match`).
- `sync-matches` Edge Function: her saat :05'te (pg_cron) sitenin `api/v1/maclar.json` dosyasını alır, maçları günceller, bitenleri puanlar.
- Herkese açık RPC'ler yalnız toplu veri döndürür: `leaderboard` (takma ad + puan), `pick_counts` (1/X/2 sayıları). `delete_my_account` kişinin kendi hesabını siler.
- Sayfa: `tahmin_page.py` → `/tr/tahmin/`. `config.json` → `tahmin.public: false` iken menüde yok, arama motorlarına kapalı.
- Google girişi Supabase panelinden açılır (Authentication → Providers → Google; Google Cloud OAuth istemcisi gerekir).
