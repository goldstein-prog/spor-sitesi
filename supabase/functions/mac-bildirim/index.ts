// Kramponomi: oynanan maçları ESPN'den izler; başlangıç, gol, gol iptali ve maç sonunu FCM konularına (t_<kulüp>) gönderir.
// pg_cron her dakika, yalnız maç saatlerinde çağırır. Kimin hangi takımı takip ettiği burada TUTULMAZ (abonelik FCM'de).
// Secret: FCM_SERVICE_ACCOUNT (Firebase hizmet hesabı JSON'u). Yoksa durum izlenir ama bildirim gönderilmez.
import { createClient } from "npm:@supabase/supabase-js@2.45.4";
import { espnGun, ileti, oku, olaylar, type Durum, type Mac } from "./core.ts";

const SITE = "https://goldstein-prog.github.io/spor-sitesi";
const ESPN = "https://site.api.espn.com/apis/site/v2/sports/soccer";
const json = (x: unknown, status = 200) => new Response(JSON.stringify(x), { status, headers: { "Content-Type": "application/json" } });
const al = async (u: string) => {
  const r = await fetch(u, { signal: AbortSignal.timeout(10000) });
  if (!r.ok) throw new Error(`${r.status} ${u}`);
  return r.json();
};

let sozluk: { t: number; v: { espn: Record<string, string>; kulup: Record<string, string> } } | null = null;
async function sozlukAl() {
  if (!sozluk || Date.now() - sozluk.t > 3600e3) sozluk = { t: Date.now(), v: await al(`${SITE}/api/v1/bildirim.json`) };
  return sozluk.v;
}

const b64 = (x: Uint8Array | string) =>
  btoa(typeof x === "string" ? x : String.fromCharCode(...x)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
let jeton: { son: number; v: string } | null = null;
async function fcmJeton(sa: any) {
  if (jeton && jeton.son > Date.now() + 60e3) return jeton.v;
  const simdi = Math.floor(Date.now() / 1000);
  const govde = b64(JSON.stringify({ alg: "RS256", typ: "JWT" })) + "." + b64(JSON.stringify({
    iss: sa.client_email, scope: "https://www.googleapis.com/auth/firebase.messaging", aud: "https://oauth2.googleapis.com/token", iat: simdi, exp: simdi + 3600,
  }));
  const der = Uint8Array.from(atob(sa.private_key.replace(/-----[^-]+-----|\s/g, "")), (c) => c.charCodeAt(0));
  const k = await crypto.subtle.importKey("pkcs8", der, { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" }, false, ["sign"]);
  const imza = new Uint8Array(await crypto.subtle.sign("RSASSA-PKCS1-v1_5", k, new TextEncoder().encode(govde)));
  const r = await fetch("https://oauth2.googleapis.com/token", {
    method: "POST", body: new URLSearchParams({ grant_type: "urn:ietf:params:oauth:grant-type:jwt-bearer", assertion: `${govde}.${b64(imza)}` }),
  });
  if (!r.ok) throw new Error(`Google jetonu alınamadı: ${r.status}`);
  const j = await r.json();
  jeton = { son: Date.now() + j.expires_in * 1000, v: j.access_token };
  return jeton.v;
}

async function gonder(sa: any, msg: unknown) {
  const tok = await fcmJeton(sa);
  for (let i = 0; ; i++) {
    const r = await fetch(`https://fcm.googleapis.com/v1/projects/${sa.project_id}/messages:send`, {
      method: "POST", headers: { Authorization: `Bearer ${tok}`, "Content-Type": "application/json" }, body: JSON.stringify(msg),
    });
    if (r.ok) return;
    const hata = `FCM ${r.status}: ${(await r.text()).slice(0, 300)}`;
    if (i >= 2 || (r.status < 500 && r.status !== 429)) throw new Error(hata);
    await new Promise((x) => setTimeout(x, 1000 * 2 ** i));
  }
}

Deno.serve(async () => {
  const db = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!);
  const simdi = Date.now();
  const { data: maclar, error } = await db.from("matches").select("id,league,home,away,kickoff,mac_durum(state,hs,aws)")
    .gte("kickoff", new Date(simdi - 4 * 3600e3).toISOString()).lte("kickoff", new Date(simdi + 10 * 60e3).toISOString());
  if (error) return json({ hata: error.message }, 500);
  const acik = (maclar ?? []).map((m: any) => ({ ...m, eski: (Array.isArray(m.mac_durum) ? m.mac_durum[0] : m.mac_durum) ?? null as Durum | null }))
    .filter((m: any) => m.eski?.state !== "post");
  if (!acik.length) return json({ mac: 0 });

  const soz = await sozlukAl();
  const saHam = Deno.env.get("FCM_SERVICE_ACCOUNT");
  const sa = saHam ? JSON.parse(saHam) : null;
  const hatalar: string[] = [], gonderilen: string[] = [];

  await Promise.all([...new Set(acik.map((m: any) => m.league as string))].filter((l) => soz.espn[l]).map(async (lig) => {
    const ligMac = acik.filter((x: any) => x.league === lig);
    const canli = new Map<string, Mac>();
    for (const gun of new Set(ligMac.map((m: any) => espnGun(m.kickoff)))) {
      try {
        const d = await al(`${ESPN}/${soz.espn[lig]}/scoreboard?dates=${gun}&limit=200`);
        for (const x of d.events ?? []) { const y = oku(x); if (y) canli.set(y.id, y); }
      } catch (e) { hatalar.push(String(e)); }
    }
    for (const m of ligMac) {
      const y = canli.get(m.id);
      if (!y) continue;
      const e: Durum | null = m.eski;
      if (e && e.state === y.state && e.hs === y.hs && e.aws === y.aws) continue;
      const yeni = { state: y.state, hs: y.hs, aws: y.aws, updated_at: new Date().toISOString() };
      // Önce durumu sahiplen: aynı anda iki çağrı olsa da bildirimi yalnız satırı değiştiren gönderir
      const q = e
        ? db.from("mac_durum").update(yeni).eq("match_id", m.id).eq("state", e.state).eq("hs", e.hs).eq("aws", e.aws).select("match_id")
        : db.from("mac_durum").upsert({ match_id: m.id, ...yeni }, { onConflict: "match_id", ignoreDuplicates: true }).select("match_id");
      const { data: benim, error: yz } = await q;
      if (yz) { hatalar.push(yz.message); continue; }
      if (!benim?.length) continue;
      const url = `${SITE}/tr/mac/${m.home}-${m.away}-${m.id}/`;
      for (const o of olaylar(e, y, soz.kulup[m.home] ?? m.home, soz.kulup[m.away] ?? m.away)) {
        try {
          if (sa) await gonder(sa, ileti(o, m.id, m.home, m.away, url));
          gonderilen.push(`${o.baslik} | ${o.metin}`);
        } catch (h) { hatalar.push(String(h)); }
      }
    }
  }));
  if (hatalar.length) console.error(hatalar.join("\n"));
  return json({ mac: acik.length, fcm: !!sa, olay: gonderilen, hata: hatalar });
});
