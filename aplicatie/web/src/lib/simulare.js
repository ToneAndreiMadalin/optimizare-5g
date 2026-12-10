// Simularea retelei 5G in browser - aceleasi reguli ca pipeline/simulare.py.
//
// rho[i][t]      incarcarea reala a celulei de capacitate i in ora t (cerere / capacitate)
// repaus[i][t]   true daca celula i este in repaus in ora t
// grup[i]        celula de acoperire care preia traficul celulei i cand aceasta e in repaus

export function putere(rho, activ, earth) {
  if (!activ) return earth.N_TRX * earth.P_SLEEP;
  const pOut = Math.min(Math.max(rho, 0), 1) * earth.P_MAX;
  return earth.N_TRX * (earth.P0 + earth.dP * pOut);
}

// Strategia cu prag: celulele cu incarcarea estimata sub prag intra in repaus, incepand cu cele mai
// slab incarcate, cat timp celula de acoperire mai are loc (pana la rhoMax din capacitatea ei).
export function pragLacom(estimare, grup, prag, { acoperire, rhoMax }) {
  const N = estimare.length;
  const T = estimare[0].length;
  const loc = rhoMax * acoperire;
  const repaus = Array.from({ length: N }, () => new Array(T).fill(false));
  const grupuri = new Map();
  grup.forEach((g, i) => grupuri.set(g, [...(grupuri.get(g) || []), i]));
  for (const membri of grupuri.values()) {
    for (let t = 0; t < T; t++) {
      const ordonati = membri.filter((i) => estimare[i][t] != null).sort((a, b) => estimare[a][t] - estimare[b][t]);
      let ocupat = 0;
      for (const i of ordonati) {
        const e = estimare[i][t];
        if (e >= prag || ocupat + e > loc) break;
        repaus[i][t] = true;
        ocupat += e;
      }
    }
  }
  return repaus;
}

// Energia, traficul nedeservit si celulele in repaus, pe fiecare ora si in total.
// anterior[i] = starea celulei i in ora dinaintea perioadei (pentru comutarile din prima ora, ca in Python).
export function evalueaza(rho, repaus, grup, { acoperire, rhoMax, earth }, anterior = null) {
  const N = rho.length;
  const T = rho[0].length;
  const G = Math.max(...grup) + 1;
  const ore = [];
  let total = 0, ref = 0, nedeservit = 0, trafic = 0, oreRepaus = 0, comutari = 0, oreCongestie = 0;
  for (let t = 0; t < T; t++) {
    const preluat = new Array(G).fill(0);
    let pCap = 0, pRef = 0, inRepaus = 0;
    for (let i = 0; i < N; i++) {
      const r = rho[i][t];
      trafic += r;
      pRef += putere(r, true, earth);
      if (repaus[i][t]) {
        preluat[grup[i]] += r;
        pCap += putere(r, false, earth);
        inRepaus++;
      } else {
        pCap += putere(r, true, earth);
      }
      const inainte = t > 0 ? repaus[i][t - 1] : anterior?.[i];
      if (inainte != null && repaus[i][t] !== inainte) comutari++;
    }
    let pAcop = 0, ned = 0, congestie = false;
    for (let g = 0; g < G; g++) {
      const inc = preluat[g] / acoperire;
      pAcop += putere(inc, true, earth);
      pRef += putere(0, true, earth);
      ned += Math.max(0, preluat[g] - acoperire);
      if (inc > rhoMax) congestie = true;
    }
    total += pCap + pAcop;
    ref += pRef;
    nedeservit += ned;
    oreRepaus += inRepaus;
    if (congestie) oreCongestie++;
    ore.push({ putere: pCap + pAcop, ref: pRef, repaus: inRepaus, nedeservit: ned });
  }
  return {
    economie: (1 - total / ref) * 100,
    nedeservit: (nedeservit / trafic) * 100,
    celuleRepaus: (oreRepaus / (N * T)) * 100,
    oreCongestie,
    comutari,
    energieKWh: total / 1000,
    energieRefKWh: ref / 1000,
    ore,
  };
}
