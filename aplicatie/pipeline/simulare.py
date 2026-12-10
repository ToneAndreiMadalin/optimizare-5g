"""Simularea retelei 5G si strategiile de oprire a celulelor de capacitate.

In fiecare ora t, o strategie decide ce celule de capacitate trec in repaus. Traficul unei celule oprite
este preluat de celula de acoperire a grupului ei (mereu activa). Se masoara:
  - energia consumata de toata reteaua (celule de capacitate + celule de acoperire), modelul EARTH;
  - traficul nedeservit suplimentar: cererea care depaseste capacitatea celulei de acoperire;
  - numarul de comutari (porniri / opriri).
"""
import numpy as np

from config import CAPACITATE_ACOPERIRE, EARTH, RHO_MAX


def putere(rho, activ):
    """Puterea consumata (W) de o statie cu incarcarea rho; in repaus: N_TRX * P_sleep."""
    e = EARTH
    p_out = np.clip(rho, 0, 1) * e["P_MAX"]
    return np.where(activ, e["N_TRX"] * (e["P0"] + e["dP"] * p_out), e["N_TRX"] * e["P_SLEEP"])


def evalueaza(rho, repaus, grup, ore):
    """rho: (N, T) incarcarea reala; repaus: (N, T) bool; ore: orele evaluate."""
    r, s = rho[:, ore], repaus[:, ore]
    n_grup = grup.max() + 1
    # celulele de acoperire: preiau traficul celulelor din grupul lor aflate in repaus
    preluat = np.stack([(r * s)[grup == g].sum(axis=0) for g in range(n_grup)])      # (G, ore)
    inc_acop = preluat / CAPACITATE_ACOPERIRE
    p_cap = putere(r, ~s).sum(axis=0)
    p_acop = putere(inc_acop, np.ones_like(inc_acop, dtype=bool)).sum(axis=0)
    nedeservit = np.clip(preluat - CAPACITATE_ACOPERIRE, 0, None).sum(axis=0)       # in unitati de C

    p_ref = putere(r, np.ones_like(s)).sum(axis=0) + putere(np.zeros_like(inc_acop), True).sum(axis=0)
    comutari = int((np.diff(repaus[:, [ore[0] - 1, *ore]].astype(int), axis=1) != 0).sum())
    return dict(
        economie=float(1 - (p_cap + p_acop).sum() / p_ref.sum()) * 100,          # % fata de "mereu pornit"
        nedeservit=float(nedeservit.sum() / r.sum()) * 100,                        # % din trafic
        ore_congestie=int((inc_acop > RHO_MAX).any(axis=0).sum()),
        celule_repaus=float(s.mean()) * 100,                                       # % celula-ore in repaus
        comutari=comutari,
        putere_ora=(p_cap + p_acop).tolist(), putere_ref_ora=p_ref.tolist(),
    )


def prag_lacom(estimare, grup, prag):
    """Strategia cu prag: o celula intra in repaus daca incarcarea estimata e sub prag si celula de
    acoperire are loc pentru traficul ei (in limita RHO_MAX). Celulele cele mai slab incarcate au prioritate."""
    N, T = estimare.shape
    repaus = np.zeros((N, T), dtype=bool)
    loc = RHO_MAX * CAPACITATE_ACOPERIRE
    for g in range(grup.max() + 1):
        idx = np.where(grup == g)[0]
        for t in range(T):
            e = estimare[idx, t]
            if np.isnan(e).any():
                continue
            ocupat = 0.0
            for k in np.argsort(e):
                if e[k] >= prag or ocupat + e[k] > loc:
                    break
                repaus[idx[k], t] = True
                ocupat += e[k]
    return repaus


def estimari(rho, pred):
    """Ce stie fiecare strategie despre ora t in momentul deciziei."""
    reactiv = np.full_like(rho, np.nan)
    reactiv[:, 1:] = rho[:, :-1]                 # ultima valoare observata (ora t-1)
    out = {"reactiv": reactiv, "oracol": rho}
    for m in ("lstm", "gnn", "arima"):
        if m in pred:
            out[m] = pred[m]
    return out
