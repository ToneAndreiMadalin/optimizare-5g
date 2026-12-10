"""Analiza de sensibilitate: cat depinde economia de capacitatea celulelor de acoperire si de consumul in repaus.

Pentru fiecare variatie, pragul strategiilor este ales din nou pe validare (la fel ca in experimente.py).
Rezultat: rezultate/sensibilitate.json
"""
import json

import numpy as np

import config
import simulare
from config import REZ, TEST, VALIDARE
from experimente import LIMITA_NEDESERVIT, PRAGURI


def evalueaza_strategie(rho, grup, est):
    ore_val, ore_test = np.arange(*VALIDARE), np.arange(*TEST)
    best = None
    for p in PRAGURI:
        rep = simulare.prag_lacom(est, grup, p)
        v = simulare.evalueaza(rho, rep, grup, ore_val)
        if v["nedeservit"] <= LIMITA_NEDESERVIT and (best is None or v["economie"] > best[1]):
            best = (p, v["economie"], rep)
    t = simulare.evalueaza(rho, best[2], grup, ore_test)
    return dict(prag=best[0], economie=t["economie"], nedeservit=t["nedeservit"])


def main():
    d = np.load(REZ / "retea.npz")
    rho, grup = d["rho"], d["grup"]
    est = simulare.estimari(rho, dict(np.load(REZ / "predictii.npz")))
    rez = {"capacitate_acoperire": {}, "p_sleep": {}}
    for cap in (1.0, 1.5, 2.0, 3.0):
        simulare.CAPACITATE_ACOPERIRE = cap
        rez["capacitate_acoperire"][cap] = {s: evalueaza_strategie(rho, grup, est[s]) for s in ("reactiv", "arima", "oracol")}
        print("C_acop", cap, {s: round(v["economie"], 1) for s, v in rez["capacitate_acoperire"][cap].items()}, flush=True)
    simulare.CAPACITATE_ACOPERIRE = config.CAPACITATE_ACOPERIRE
    p0 = config.EARTH["P_SLEEP"]
    for ps in (75.0, 50.0, 25.0):
        simulare.EARTH["P_SLEEP"] = ps
        rez["p_sleep"][ps] = {s: evalueaza_strategie(rho, grup, est[s]) for s in ("reactiv", "arima")}
        print("P_sleep", ps, {s: round(v["economie"], 1) for s, v in rez["p_sleep"][ps].items()}, flush=True)
    simulare.EARTH["P_SLEEP"] = p0
    (REZ / "sensibilitate.json").write_text(json.dumps(rez, indent=1))


if __name__ == "__main__":
    main()
