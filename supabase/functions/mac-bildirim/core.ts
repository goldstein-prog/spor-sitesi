// Maç bildirimi mantığı (ağ ve veritabanı yok; testi: core.test.mjs)
export type Durum = { state: string; hs: number; aws: number };
export type Olay = { tur: "basladi" | "gol" | "iptal" | "bitti"; baslik: string; metin: string };
export type Mac = Durum & { id: string; tamam: boolean; dakika: number; goller: { ev: boolean; dk: string; ad: string; ek: string }[] };

/** ESPN günleri ABD doğu saatine göre böler ve tarih aralığı kabul etmez (400): maçın ESPN günü, YYYYAAGG. */
export const espnGun = (kickoff: string) =>
  new Date(kickoff).toLocaleDateString("en-CA", { timeZone: "America/New_York" }).replace(/-/g, "");

/** ESPN scoreboard olayını sadeleştirir; skor okunamazsa null (yanlış bildirim göndermemek için). */
export function oku(ev: any): Mac | null {
  const c = ev?.competitions?.[0], t = ev?.status?.type;
  const ev_ = c?.competitors?.find((x: any) => x.homeAway === "home");
  const dep = c?.competitors?.find((x: any) => x.homeAway === "away");
  if (!t?.state || !ev_ || !dep) return null;
  const hs = t.state === "pre" ? 0 : parseInt(ev_.score, 10), aws = t.state === "pre" ? 0 : parseInt(dep.score, 10);
  if (!Number.isFinite(hs) || !Number.isFinite(aws)) return null;
  const goller = (c.details ?? []).filter((d: any) => d.scoringPlay && !d.shootout).map((d: any) => ({
    ev: String(d.team?.id) === String(ev_.id),
    dk: d.clock?.displayValue ?? "",
    ad: d.athletesInvolved?.[0]?.displayName ?? "",
    ek: d.ownGoal ? " (kendi kalesine)" : d.penaltyKick ? " (penaltı)" : "",
  }));
  return { id: String(ev.id), state: t.state, tamam: !!t.completed, hs, aws, dakika: parseInt(ev.status.displayClock, 10) || 0, goller };
}

/** Önceki durumla yenisini karşılaştırır. `eski` yoksa maç ilk kez görülüyordur: geçmiş goller bildirilmez. */
export function olaylar(eski: Durum | null, m: Mac, evAd: string, depAd: string): Olay[] {
  const skor = `${evAd} ${m.hs}-${m.aws} ${depAd}`;
  const out: Olay[] = [];
  if (!eski) {
    if (m.state === "in" && m.dakika <= 5 && m.hs + m.aws === 0) out.push({ tur: "basladi", baslik: "Maç başladı", metin: `${evAd} - ${depAd}` });
    return out;
  }
  if (eski.state === "post") return out;
  if (eski.state === "pre" && m.state === "in") out.push({ tur: "basladi", baslik: "Maç başladı", metin: `${evAd} - ${depAd}` });
  const dh = m.hs - eski.hs, da = m.aws - eski.aws;
  if (m.state === "in") {
    if (dh > 0 || da > 0) {
      const son = [...m.goller.filter((g) => g.ev).slice(-Math.max(dh, 0) || Infinity), ...m.goller.filter((g) => !g.ev).slice(-Math.max(da, 0) || Infinity)];
      // Golcü bilgisi skordan geç gelebilir: gol sayısı skorla tutmuyorsa isim yazılmaz
      const guvenli = m.goller.length === m.hs + m.aws;
      const metin = guvenli ? son.filter((g) => g.ad).map((g) => `${g.dk} ${g.ad}${g.ek}`.trim()).join(", ") : "";
      out.push({ tur: "gol", baslik: `GOL! ${skor}`, metin: metin || "Maç sayfası için dokun" });
    } else if (dh < 0 || da < 0) {
      out.push({ tur: "iptal", baslik: `Gol iptal: ${skor}`, metin: "Skor düzeltildi" });
    }
  }
  // Ertelenen/yarıda kalan maçta ESPN durumu "post" ama completed=false olur: sonuç bildirilmez
  if (m.state === "post" && m.tamam) out.push({ tur: "bitti", baslik: `Maç bitti: ${skor}`, metin: "Sonuç ve goller için dokun" });
  return out;
}

/** FCM HTTP v1 iletisi. Koşul sayesinde iki takımı da takip eden kişi tek bildirim alır. */
export function ileti(o: Olay, macId: string, ev: string, dep: string, url: string) {
  return {
    message: {
      condition: `'t_${ev}' in topics || 't_${dep}' in topics`,
      notification: { title: o.baslik, body: o.metin },
      data: { url },
      android: { priority: "high", ttl: o.tur === "bitti" ? "21600s" : "900s", notification: { channel_id: "mac", tag: `mac-${macId}` } },
    },
  };
}
