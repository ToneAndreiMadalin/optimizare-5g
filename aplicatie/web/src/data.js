// Datele aplicatiei: rezultatele exportate de pipeline (pipeline/export_web.py) in public/data/.
import { createContext, useContext, useEffect, useState } from "react";

export const DateContext = createContext(null);
export const useDate = () => useContext(DateContext);

export function useIncarcaDate() {
  const [stare, setStare] = useState({ date: null, eroare: null });
  useEffect(() => {
    Promise.all(["retea", "serii", "rezultate", "patrate"].map((f) => fetch(`data/${f}.json`).then((r) => {
      if (!r.ok) throw new Error(`data/${f}.json: ${r.status}`);
      return r.json();
    })))
      .then(([retea, serii, rezultate, patrate]) => setStare({ date: { retea, serii, rezultate, patrate }, eroare: null }))
      .catch((e) => setStare({ date: null, eroare: e.message }));
  }, []);
  return stare;
}

// numere in format romanesc: virgula zecimala si spatiu intre grupele de mii (ca in lucrare): 18,1 · 3 666
// true pe ecrane inguste (telefon): graficele folosesc mai putine etichete
export function useIngust(latime = 600) {
  const interogare = `(max-width: ${latime}px)`;
  const [ingust, setIngust] = useState(() => window.matchMedia(interogare).matches);
  useEffect(() => {
    const m = window.matchMedia(interogare);
    const f = () => setIngust(m.matches);
    m.addEventListener("change", f);
    return () => m.removeEventListener("change", f);
  }, [interogare]);
  return ingust;
}

export function nr(v, zecimale = 0) {
  const [int, fr] = Math.abs(v).toFixed(zecimale).split(".");
  const semn = v < 0 && Number(Math.abs(v).toFixed(zecimale)) !== 0 ? "−" : "";
  return semn + int.replace(/\B(?=(\d{3})+(?!\d))/g, "\u00a0") + (fr ? "," + fr : "");
}

// eticheta unei ore din perioada de test, de ex. "lun. 9 dec., 03:00"
const ZILE = ["dum.", "lun.", "mar.", "mie.", "joi", "vin.", "sâm."];
export function eticheta(retea, t, scurt = false) {
  const d = new Date(retea.start);
  d.setHours(d.getHours() + t);
  const ora = String(d.getHours()).padStart(2, "0") + ":00";
  return scurt ? `${d.getDate()} dec. ${ora}` : `${ZILE[d.getDay()]} ${d.getDate()} dec., ${ora}`;
}

export const NUME_MODEL = { naiv: "Naiv sezonier", medie: "Medie istorică", arima: "ARIMA", lstm: "LSTM", gnn: "GNN (T-GCN)" };
export const NUME_STRATEGIE = {
  mereu_pornit: "Mereu pornit", reactiv: "Prag reactiv", arima: "Prag + ARIMA", lstm: "Prag + LSTM",
  gnn: "Prag + GNN", oracol: "Oracol (trafic cunoscut)", rl: "Agent RL (DQN)",
};
export const CULORI_MODEL = { real: "#1a1a1a", naiv: "#9a9a9a", medie: "#b58b2a", arima: "#7a4f8a", lstm: "#c0392b", gnn: "#1f5f99" };

// scala de culori pentru incarcare (0 -> 1+)
const SCALA = ["#eef6f4", "#cfe9e2", "#a3d6c8", "#6fbfab", "#3fa08c", "#1f7f73", "#0f5f5a", "#0a4448"];
export function culoareIncarcare(r) {
  if (r > 1) return "#c0392b";
  return SCALA[Math.min(SCALA.length - 1, Math.floor(r * SCALA.length))];
}
export const SCALA_INCARCARE = SCALA;
