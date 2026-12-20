// node --test supabase/functions/mac-bildirim/core.test.mjs
import test from "node:test";
import assert from "node:assert/strict";
import { espnGun, ileti, oku, olaylar } from "./core.ts";

const gol = (team, dk, ad, x = {}) => ({ scoringPlay: true, team: { id: team }, clock: { displayValue: dk }, athletesInvolved: [{ displayName: ad }], ...x });
const ev = (state, h, a, details = [], x = {}) => ({ id: "9", status: { displayClock: x.dk ?? "30'", type: { state, completed: x.tamam ?? state === "post" } },
  competitions: [{ competitors: [{ homeAway: "home", id: "1", score: h }, { homeAway: "away", id: "2", score: a }], details }] });
const ol = (eski, e) => olaylar(eski, oku(e), "Beşiktaş", "Rizespor").map((o) => `${o.baslik} | ${o.metin}`);
const d = (state, hs, aws) => ({ state, hs, aws });

test("başlangıç, gol, maç sonu", () => {
  assert.deepEqual(ol(null, ev("pre", "0", "0")), []);
  assert.deepEqual(ol(d("pre", 0, 0), ev("in", "0", "0")), ["Maç başladı | Beşiktaş - Rizespor"]);
  assert.deepEqual(ol(d("in", 0, 0), ev("in", "1", "0", [gol("1", "23'", "Rafa Silva")])), ["GOL! Beşiktaş 1-0 Rizespor | 23' Rafa Silva"]);
  assert.deepEqual(ol(d("in", 1, 0), ev("post", "1", "0")), ["Maç bitti: Beşiktaş 1-0 Rizespor | Sonuç ve goller için dokun"]);
});
test("yalnız yeni golün sahibi yazılır", () => {
  assert.deepEqual(ol(d("in", 1, 1), ev("in", "1", "2", [gol("1", "5'", "A"), gol("2", "9'", "B"), gol("2", "60'", "C", { penaltyKick: true })])),
    ["GOL! Beşiktaş 1-2 Rizespor | 60' C (penaltı)"]);
  assert.deepEqual(ol(d("in", 0, 0), ev("in", "1", "1", [gol("1", "5'", "A"), gol("2", "6'", "B")])), ["GOL! Beşiktaş 1-1 Rizespor | 5' A, 6' B"]);
});
test("golcü bilgisi gecikirse isim yazılmaz", () => {
  assert.deepEqual(ol(d("in", 1, 0), ev("in", "2", "0", [gol("1", "5'", "A")])), ["GOL! Beşiktaş 2-0 Rizespor | Maç sayfası için dokun"]);
});
test("ESPN günü ABD doğu saatine göre", () => {
  assert.equal(espnGun("2026-12-20T16:00:00+00:00"), "20261220");
  assert.equal(espnGun("2026-12-19T02:00:00+00:00"), "20261218");
});
test("VAR ile iptal", () => assert.deepEqual(ol(d("in", 1, 0), ev("in", "0", "0")), ["Gol iptal: Beşiktaş 0-0 Rizespor | Skor düzeltildi"]));
test("maç ortasında ilk kez görülürse eski goller bildirilmez", () => assert.deepEqual(ol(null, ev("in", "2", "0")), []));
test("ertelenen maç ve bozuk skor sessiz geçer", () => {
  assert.deepEqual(ol(d("pre", 0, 0), ev("post", "0", "0", [], { tamam: false })), []);
  assert.equal(oku(ev("in", undefined, "0")), null);
  assert.deepEqual(ol(d("post", 1, 0), ev("post", "2", "0")), []);
});
test("ileti iki takımı tek koşulda birleştirir", () => {
  const m = ileti({ tur: "gol", baslik: "x", metin: "y" }, "9", "besiktas", "caykur-rizespor", "u").message;
  assert.equal(m.condition, "'t_besiktas' in topics || 't_caykur-rizespor' in topics");
});
