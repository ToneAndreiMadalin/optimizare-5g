"""Agentul de invatare prin recompensa (Deep Q-Network) care decide oprirea celulelor de capacitate.

Mediul (Gymnasium): un pas = o ora. Observatia contine, pentru fiecare celula, incarcarea prezisa pentru
ora urmatoare (modelul ARIMA), incarcarea observata in ora precedenta, ora din zi, gradul de ocupare
estimat al celulei de acoperire si starea curenta a celulei. Actiunea: pentru fiecare celula, 0 = activa,
1 = repaus. Toate celulele folosesc aceeasi retea Q (politica partajata).

Un strat de siguranta trezeste celulele cu cea mai mare incarcare prezisa daca suma traficului preluat
ar depasi RHO_MAX din capacitatea celulei de acoperire. Recompensa unei celule:
    energia economisita fata de starea activa  -  LAMBDA * traficul nedeservit atribuit  -  MU * comutare
Agentul se antreneaza pe saptamana de validare si se evalueaza pe perioada de test.
"""
import json
from collections import deque

import gymnasium as gym
import numpy as np
import torch
from torch import nn

from config import CAPACITATE_ACOPERIRE, EARTH, REZ, RHO_MAX, TEST, VALIDARE
from simulare import evalueaza, putere

LAMBDA, MU = 30.0, 0.05
P_REF = EARTH["N_TRX"] * EARTH["P0"]
torch.manual_seed(0)
rng = np.random.default_rng(0)


class MediuRetea(gym.Env):
    def __init__(self, rho, pred, grup, ore):
        self.rho, self.pred, self.grup, self.ore = rho, pred, grup, ore
        self.N = rho.shape[0]
        self.observation_space = gym.spaces.Box(-np.inf, np.inf, shape=(self.N, 6), dtype=np.float32)
        self.action_space = gym.spaces.MultiBinary(self.N)

    def _obs(self):
        t = self.ore[self.k]
        p = np.nan_to_num(self.pred[:, t])
        grup_total = np.array([p[self.grup == g].sum() for g in range(self.grup.max() + 1)])
        ocupare = grup_total[self.grup] / (RHO_MAX * CAPACITATE_ACOPERIRE)
        h = t % 24
        return np.stack([p, self.rho[:, t - 1], np.full(self.N, np.sin(2 * np.pi * h / 24)),
                         np.full(self.N, np.cos(2 * np.pi * h / 24)), ocupare,
                         self.stare.astype(np.float32)], axis=1).astype(np.float32)

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        self.k = 0
        self.stare = np.zeros(self.N, dtype=bool)
        return self._obs(), {}

    def siguranta(self, actiune, t):
        """Trezeste celulele cu cea mai mare incarcare prezisa pana cand celula de acoperire nu e depasita."""
        a = actiune.astype(bool).copy()
        p = np.nan_to_num(self.pred[:, t])
        for g in range(self.grup.max() + 1):
            idx = np.where((self.grup == g) & a)[0]
            for k in idx[np.argsort(-p[idx])]:
                if p[a & (self.grup == g)].sum() <= RHO_MAX * CAPACITATE_ACOPERIRE:
                    break
                a[k] = False
        return a

    def step(self, actiune):
        t = self.ore[self.k]
        a = self.siguranta(actiune, t)
        r = self.rho[:, t]
        economie = (putere(r, True) - putere(r, ~a)) / P_REF
        recompensa = economie - MU * (a != self.stare)
        for g in range(self.grup.max() + 1):
            m = (self.grup == g) & a
            depasire = max(0.0, r[m].sum() - CAPACITATE_ACOPERIRE)
            if depasire > 0:
                recompensa[m] -= LAMBDA * depasire * r[m] / r[m].sum()
        self.stare = a
        self.k += 1
        gata = self.k >= len(self.ore)
        return (None if gata else self._obs()), recompensa.astype(np.float32), gata, False, {"repaus": a}


class ReteaQ(nn.Module):
    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(6, 64), nn.ReLU(), nn.Linear(64, 64), nn.ReLU(), nn.Linear(64, 2))

    def forward(self, x):
        return self.net(x)


def antreneaza(env, episoade=40, gamma=0.9, lr=1e-3, batch=512):
    q, tinta = ReteaQ(), ReteaQ()
    tinta.load_state_dict(q.state_dict())
    opt = torch.optim.Adam(q.parameters(), lr=lr)
    memorie = deque(maxlen=200_000)
    istoric = []
    for ep in range(episoade):
        eps = max(0.05, 1 - ep / (0.6 * episoade))
        obs, _ = env.reset()
        total, gata = 0.0, False
        while not gata:
            with torch.no_grad():
                greedy = q(torch.tensor(obs)).argmax(1).numpy()
            act = np.where(rng.random(env.N) < eps, rng.integers(0, 2, env.N), greedy)
            urm, rec, gata, _, info = env.step(act)
            efectiv = info["repaus"].astype(int)              # actiunea dupa stratul de siguranta
            for i in range(env.N):
                memorie.append((obs[i], efectiv[i], rec[i], None if gata else urm[i]))
            total += rec.sum()
            obs = urm
            if len(memorie) >= batch:
                for _ in range(4):
                    b = [memorie[j] for j in rng.integers(0, len(memorie), batch)]
                    s = torch.tensor(np.stack([x[0] for x in b]))
                    a = torch.tensor([x[1] for x in b])
                    r = torch.tensor([x[2] for x in b])
                    term = torch.tensor([x[3] is None for x in b])
                    s2 = torch.tensor(np.stack([x[3] if x[3] is not None else x[0] for x in b]))
                    with torch.no_grad():
                        y = r + gamma * tinta(s2).max(1).values * (~term)
                    loss = nn.functional.smooth_l1_loss(q(s).gather(1, a[:, None]).squeeze(1), y)
                    opt.zero_grad(); loss.backward(); opt.step()
        tinta.load_state_dict(q.state_dict())
        istoric.append(float(total))
        print(f"  episodul {ep + 1}/{episoade}: recompensa totala {total:.1f} (epsilon {eps:.2f})", flush=True)
    return q, istoric


def ruleaza(env, q):
    obs, _ = env.reset()
    repaus = np.zeros_like(env.rho, dtype=bool)
    gata = False
    while not gata:
        t = env.ore[env.k]
        with torch.no_grad():
            act = q(torch.tensor(obs)).argmax(1).numpy()
        obs, _, gata, _, info = env.step(act)
        repaus[:, t] = info["repaus"]
    return repaus


def main():
    d = np.load(REZ / "retea.npz")
    rho, grup = d["rho"], d["grup"]
    pred = np.load(REZ / "predictii.npz")["arima"]          # cel mai precis model (capitolul 3.3.4)
    env_val = MediuRetea(rho, pred, grup, np.arange(*VALIDARE))
    q, istoric = antreneaza(env_val)
    torch.save(q.state_dict(), REZ / "agent_dqn.pt")
    env_test = MediuRetea(rho, pred, grup, np.arange(*TEST))
    repaus = ruleaza(env_test, q)
    np.save(REZ / "repaus_rl.npy", repaus)
    rez = evalueaza(rho, repaus, grup, np.arange(*TEST))
    (REZ / "rl.json").write_text(json.dumps(dict(istoric=istoric, LAMBDA=LAMBDA, MU=MU,
                                                  test={k: v for k, v in rez.items() if "ora" not in k}), indent=2))
    print({k: v for k, v in rez.items() if "ora" not in k})


if __name__ == "__main__":
    main()
