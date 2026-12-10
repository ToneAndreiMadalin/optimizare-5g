"""Exporta rezultatele experimentelor pentru aplicatia web (web/public/data/*.json)."""
import json

import numpy as np

from config import CAPACITATE_ACOPERIRE, COL0, DATE, EARTH, GRUP, N_LAT, RAND0, REZ, RHO_MAX, TEST, WEB_DATA
from simulare import estimari


def fara_nan(o):
    """JSON nu accepta NaN: valorile lipsa devin null."""
    if isinstance(o, float):
        return None if np.isnan(o) else o
    if isinstance(o, dict):
        return {k: fara_nan(v) for k, v in o.items()}
    if isinstance(o, list):
        return [fara_nan(v) for v in o]
    return o


def r3(a):
    return np.round(np.nan_to_num(a).astype(np.float64), 5).tolist()


def main():
    WEB_DATA.mkdir(parents=True, exist_ok=True)
    d = np.load(REZ / "retea.npz")
    info = json.loads((REZ / "retea.json").read_text())
    rho = d["rho"]
    pred = dict(np.load(REZ / "predictii.npz"))
    a, b = TEST

    # --- reteaua: celulele, grupurile, parametrii simularii
    poli = info["poligoane"]
    celule = [dict(i=c["i"], grup=c["grup"], limite=poli[c["i"]]) for c in info["celule"]]
    grupuri = []
    for g in range((N_LAT // GRUP) ** 2):
        p = [poli[c["i"]] for c in info["celule"] if c["grup"] == g]
        grupuri.append(dict(g=g, limite=[[min(x[0][0] for x in p), min(x[0][1] for x in p)],
                                          [max(x[1][0] for x in p), max(x[1][1] for x in p)]]))
    toate = [x for p in poli for x in p]
    retea = dict(start="2013-12-08T00:00:00", ore=b - a, capacitate=info["capacitate"],
                 acoperire=CAPACITATE_ACOPERIRE, rhoMax=RHO_MAX, earth=EARTH, celule=celule, grupuri=grupuri,
                 limite=[[min(x[0] for x in toate), min(x[1] for x in toate)], [max(x[0] for x in toate), max(x[1] for x in toate)]])

    # --- seriile pe perioada de test
    # estimareAnterioara: ce stia fiecare strategie in ultima ora dinaintea testului (ora a-1); din ea se afla
    # starea celulelor la inceputul testului, ca primele comutari sa fie numarate la fel ca in Python (simulare.py)
    serii = dict(real=r3(rho[:, a:b]), anterior=r3(rho[:, a - 1]),
                 predictii={m: r3(pred[m][:, a:b]) for m in ("naiv", "medie", "arima", "lstm", "gnn") if m in pred},
                 estimareAnterioara={s: r3(e[:, a - 1]) for s, e in estimari(rho, pred).items()})

    # --- rezultatele modelelor si ale strategiilor
    met = json.loads((REZ / "metrici_predictie.json").read_text())
    strat = json.loads((REZ / "strategii.json").read_text())
    rl = json.loads((REZ / "rl.json").read_text())
    rep_rl_tot = np.load(REZ / "repaus_rl.npy")
    rep_rl = rep_rl_tot[:, a:b]
    strategii = {"mereu_pornit": dict(prag=None, test=strat["mereu_pornit"]["test"])}
    for s in ("reactiv", "arima", "lstm", "gnn", "oracol"):
        if s in strat:
            strategii[s] = dict(prag=strat[s]["ales"]["prag"], test=strat[s]["ales"]["test"],
                                curba=[dict(prag=c["prag"], economie=c["test"]["economie"], nedeservit=c["test"]["nedeservit"])
                                       for c in strat[s]["curba"]])
    strategii["rl"] = dict(prag=None, test=rl["test"], repaus=["".join("1" if x else "0" for x in r) for r in rep_rl],
                            repausAnterior="".join("1" if x else "0" for x in rep_rl_tot[:, a - 1]))
    rezultate = dict(modele={m: v["test"] for m, v in met.items() if not m.startswith("_")}, strategii=strategii,
                     limitaNedeservit=strat["_setari"]["limita_nedeservit"])

    # --- patratele grilei Telecom Italia (~235 m) din fiecare celula, pentru harta marita (zoom)
    # incarcarea unui patrat = cererea lui / (C / 4), deci pe aceeasi scara ca o celula: media celor
    # 4 patrate este exact incarcarea celulei. Se salveaza in miimi (numere intregi), ca fisierul sa fie mic.
    zona = d["zona"]
    grid = json.loads((DATE / "milano-grid.geojson").read_text())
    colturi = {f["properties"]["cellId"]: f["geometry"]["coordinates"][0] for f in grid["features"]}
    lista, incarcare = [], []
    for c in info["celule"]:
        for q in c["patrate"]:
            lon, lat = [p[0] for p in colturi[q]], [p[1] for p in colturi[q]]
            lista.append(dict(id=q, celula=c["i"], limite=[[min(lat), min(lon)], [max(lat), max(lon)]]))
            rand, col = (q - 1) // 100 - RAND0, (q - 1) % 100 - COL0
            incarcare.append(np.round(zona[rand, col, a:b] / (info["capacitate"] / 4) * 1000).astype(int).tolist())
    patrate = dict(patrate=lista, incarcare=incarcare)

    for nume, obj in (("retea", retea), ("serii", serii), ("rezultate", rezultate), ("patrate", patrate)):
        (WEB_DATA / f"{nume}.json").write_text(json.dumps(fara_nan(obj), separators=(",", ":"), ensure_ascii=False))
        print(nume, round((WEB_DATA / f"{nume}.json").stat().st_size / 1e6, 2), "MB")


if __name__ == "__main__":
    main()
