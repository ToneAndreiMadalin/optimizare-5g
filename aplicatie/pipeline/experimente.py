"""Compara strategiile de oprire a celulelor pe perioada de test.

Pentru fiecare strategie cu prag (reactiva, cu predictie ARIMA / LSTM / GNN, oracol) se parcurg mai
multe praguri. Pragul folosit pe test se alege pe saptamana de validare: cel mai mare castig de energie
pentru care traficul nedeservit ramane sub LIMITA_NEDESERVIT. Agentul RL se evalueaza separat (rl.py).

Rezultat: rezultate/strategii.json, rezultate/repaus_<strategie>.npy
"""
import json

import numpy as np

from config import REZ, TEST, VALIDARE
from simulare import estimari, evalueaza, prag_lacom

PRAGURI = [round(x, 2) for x in np.arange(0.02, 0.62, 0.02)]
LIMITA_NEDESERVIT = 0.1          # % din trafic


def fara_serii(r):
    return {k: v for k, v in r.items() if "ora" not in k}


def main():
    d = np.load(REZ / "retea.npz")
    rho, grup = d["rho"], d["grup"]
    pred = dict(np.load(REZ / "predictii.npz"))
    est = estimari(rho, pred)
    ore_val, ore_test = np.arange(*VALIDARE), np.arange(*TEST)

    toate = np.zeros_like(rho, dtype=bool)
    rezultat = {"mereu_pornit": {"test": fara_serii(evalueaza(rho, toate, grup, ore_test))}}
    for nume, e in est.items():
        print(nume, flush=True)
        curba, ales = [], None
        for p in PRAGURI:
            rep = prag_lacom(e, grup, p)
            v, t = fara_serii(evalueaza(rho, rep, grup, ore_val)), fara_serii(evalueaza(rho, rep, grup, ore_test))
            curba.append(dict(prag=p, validare=v, test=t))
            if v["nedeservit"] <= LIMITA_NEDESERVIT and (ales is None or v["economie"] > ales["validare"]["economie"]):
                ales = curba[-1]
        np.save(REZ / f"repaus_{nume}.npy", prag_lacom(e, grup, ales["prag"]))
        rezultat[nume] = dict(curba=curba, ales=ales)
        print(f"  prag {ales['prag']}: test economie {ales['test']['economie']:.1f}%, "
              f"nedeservit {ales['test']['nedeservit']:.3f}%", flush=True)
    rezultat["_setari"] = dict(limita_nedeservit=LIMITA_NEDESERVIT, praguri=PRAGURI)
    (REZ / "strategii.json").write_text(json.dumps(rezultat, indent=1))


if __name__ == "__main__":
    main()
