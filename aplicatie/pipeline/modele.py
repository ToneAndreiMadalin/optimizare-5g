"""Modelele de predictie a traficului: prezic incarcarea fiecarei celule pentru ora urmatoare.

Toate modelele primesc istoricul pana la ora t-1 si prezic rho(t). Se compara:
  1. naiv sezonier      - valoarea de la aceeasi ora din ziua precedenta
  2. medie istorica     - media perioadei de antrenare pentru aceeasi ora din saptamana
  3. ARIMA sezonier     - SARIMA(2,0,1)(0,1,1)_24, cate un model pentru fiecare celula
  4. LSTM               - retea recurenta comuna pentru toate celulele
  5. GNN (T-GCN)        - retea pe grafuri + GRU, care foloseste si istoricul celulelor vecine

Rezultat: rezultate/predictii.npz (rho prezis de fiecare model, pe toate orele dupa fereastra initiala)
          rezultate/metrici_predictie.json
Rulare:   python modele.py [--fara-arima]
"""
import json, sys, time, warnings

import numpy as np
import torch
from torch import nn

from config import ANTRENARE, REZ, TEST, VALIDARE

FEREASTRA = 48                      # orele de istoric date retelelor neuronale
torch.manual_seed(0)
np.random.seed(0)
DEV = torch.device("mps" if torch.backends.mps.is_available() else "cpu")


def caracteristici_timp(T):
    """Ora din zi si ziua din saptamana, codificate ciclic (sin, cos). 1 noiembrie 2013 a fost vineri."""
    h = np.arange(T)
    ora, zi = h % 24, (h // 24 + 4) % 7
    return np.stack([np.sin(2 * np.pi * ora / 24), np.cos(2 * np.pi * ora / 24),
                     np.sin(2 * np.pi * zi / 7), np.cos(2 * np.pi * zi / 7)], axis=1).astype(np.float32)

# ------------------------------------------------------------------ modele simple

def naiv_sezonier(rho):
    p = np.full_like(rho, np.nan)
    p[:, 24:] = rho[:, :-24]
    return p


def medie_istorica(rho):
    a0, a1 = ANTRENARE
    T = rho.shape[1]
    ora_sapt = (np.arange(T) + 4 * 24) % (24 * 7)
    medii = np.stack([rho[:, a0:a1][:, ora_sapt[a0:a1] == k].mean(axis=1) for k in range(168)], axis=1)
    return medii[:, ora_sapt]

# ------------------------------------------------------------------ ARIMA

def arima(rho):
    from statsmodels.tsa.statespace.sarimax import SARIMAX
    warnings.filterwarnings("ignore")
    a0, a1 = ANTRENARE
    p = np.full_like(rho, np.nan)
    t0 = time.time()
    for i in range(rho.shape[0]):
        model = SARIMAX(rho[i, a0:a1], order=(2, 0, 1), seasonal_order=(0, 1, 1, 24))
        fit = model.fit(disp=False, maxiter=50)
        # aceiasi parametri, aplicati pe toata seria: predictii cu un pas inainte, fara reantrenare
        full = fit.apply(rho[i])
        p[i] = full.predict(start=0, end=rho.shape[1] - 1, dynamic=False)
        if i % 25 == 0:
            print(f"  ARIMA {i}/{rho.shape[0]} ({time.time() - t0:.0f} s)", flush=True)
    p[:, :25] = np.nan                    # primele ore nu au istoric suficient pentru diferentierea sezoniera
    return p

# ------------------------------------------------------------------ retele neuronale

def baza(istoric):
    """Conexiunea reziduala: retelele invata doar corectia fata de o predictie simpla, care porneste de la
    incarcarea din ora precedenta si adauga variatia observata ieri, la aceeasi ora:
        rho(t-1) + [rho(t-24) - rho(t-25)].   istoric: (..., F) pe axa timpului, ultimul element = ora t-1."""
    return istoric[..., -1] + istoric[..., -24] - istoric[..., -25]


class LSTMModel(nn.Module):
    def __init__(self, hidden=64):
        super().__init__()
        self.lstm = nn.LSTM(input_size=1 + 4, hidden_size=hidden, num_layers=2, batch_first=True, dropout=0.1)
        self.out = nn.Linear(hidden + 4, 1)

    def forward(self, x, timp_tinta):            # x: (B, F, 5), timp_tinta: (B, 4)
        h, _ = self.lstm(x)
        return baza(x[..., 0]) + self.out(torch.cat([h[:, -1], timp_tinta], dim=1)).squeeze(1)


class TGCNCell(nn.Module):
    """Celula T-GCN (Zhao et al., 2020): GRU in care operatiile liniare sunt convolutii pe graf."""

    def __init__(self, a_norm, in_dim, hidden):
        super().__init__()
        self.register_buffer("A", a_norm)
        self.gates = nn.Linear(in_dim + hidden, 2 * hidden)
        self.cand = nn.Linear(in_dim + hidden, hidden)

    def forward(self, x, h):                     # x: (B, N, in), h: (B, N, hid)
        xh = self.A @ torch.cat([x, h], dim=2)
        r, u = torch.sigmoid(self.gates(xh)).chunk(2, dim=2)
        c = torch.tanh(self.cand(self.A @ torch.cat([x, r * h], dim=2)))
        return u * h + (1 - u) * c


class TGCN(nn.Module):
    def __init__(self, a_norm, hidden=48):
        super().__init__()
        self.hidden = hidden
        self.cell = TGCNCell(a_norm, 1 + 4, hidden)
        self.out = nn.Linear(hidden + 4, 1)

    def forward(self, x, timp_tinta):            # x: (B, F, N, 5), timp_tinta: (B, 4)
        B, F, N, _ = x.shape
        h = torch.zeros(B, N, self.hidden, device=x.device)
        for t in range(F):
            h = self.cell(x[:, t], h)
        tt = timp_tinta[:, None, :].expand(B, N, 4)
        return baza(x[..., 0].transpose(1, 2)) + self.out(torch.cat([h, tt], dim=2)).squeeze(2)          # (B, N)


def normalizeaza_adiacenta(a):
    a = a + np.eye(len(a), dtype=np.float32)
    d = 1 / np.sqrt(a.sum(axis=1))
    return torch.tensor(a * d[:, None] * d[None, :])


def ferestre(rho, timp, ore):
    """Pentru fiecare ora tinta t: istoricul [t-F, t) pentru toate celulele."""
    X = np.stack([np.concatenate([rho[:, t - FEREASTRA:t, None],
                                  np.broadcast_to(timp[None, t - FEREASTRA:t], (rho.shape[0], FEREASTRA, 4))], axis=2)
                  for t in ore])                             # (B, N, F, 5)
    return X, timp[ore], rho[:, ore].T                       # tinta: (B, N)


def antreneaza(model, forward, X_tr, Y_tr, X_va, Y_va, epoci, lr=1e-3, batch=32):
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    best, best_state, istoric = 1e9, None, []
    for ep in range(epoci):
        model.train()
        idx = np.random.permutation(len(X_tr[0]))
        for k in range(0, len(idx), batch):
            b = idx[k:k + batch]
            opt.zero_grad()
            loss = nn.functional.l1_loss(forward(model, X_tr, b), Y_tr[b])
            loss.backward()
            opt.step()
        model.eval()
        with torch.no_grad():
            val = nn.functional.l1_loss(forward(model, X_va, np.arange(len(X_va[0]))), Y_va).item()
        istoric.append(val * 100)
        if val < best:
            best, best_state = val, {k: v.clone() for k, v in model.state_dict().items()}
        print(f"  epoca {ep + 1}/{epoci}: MAE validare {val * 100:.2f}% din capacitate", flush=True)
    model.load_state_dict(best_state)
    model.istoric = istoric
    return model


def retele_neuronale(rho, adiacenta):
    T = rho.shape[1]
    timp = caracteristici_timp(T)
    ore_tr = np.arange(max(FEREASTRA, ANTRENARE[0]), ANTRENARE[1])
    ore_va = np.arange(*VALIDARE)
    ore_toate = np.arange(FEREASTRA, T)

    # normalizare pe celula: istoricul fiecarei celule se imparte la incarcarea ei medie din antrenare,
    # astfel incat modelul invata forma traficului, nu nivelul; iesirea se inmulteste inapoi cu aceeasi scala
    scala = rho[:, ANTRENARE[0]:ANTRENARE[1]].mean(axis=1) + 0.01
    S = torch.tensor(scala, dtype=torch.float32, device=DEV)

    def tensori(ore):
        X, tt, _ = ferestre(rho / scala[:, None], timp, ore)
        Y = rho[:, ore].T
        return (torch.tensor(X, device=DEV), torch.tensor(tt, device=DEV)), torch.tensor(Y, device=DEV)

    (Xtr, Ttr), Ytr = tensori(ore_tr)
    (Xva, Tva), Yva = tensori(ore_va)
    (Xall, Tall), _ = tensori(ore_toate)
    N = rho.shape[0]
    rezultat = {}

    # LSTM: fiecare (ora, celula) e un exemplu separat; acelasi model pentru toate celulele
    def fw_lstm(m, data, b):
        X, tt = data
        x = X[b].reshape(-1, FEREASTRA, 5)                    # (len(b)*N, F, 5)
        t = tt[b].repeat_interleave(N, dim=0)
        return m(x, t).reshape(len(b), N) * S

    print("LSTM", flush=True)
    lstm = antreneaza(LSTMModel().to(DEV), fw_lstm, (Xtr, Ttr), Ytr, (Xva, Tva), Yva, epoci=25, batch=8)
    # GNN: o fereastra contine toate celulele, legate prin graful de vecinatate
    def fw_gnn(m, data, b):
        X, tt = data
        return m(X[b].permute(0, 2, 1, 3), tt[b]) * S

    print("GNN (T-GCN)", flush=True)
    gnn = antreneaza(TGCN(normalizeaza_adiacenta(adiacenta)).to(DEV), fw_gnn, (Xtr, Ttr), Ytr, (Xva, Tva), Yva,
                     epoci=40, batch=16, lr=2e-3)

    for nume, m, fw in (("lstm", lstm, fw_lstm), ("gnn", gnn, fw_gnn)):
        p = np.full_like(rho, np.nan)
        with torch.no_grad():
            out = torch.cat([fw(m, (Xall, Tall), np.arange(k, min(k + 64, len(ore_toate))))
                             for k in range(0, len(ore_toate), 64)]).cpu().numpy()
        p[:, ore_toate] = out.T
        rezultat[nume] = np.clip(p, 0, None)
        torch.save(m.state_dict(), REZ / f"model_{nume}.pt")
    rezultat["parametri"] = {n: int(sum(x.numel() for x in m.parameters())) for n, m in (("lstm", lstm), ("gnn", gnn))}
    rezultat["istoric"] = {"lstm": lstm.istoric, "gnn": gnn.istoric}
    return rezultat

# ------------------------------------------------------------------ evaluare

def metrici(rho, pred, interval):
    a, b = interval
    y, p = rho[:, a:b], pred[:, a:b]
    noapte = (np.arange(a, b) % 24 < 6)
    e = p - y
    return dict(MAE=float(np.abs(e).mean() * 100), RMSE=float(np.sqrt((e ** 2).mean()) * 100),
                MAE_noapte=float(np.abs(e[:, noapte]).mean() * 100))


def main():
    d = np.load(REZ / "retea.npz")
    rho, adiacenta = d["rho"], d["adiacenta"]
    pred = {"naiv": naiv_sezonier(rho), "medie": medie_istorica(rho)}
    if "--refoloseste-arima" in sys.argv:
        pred["arima"] = np.load(REZ / "predictii.npz")["arima"]
    elif "--fara-arima" not in sys.argv:
        print("ARIMA", flush=True)
        pred["arima"] = arima(rho)
    nn_rez = retele_neuronale(rho, adiacenta)
    parametri = nn_rez.pop("parametri")
    istoric = nn_rez.pop("istoric")
    pred.update(nn_rez)
    np.savez_compressed(REZ / "predictii.npz", **pred)
    m = {k: {"validare": metrici(rho, v, VALIDARE), "test": metrici(rho, v, TEST)} for k, v in pred.items()}
    m["_parametri"] = parametri
    m["_istoric"] = istoric
    (REZ / "metrici_predictie.json").write_text(json.dumps(m, indent=2))
    for k, v in m.items():
        if not k.startswith("_"):
            print(f"{k:6s} test: MAE {v['test']['MAE']:.2f}  RMSE {v['test']['RMSE']:.2f}  noapte {v['test']['MAE_noapte']:.2f}")


if __name__ == "__main__":
    main()
