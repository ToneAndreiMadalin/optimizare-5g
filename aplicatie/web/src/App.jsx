import { useState } from "react";
import { DateContext, useIncarcaDate } from "./data.js";
import Harta from "./pages/Harta.jsx";
import Predictie from "./pages/Predictie.jsx";
import Simulator from "./pages/Simulator.jsx";
import Comparatie from "./pages/Comparatie.jsx";
import Despre from "./pages/Despre.jsx";

const PAGINI = [
  { id: "harta", nume: "Hartă", comp: Harta },
  { id: "predictie", nume: "Predicție", comp: Predictie },
  { id: "simulator", nume: "Simulator", comp: Simulator },
  { id: "comparatie", nume: "Comparație", comp: Comparatie },
  { id: "despre", nume: "Despre", comp: Despre },
];

export default function App() {
  const { date, eroare } = useIncarcaDate();
  const [pagina, setPagina] = useState(() => (location.hash.slice(1) || "harta"));
  const Activa = (PAGINI.find((p) => p.id === pagina) || PAGINI[0]).comp;
  const schimba = (id) => { setPagina(id); history.replaceState(null, "", `#${id}`); };

  return (
    <div className="app">
      <header className="bara">
        <div className="titlu">
          <span className="logo">5G</span>
          <div>
            <h1>Rețea 5G Milano</h1>
            <p>Optimizare energetică prin predicția traficului și învățare automată</p>
          </div>
        </div>
        <nav>
          {PAGINI.map((p) => (
            <button key={p.id} className={p.id === pagina ? "activ" : ""} onClick={() => schimba(p.id)}>{p.nume}</button>
          ))}
        </nav>
      </header>
      <main>
        {eroare && <div className="mesaj eroare">Datele nu au putut fi încărcate ({eroare}).</div>}
        {!date && !eroare && <div className="mesaj">Se încarcă datele…</div>}
        {date && <DateContext.Provider value={date}><Activa /></DateContext.Provider>}
      </main>
    </div>
  );
}
