// Explicatii pentru termenii tehnici: apar la hover (desktop) sau la atingere (telefon).
// Aceleasi texte formeaza glosarul din pagina „Despre”. Definitiile urmeaza textul lucrarii.
import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";

export const GLOSAR = {
  // modele de predictie
  naiv: ["Naiv sezonier", "Model de referință: presupune că încărcarea de la o oră este egală cu cea de la aceeași oră din ziua precedentă."],
  medie: ["Medie istorică", "Model de referință: media încărcării celulei din luna de antrenare, pentru aceeași oră și aceeași zi a săptămânii."],
  arima: ["ARIMA", "Model statistic clasic (SARIMA), câte unul pentru fiecare celulă. Prezice încărcarea din valorile orelor precedente și de la aceeași oră din ziua anterioară. A obținut cele mai mici erori."],
  lstm: ["LSTM", "Rețea neuronală recurentă (Long Short-Term Memory), un singur model pentru toate celulele. Prezice încărcarea din ultimele 48 de ore de trafic ale celulei."],
  gnn: ["GNN (T-GCN)", "Rețea neuronală pe grafuri (Temporal Graph Convolutional Network). Pe lângă istoricul celulei, folosește și traficul celulelor vecine."],
  // strategii
  mereu_pornit: ["Mereu pornit", "Situația de referință: toate celulele rămân active tot timpul. Față de ea se calculează economia de energie."],
  reactiv: ["Prag reactiv", "Strategia cu prag care folosește încărcarea observată în ora precedentă, fără model de predicție: presupune că traficul nu se schimbă de la o oră la alta."],
  predictiv: ["Prag + predicții", "O celulă este oprită în ora următoare dacă încărcarea prezisă de model (ARIMA, LSTM sau GNN) e sub prag și celula de acoperire poate prelua traficul fără să treacă de 80% din capacitate."],
  rl: ["Agent RL (DQN)", "Agent de învățare prin recompensă (Deep Q-Network) care decide oră cu oră, pentru fiecare celulă, dacă o oprește. Un strat de siguranță îi verifică deciziile."],
  oracol: ["Oracol", "Strategie teoretică: folosește traficul real al orei următoare, care în practică nu poate fi cunoscut. Arată limita maximă, adică ce s-ar economisi cu o predicție perfectă."],
  prag: ["Prag de oprire", "O celulă poate fi oprită doar dacă încărcarea ei estimată e sub această valoare (în procente din capacitatea celulei). Pragul fiecărei strategii a fost ales pe săptămâna de validare."],
  // erori
  mae: ["MAE", "Eroarea medie absolută (Mean Absolute Error): cu cât greșește modelul, în medie, față de traficul real. Aici, în procente din capacitatea unei celule."],
  rmse: ["RMSE", "Rădăcina erorii medii pătratice (Root Mean Square Error): ca MAE, dar penalizează mai mult greșelile mari."],
  mae_noapte: ["MAE noaptea", "Eroarea medie doar pe orele 00:00–06:00, când se iau cele mai multe decizii de oprire."],
  // retea si rezultate
  capacitate: ["Celulă de capacitate", "Celulă 5G care deservește 2 × 2 pătrate ale grilei (aproximativ 470 × 470 m) și poate fi oprită când are trafic puțin. Zona are 225."],
  acoperire: ["Celulă de acoperire", "Celulă mereu activă, peste 5 × 5 celule de capacitate, care preia traficul celor oprite, până la 80% din capacitatea ei. Zona are 9."],
  repaus: ["Repaus", "Celula de capacitate e oprită temporar și consumă mult mai puțin (450 W față de cel puțin 780 W activă); traficul ei trece pe celula de acoperire."],
  incarcare: ["Încărcare", "Traficul celulei raportat la capacitatea ei: 100% înseamnă celulă plină."],
  peste_capacitate: ["Peste capacitate", "Celula are, în ora respectivă, mai mult trafic decât capacitatea ei (încărcare peste 100%)."],
  economie: ["Energie economisită", "Cu cât scade consumul față de rețeaua în care toate celulele sunt mereu active."],
  nedeservit: ["Trafic nedeservit", "Traficul care nu a putut fi preluat: celulele oprite își trec traficul pe celula de acoperire, iar ce depășește capacitatea acesteia rămâne nedeservit. În procente din traficul total."],
  congestie: ["Ore cu congestie", "Orele în care cel puțin o celulă de acoperire a depășit 80% din capacitatea ei."],
  comutari: ["Comutări", "De câte ori celulele și-au schimbat starea (oprire sau pornire) în perioada de test. Mai puține comutări înseamnă o rețea mai stabilă."],
  celule_ora: ["Celule-oră în repaus", "Din toate perechile celulă × oră ale perioadei de test, procentul în care celula a fost în repaus."],
  putere: ["Putere consumată", "Consumul tuturor stațiilor în ora selectată, calculat cu modelul EARTH."],
  energie: ["Energie consumată", "Energia consumată de rețea în cele 14 zile de test, calculată cu modelul EARTH."],
  earth: ["Modelul EARTH", "Model de consum al stațiilor de bază (Auer et al., 2011): un consum fix, plus o parte care crește cu traficul; în repaus, consumul scade."],
};

// cheia termenului pentru fiecare strategie (Prag + ARIMA/LSTM/GNN au aceeasi explicatie)
export const TERMEN_STRATEGIE = { mereu_pornit: "mereu_pornit", reactiv: "reactiv", arima: "predictiv", lstm: "predictiv", gnn: "predictiv", rl: "rl", oracol: "oracol" };

export default function Termen({ k, children }) {
  const ref = useRef(null);
  const [poz, setPoz] = useState(null);
  const intrare = GLOSAR[k];

  const arata = () => {
    const r = ref.current.getBoundingClientRect();
    const latime = Math.min(300, window.innerWidth - 16);
    const left = Math.max(8, Math.min(r.left, window.innerWidth - latime - 8));
    const sus = r.bottom + 120 > window.innerHeight;     // nu incape dedesubt -> deasupra
    setPoz({ left, latime, top: sus ? undefined : r.bottom + 6, bottom: sus ? window.innerHeight - r.top + 6 : undefined });
  };
  const ascunde = () => setPoz(null);

  useEffect(() => {
    if (!poz) return;
    const inchide = (e) => { if (!ref.current?.contains(e.target)) ascunde(); };
    window.addEventListener("scroll", ascunde, true);
    document.addEventListener("pointerdown", inchide);
    return () => { window.removeEventListener("scroll", ascunde, true); document.removeEventListener("pointerdown", inchide); };
  }, [poz]);

  if (!intrare) return children;
  return (
    <>
      <span ref={ref} className="termen" tabIndex={0}
        onPointerEnter={(e) => e.pointerType === "mouse" && arata()}
        onPointerLeave={(e) => e.pointerType === "mouse" && ascunde()}
        onClick={(e) => { e.preventDefault(); e.stopPropagation(); poz ? ascunde() : arata(); }}
        onKeyDown={(e) => { if (e.key === "Enter") arata(); if (e.key === "Escape") ascunde(); }} onBlur={ascunde}>
        {children ?? intrare[0]}
      </span>
      {poz && createPortal(
        <div className="explicatie" role="tooltip"
          style={{ left: poz.left, width: poz.latime, top: poz.top, bottom: poz.bottom }}>
          <b>{intrare[0]}</b> {intrare[1]}
        </div>, document.body)}
    </>
  );
}

// glosarul complet, pentru pagina „Despre”
export function Glosar() {
  return (
    <dl className="glosar">
      {Object.entries(GLOSAR).map(([k, [termen, text]]) => (
        <div key={k}><dt>{termen}</dt><dd>{text}</dd></div>
      ))}
    </dl>
  );
}
