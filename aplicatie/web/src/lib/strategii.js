// Ce stie fiecare strategie despre ora t in momentul deciziei si deciziile rezultate.
import { pragLacom } from "./simulare.js";

export function estimare(nume, serii) {
  if (nume === "oracol") return serii.real;
  if (nume === "reactiv") {
    // ultima valoare observata: ora t-1 (pentru prima ora din perioada de test, ultima ora dinainte)
    return serii.real.map((r, i) => [serii.anterior[i], ...r.slice(0, -1)]);
  }
  return serii.predictii[nume];
}

// Starea celulelor in ora dinaintea perioadei de test (repaus = true), decisa cu aceeasi regula.
export function stareAnterioara(strategie, retea, serii, rezultate, prag) {
  const N = retea.celule.length;
  if (strategie === "mereu_pornit") return new Array(N).fill(false);
  if (strategie === "rl") return [...rezultate.strategii.rl.repausAnterior].map((c) => c === "1");
  const p = prag ?? rezultate.strategii[strategie].prag;
  const e = serii.estimareAnterioara[strategie].map((v) => [v]);
  return pragLacom(e, retea.celule.map((c) => c.grup), p, retea).map((r) => r[0]);
}

export function decizii(strategie, retea, serii, rezultate, prag) {
  const N = retea.celule.length;
  if (strategie === "mereu_pornit") return Array.from({ length: N }, () => new Array(retea.ore).fill(false));
  if (strategie === "rl") return rezultate.strategii.rl.repaus.map((s) => [...s].map((c) => c === "1"));
  const p = prag ?? rezultate.strategii[strategie].prag;
  return pragLacom(estimare(strategie, serii), retea.celule.map((c) => c.grup), p, retea);
}
