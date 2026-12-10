// Verifica faptul ca simularea din browser reproduce rezultatele calculate in Python (pipeline/experimente.py).
// Rulare: npm test
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { evalueaza, pragLacom, putere } from "./simulare.js";
import { estimare, stareAnterioara } from "./strategii.js";

const citeste = (f) => JSON.parse(readFileSync(new URL(`../../public/data/${f}.json`, import.meta.url)));
const retea = citeste("retea");
const serii = citeste("serii");
const rezultate = citeste("rezultate");
const grup = retea.celule.map((c) => c.grup);

test("modelul de consum EARTH", () => {
  const e = retea.earth;
  assert.equal(putere(0, false, e), e.N_TRX * e.P_SLEEP);
  assert.equal(putere(0, true, e), e.N_TRX * e.P0);
  assert.equal(putere(1, true, e), e.N_TRX * (e.P0 + e.dP * e.P_MAX));
  assert.equal(putere(5, true, e), putere(1, true, e), "puterea transmisa e limitata la P_MAX");
});

test("strategia mereu pornit nu economiseste si nu pierde trafic", () => {
  const toate = retea.celule.map(() => new Array(retea.ore).fill(false));
  const r = evalueaza(serii.real, toate, grup, retea);
  assert.ok(Math.abs(r.economie) < 1e-9);
  assert.equal(r.nedeservit, 0);
});

test("celula de acoperire nu e incarcata peste limita cand estimarea e exacta", () => {
  const rep = pragLacom(serii.real, grup, 0.6, retea);
  const r = evalueaza(serii.real, rep, grup, retea);
  assert.equal(r.oreCongestie, 0);
  assert.equal(r.nedeservit, 0);
});

for (const s of ["reactiv", "lstm", "gnn", "oracol"]) {
  test(`rezultatele strategiei "${s}" coincid cu cele din Python`, () => {
    const ref = rezultate.strategii[s];
    const rep = pragLacom(estimare(s, serii), grup, ref.prag, retea);
    const r = evalueaza(serii.real, rep, grup, retea, stareAnterioara(s, retea, serii, rezultate));
    assert.equal(r.comutari, ref.test.comutari, "comutari");
    assert.ok(Math.abs(r.economie - ref.test.economie) < 0.01, `economie ${r.economie} vs ${ref.test.economie}`);
    assert.ok(Math.abs(r.nedeservit - ref.test.nedeservit) < 0.001, `nedeservit ${r.nedeservit} vs ${ref.test.nedeservit}`);
  });
}
