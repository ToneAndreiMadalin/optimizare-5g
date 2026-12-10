"""Graficele din capitolul 3 al lucrarii, generate direct din rezultatele experimentelor.

Rezultat: lucrare/figuri/fig3_*.png
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LogNorm

from config import ANTRENARE, FIG_TEZA, GRUP, N_LAT, REZ, TEST, VALIDARE

INK, MUTED, ACC, ACC2, TEAL = "#1a1a1a", "#666666", "#1f5f99", "#c0392b", "#1f7f73"
CUL = {"real": INK, "naiv": "#9a9a9a", "medie": "#b58b2a", "arima": "#7a4f8a", "lstm": ACC2, "gnn": ACC,
       "reactiv": "#9a9a9a", "oracol": INK, "rl": TEAL}
NUME = {"naiv": "Naiv sezonier", "medie": "Medie istorică", "arima": "ARIMA", "lstm": "LSTM", "gnn": "GNN (T-GCN)",
        "reactiv": "Prag reactiv", "oracol": "Oracol", "rl": "Agent RL (DQN)"}
plt.rcParams.update({"font.family": "Arial", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#444444", "axes.grid": True, "grid.color": "#e8e8e8", "grid.linewidth": 0.7,
                     "legend.frameon": False, "figure.dpi": 100})


def salveaza(fig, nume):
    fig.savefig(FIG_TEZA / nume, dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(nume)


def zile_ticks(ax, T, pas=7):
    zile = np.arange(0, T, 24 * pas)
    import pandas as pd
    et = [pd.Timestamp("2013-11-01") + pd.Timedelta(hours=int(h)) for h in zile]
    ax.set_xticks(zile, [f"{d.day} {['ian','feb','mar','apr','mai','iun','iul','aug','sep','oct','nov','dec'][d.month-1]}." for d in et])


def main():
    FIG_TEZA.mkdir(parents=True, exist_ok=True)
    d = np.load(REZ / "retea.npz")
    rho, cerere, grup, zona = d["rho"], d["cerere"], d["grup"], d["zona"]
    info = json.loads((REZ / "retea.json").read_text())
    pred = dict(np.load(REZ / "predictii.npz"))
    met = json.loads((REZ / "metrici_predictie.json").read_text())
    strat = json.loads((REZ / "strategii.json").read_text())
    rl = json.loads((REZ / "rl.json").read_text())
    T = rho.shape[1]

    # 3.1 traficul total din zona, cu perioadele de antrenare / validare / test
    fig, ax = plt.subplots(figsize=(8.6, 3.0))
    total = cerere.sum(axis=0) / 1e6
    for (a, b), et, c in ((ANTRENARE, "antrenare", "#f2f2f2"), (VALIDARE, "validare", "#e3edf6"), (TEST, "test", "#fbe9e7")):
        ax.axvspan(a, b, color=c, zorder=0)
        ax.text((a + b) / 2, total.max() * 1.02, et, ha="center", fontsize=9, color=MUTED)
    ax.plot(total, color=ACC, lw=0.9)
    ax.set_ylabel("activitate Internet\n(milioane, unități din set)")
    ax.set_xlim(0, T)
    zile_ticks(ax, T)
    salveaza(fig, "fig3_1_trafic_zona.png")

    # 3.2 profilul saptamanal mediu (luni..duminica), normalizat
    a, b = ANTRENARE
    ora_sapt = (np.arange(T) + 4 * 24) % 168          # 1 nov 2013 = vineri; 0 = luni 00:00
    medie = np.array([total[a:b][ora_sapt[a:b] == k].mean() for k in range(168)])
    fig, ax = plt.subplots(figsize=(8.6, 2.8))
    ax.plot(medie / medie.max() * 100, color=ACC, lw=1.6)
    ax.set_xticks(np.arange(0, 169, 24), ["luni", "marți", "miercuri", "joi", "vineri", "sâmbătă", "duminică", ""], ha="left")
    ax.set_xlim(0, 168)
    ax.set_ylabel("% din maximul săptămânii")
    salveaza(fig, "fig3_2_profil_saptamanal.png")

    # 3.3 harta traficului: ora 04:00 vs 14:00 (medie pe zilele lucratoare din antrenare)
    zile_lucr = [z for z in range(a // 24, b // 24) if (z + 4) % 7 < 5]
    fig, axs = plt.subplots(1, 2, figsize=(8.6, 3.9))
    harti = [zona[:, :, [z * 24 + h for z in zile_lucr]].mean(axis=2) for h in (4, 14)]
    vmin, vmax = max(1, min(h.min() for h in harti)), max(h.max() for h in harti)
    for ax, hmap, t in zip(axs, harti, ("ora 04:00", "ora 14:00")):
        im = ax.imshow(hmap, origin="lower", cmap="viridis", norm=LogNorm(vmin=vmin, vmax=vmax))
        ax.set_title(t, fontsize=10)
        ax.set_xticks([]); ax.set_yticks([]); ax.grid(False)
    cb = fig.colorbar(im, ax=axs, shrink=0.85, pad=0.02)
    cb.set_label("activitate Internet pe pătrat (scară logaritmică)")
    salveaza(fig, "fig3_3_harta_zi_noapte.png")

    # 3.4 distributia incarcarii celulelor (antrenare)
    fig, ax = plt.subplots(figsize=(8.6, 2.8))
    ax.hist(np.clip(rho[:, a:b].ravel(), 0, 1.5) * 100, bins=75, color=ACC, alpha=0.85)
    ax.set_xlabel("încărcarea celulei (% din capacitate)")
    ax.set_ylabel("număr de celule-oră")
    salveaza(fig, "fig3_4_distributie_incarcare.png")

    # 3.5 reteaua simulata: incarcarea medie a celulelor si celulele de acoperire
    fig, ax = plt.subplots(figsize=(4.6, 4.3))
    m = rho[:, a:b].mean(axis=1).reshape(N_LAT, N_LAT)
    im = ax.imshow(m * 100, origin="lower", cmap="YlGnBu")
    for k in range(1, N_LAT // GRUP):
        ax.axhline(k * GRUP - 0.5, color=ACC2, lw=2, ls="--"); ax.axvline(k * GRUP - 0.5, color=ACC2, lw=2, ls="--")
    ax.set_xticks([]); ax.set_yticks([]); ax.grid(False)
    cb = fig.colorbar(im, ax=ax, shrink=0.85)
    cb.set_label("încărcarea medie (%)")
    salveaza(fig, "fig3_5_retea_simulata.png")

    # 3.6 invatarea retelelor neuronale (MAE pe validare la fiecare epoca)
    ist = met["_istoric"]
    fig, ax = plt.subplots(figsize=(8.6, 2.6))
    for k in ("lstm", "gnn"):
        ax.plot(np.arange(1, len(ist[k]) + 1), ist[k], color=CUL[k], lw=1.8, label=NUME[k])
    ax.axhline(met["naiv"]["validare"]["MAE"], color=CUL["naiv"], ls="--", lw=1.2, label="Naiv sezonier (referință)")
    ax.set_xlabel("epoca de antrenare"); ax.set_ylabel("MAE pe validare (%)")
    ax.legend()
    salveaza(fig, "fig3_6_antrenare.png")

    # 3.7 predictii pentru celula cea mai incarcata, primele 4 zile de test
    c = int(np.argmin(np.abs(rho[:, a:b].mean(axis=1) - 0.4)))       # o celula tipica din centru, nu cea mai aglomerata
    ta, tb = TEST[0], min(TEST[1], TEST[0] + 4 * 24)
    fig, ax = plt.subplots(figsize=(8.6, 3.0))
    x = np.arange(ta, tb)
    ax.plot(x, rho[c, ta:tb] * 100, color=INK, lw=2.2, label="trafic real")
    for k in ("arima", "lstm", "gnn"):
        if k in pred:
            ax.plot(x, pred[k][c, ta:tb] * 100, color=CUL[k], lw=1.3, ls="--", label=NUME[k])
    ax.set_xticks(np.arange(ta, tb + 1, 12), [f"{(h - ta) % 24:02d}:00" for h in np.arange(ta, tb + 1, 12)])
    ax.set_ylabel("încărcare (% din capacitate)")
    ax.legend(ncol=4, loc="upper center", bbox_to_anchor=(0.5, 1.15))
    salveaza(fig, "fig3_7_predictii_celula.png")

    # 3.8 eroarea pe ora din zi (test)
    fig, ax = plt.subplots(figsize=(8.6, 2.8))
    ore = np.arange(*TEST)
    for k in ("naiv", "medie", "arima", "lstm", "gnn"):
        if k in pred:
            e = np.abs(pred[k][:, ore] - rho[:, ore])
            ax.plot(range(24), [e[:, (ore % 24) == h].mean() * 100 for h in range(24)], color=CUL[k], lw=1.6, label=NUME[k], marker="o", ms=3)
    ax.set_xticks(range(0, 24, 3), [f"{h:02d}:00" for h in range(0, 24, 3)])
    ax.set_ylabel("MAE (% din capacitate)")
    ax.legend(ncol=5, loc="upper center", bbox_to_anchor=(0.5, 1.15), fontsize=9)
    salveaza(fig, "fig3_8_eroare_ora.png")


    # 3.x eroarea pe celule: harta (ARIMA) si dependenta de incarcarea medie
    ore = np.arange(*TEST)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8.6, 3.6), gridspec_kw={"width_ratios": [1, 1.3]})
    mae_c = {k: np.abs(pred[k][:, ore] - rho[:, ore]).mean(axis=1) * 100 for k in ("arima", "lstm", "gnn")}
    im = ax1.imshow(mae_c["arima"].reshape(N_LAT, N_LAT), origin="lower", cmap="OrRd")
    ax1.set_xticks([]); ax1.set_yticks([]); ax1.grid(False); ax1.set_title("MAE ARIMA pe celulă (%)", fontsize=10)
    fig.colorbar(im, ax=ax1, shrink=0.8)
    inc = rho[:, a:b].mean(axis=1) * 100
    for k in ("arima", "gnn"):
        ax2.scatter(inc, mae_c[k], s=9, color=CUL[k], alpha=0.65, label=NUME[k])
    ax2.set_xlabel("încărcarea medie a celulei (%)"); ax2.set_ylabel("MAE (% din capacitate)")
    ax2.legend(fontsize=9)
    salveaza(fig, "fig3_12_eroare_celule.png")

    # 3.9 compromisul energie - trafic nedeservit (test, toate pragurile)
    fig, ax = plt.subplots(figsize=(8.6, 3.6))
    for k in ("reactiv", "arima", "lstm", "gnn", "oracol"):
        if k in strat:
            cb_ = strat[k]["curba"]
            ax.plot([p["test"]["nedeservit"] for p in cb_], [p["test"]["economie"] for p in cb_], color=CUL[k],
                    marker="o", ms=3, lw=1.5, label=NUME[k] if k != "reactiv" else "Prag reactiv",
                    ls=":" if k == "oracol" else "-")
            al = strat[k]["ales"]["test"]
            ax.plot(al["nedeservit"], al["economie"], marker="s", ms=8, mfc="none", mec=CUL[k], mew=1.8)
    ax.plot(rl["test"]["nedeservit"], rl["test"]["economie"], marker="*", ms=14, color=CUL["rl"], ls="none", label=NUME["rl"])
    ax.set_xscale("symlog", linthresh=0.001)
    ax.set_xlabel("trafic nedeservit (% din traficul total, scară logaritmică)")
    ax.set_ylabel("energie economisită (%)")
    ax.set_xlim(left=0)
    ax.legend(loc="lower right", fontsize=9)
    salveaza(fig, "fig3_9_compromis.png")

    # 3.10 o zi de test: puterea consumata si celulele in repaus
    from simulare import evalueaza
    zi = np.arange(TEST[0] + 24, min(TEST[1], TEST[0] + 48))          # luni, 9 decembrie 2013
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8.6, 4.6), sharex=True, gridspec_kw={"height_ratios": [1.6, 1]})
    toate = np.zeros_like(rho, dtype=bool)
    ref = evalueaza(rho, toate, grup, zi)["putere_ora"]
    ax1.plot(range(len(zi)), np.array(ref) / 1000, color=INK, lw=2, label="mereu pornit")
    for k in ("reactiv", "arima", "rl"):
        f = REZ / f"repaus_{k}.npy"
        if f.exists():
            rep = np.load(f)
            ev = evalueaza(rho, rep, grup, zi)
            ax1.plot(range(len(zi)), np.array(ev["putere_ora"]) / 1000, color=CUL[k], lw=1.8, label={"rl": NUME["rl"], "arima": "Prag + ARIMA", "reactiv": "Prag reactiv"}[k], ls="--" if k == "rl" else "-")
            ax2.plot(range(len(zi)), rep[:, zi].sum(axis=0), color=CUL[k], lw=1.8, ls="--" if k == "rl" else "-")
    ax1.set_ylabel("putere (kW)"); ax1.legend(fontsize=9)
    ax2.set_ylabel("celule în repaus")
    ax2.set_xticks(range(0, 24, 3), [f"{h:02d}:00" for h in range(0, 24, 3)])
    salveaza(fig, "fig3_10_zi_test.png")

    # 3.11 invatarea agentului RL
    fig, ax = plt.subplots(figsize=(8.6, 2.6))
    ax.plot(np.arange(1, len(rl["istoric"]) + 1), rl["istoric"], color=CUL["rl"], lw=1.8, marker="o", ms=3)
    ax.set_xlabel("episodul de antrenare (o săptămână simulată)")
    ax.set_ylabel("recompensa totală")
    salveaza(fig, "fig3_11_invatare_rl.png")


if __name__ == "__main__":
    main()
