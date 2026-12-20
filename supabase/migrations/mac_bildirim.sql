-- Maç bildirimleri: her maçın son görülen durumu (kişisel veri yok). Yalnız sunucu (service_role) erişir.
create table public.mac_durum (
  match_id text primary key references public.matches(id) on delete cascade,
  state text not null, hs integer not null default 0, aws integer not null default 0,
  updated_at timestamptz not null default now()
);
alter table public.mac_durum enable row level security;
revoke all on public.mac_durum from anon, authenticated;
create index if not exists matches_kickoff_idx on public.matches (kickoff);

-- Zamanlama: yetki başlığı mevcut mac-senkron görevinden alınır (anahtar depoya yazılmaz).
select cron.schedule('mac-bildirim', '* * * * *', (
  select 'select net.http_post(url := ''https://kphoeoluvwkvqrnrpyuh.supabase.co/functions/v1/mac-bildirim'', headers := '
    || quote_literal(substring(command from '''(\{.*?\})''::jsonb')) || '::jsonb, body := ''{}''::jsonb, timeout_milliseconds := 50000)
where exists (select 1 from public.matches m left join public.mac_durum d on d.match_id = m.id
  where m.kickoff between now() - interval ''4 hours'' and now() + interval ''10 minutes'' and coalesce(d.state, '''') <> ''post'')'
  from cron.job where jobname = 'mac-senkron'));
select cron.schedule('cron-kayit-temizligi', '40 3 * * *', $$delete from cron.job_run_details where end_time < now() - interval '3 days'$$);
