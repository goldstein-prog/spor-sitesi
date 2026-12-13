// Kramponomi: sitenin herkese açık maç listesini (api/v1/maclar.json) tahmin oyununun maç tablosuna aktarır,
// biten maçları puanlar. Saatlik zamanlanmış görev (pg_cron) çağırır. Kaynak verisi zaten herkese açık; işlem idempotent.
import { createClient } from "npm:@supabase/supabase-js@2.45.4";

const SRC = "https://goldstein-prog.github.io/spor-sitesi/api/v1/maclar.json";

Deno.serve(async () => {
  const db = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!);
  const r = await fetch(SRC + "?t=" + Date.now());
  if (!r.ok) return new Response(JSON.stringify({ error: "kaynak " + r.status }), { status: 502 });
  const list: any[] = await r.json();
  const toInt = (x: unknown) => { const n = parseInt(String(x ?? ""), 10); return Number.isFinite(n) ? n : null; };
  const rows = list.map((m) => ({
    id: String(m.id), league: m.league, home: m.home, away: m.away, kickoff: m.date,
    completed: !!m.completed,
    hs: m.completed && m.score ? toInt(m.score[0]) : null,
    aws: m.completed && m.score ? toInt(m.score[1]) : null,
    p_home: m.prob?.home ?? null, p_draw: m.prob?.draw ?? null, p_away: m.prob?.away ?? null,
    updated_at: new Date().toISOString(),
  }));
  // oynanmamış maçta ihtimaller güncellenir; bitmiş maçın ihtimali, maç öncesi son değer olarak korunur
  const { data: existing } = await db.from("matches").select("id,completed,p_home,p_draw,p_away").in("id", rows.map((x) => x.id));
  const old = new Map((existing ?? []).map((x: any) => [x.id, x]));
  for (const x of rows) {
    const o: any = old.get(x.id);
    if (x.completed && o && o.p_home != null) { x.p_home = o.p_home; x.p_draw = o.p_draw; x.p_away = o.p_away; }
  }
  for (let i = 0; i < rows.length; i += 500) {
    const { error } = await db.from("matches").upsert(rows.slice(i, i + 500));
    if (error) return new Response(JSON.stringify({ error: error.message }), { status: 500 });
  }
  const { data: todo } = await db.from("matches").select("id").eq("completed", true).eq("settled", false);
  let settled = 0;
  for (const t of todo ?? []) { const { error } = await db.rpc("settle_match", { mid: t.id }); if (!error) settled++; }
  return new Response(JSON.stringify({ matches: rows.length, settled }), { headers: { "Content-Type": "application/json" } });
});
