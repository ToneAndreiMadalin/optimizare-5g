"""Pregatirea datelor: din agregarile zilnice (10 000 patrate x 24 ore) construieste reteaua simulata.

- seriile orare de cerere pentru cele 225 de celule de capacitate (suma activitatii de Internet din
  patratele acoperite de fiecare celula);
- capacitatea C si incarcarea rho = cerere / C;
- geometria celulelor (colturile poligoanelor, din grila oficiala) si apartenenta la celulele de acoperire;
- matricea de vecinatate folosita de reteaua neuronala pe grafuri.

Rezultat: rezultate/retea.npz si rezultate/retea.json
"""
import json

import numpy as np
import pandas as pd

from config import (CELULA, DATE, GRUP, LATURA, N_LAT, NR_ZILE, PERCENTILA_CAPACITATE, ANTRENARE, COL0,
                    RAND0, REZ, ZI_START)


def zile():
    return [str(d.date()) for d in pd.date_range(ZI_START, periods=NR_ZILE)]


def incarca_patrate():
    """Matrice (10000, ore) cu activitatea de Internet pe fiecare patrat."""
    blocuri = [np.load(DATE / "zile" / f"{z}.npz")["internet"] for z in zile()]
    return np.concatenate(blocuri, axis=1)


def id_patrat(rand, col):
    return rand * 100 + col + 1


def celule():
    """Lista celulelor de capacitate: (index, rand, coloana, id-urile patratelor acoperite, grup)."""
    out = []
    for r in range(N_LAT):
        for c in range(N_LAT):
            patrate = [id_patrat(RAND0 + r * CELULA + i, COL0 + c * CELULA + j)
                       for i in range(CELULA) for j in range(CELULA)]
            grup = (r // GRUP) * (N_LAT // GRUP) + c // GRUP
            out.append(dict(i=len(out), rand=r, col=c, patrate=patrate, grup=grup))
    return out


def vecinatate(cel):
    """Matricea de adiacenta: doua celule sunt vecine daca se ating (inclusiv pe diagonala)."""
    n = len(cel)
    a = np.zeros((n, n), dtype=np.float32)
    for x in cel:
        for y in cel:
            if x["i"] != y["i"] and abs(x["rand"] - y["rand"]) <= 1 and abs(x["col"] - y["col"]) <= 1:
                a[x["i"], y["i"]] = 1
    return a


def geometrie(cel):
    """Poligonul fiecarei celule (lat, lon), din colturile patratelor din grila oficiala."""
    grid = json.loads((DATE / "milano-grid.geojson").read_text())
    colturi = {f["properties"]["cellId"]: f["geometry"]["coordinates"][0] for f in grid["features"]}
    poli = []
    for x in cel:
        pts = [p for q in x["patrate"] for p in colturi[q]]
        lons, lats = [p[0] for p in pts], [p[1] for p in pts]
        poli.append([[min(lats), min(lons)], [max(lats), max(lons)]])      # dreptunghi [sud-vest, nord-est]
    return poli


def main():
    REZ.mkdir(exist_ok=True)
    patrate = incarca_patrate()                                   # (10000, 1224)
    cel = celule()
    cerere = np.stack([patrate[np.array(x["patrate"]) - 1].sum(axis=0) for x in cel])   # (225, 1224)

    a0, a1 = ANTRENARE
    C = float(np.percentile(cerere[:, a0:a1], PERCENTILA_CAPACITATE))
    rho = cerere / C

    # zona de studiu ca matrice 30 x 30 de patrate, pentru hartile din lucrare
    zona = np.stack([patrate[id_patrat(RAND0 + i, COL0 + j) - 1] for i in range(LATURA) for j in range(LATURA)])

    np.savez_compressed(REZ / "retea.npz", cerere=cerere.astype(np.float32), rho=rho.astype(np.float32),
                        adiacenta=vecinatate(cel), grup=np.array([x["grup"] for x in cel]),
                        zona=zona.reshape(LATURA, LATURA, -1).astype(np.float32),
                        oras_total=patrate.sum(axis=0))
    (REZ / "retea.json").write_text(json.dumps(dict(
        capacitate=C, zile=zile(), celule=[dict(i=x["i"], rand=x["rand"], col=x["col"], grup=x["grup"],
                                                 patrate=x["patrate"]) for x in cel],
        poligoane=geometrie(cel)), ensure_ascii=False))
    print(f"celule: {len(cel)}, ore: {cerere.shape[1]}, C = {C:.1f}")
    print(f"rho: medie {rho.mean():.3f}, mediana {np.median(rho):.3f}, max {rho.max():.2f}")
    print(f"ore cu rho < 0.1: {(rho < 0.1).mean() * 100:.1f}%")


if __name__ == "__main__":
    main()
