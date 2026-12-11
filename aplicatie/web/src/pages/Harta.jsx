import { useEffect, useMemo, useState } from "react";
import L from "leaflet";
import { MapContainer, Rectangle, TileLayer, Tooltip, useMapEvents } from "react-leaflet";
import Termen, { GLOSAR, TERMEN_STRATEGIE } from "../Termen.jsx";
import { CULORI_MODEL, NUME_STRATEGIE, SCALA_INCARCARE, culoareIncarcare, eticheta, useDate, useIngust, nr } from "../data.js";
import { decizii, stareAnterioara } from "../lib/strategii.js";
import { evalueaza } from "../lib/simulare.js";

// de la acest nivel de zoom, fiecare celula se imparte in cele 4 patrate ale grilei Telecom Italia (~235 m)
const ZOOM_PATRATE = 14;

// zoomul hartii + clic pe harta in afara celulelor (deselecteaza celula)
function UrmaresteHarta({ onZoom, onClicGol }) {
  const map = useMapEvents({ zoomend: () => onZoom(map.getZoom()), click: onClicGol });
  return null;
}

export default function Harta() {
  const { retea, serii, rezultate, patrate } = useDate();
  const [zoom, setZoom] = useState(13);
  const detaliat = zoom >= ZOOM_PATRATE;
  const [strategie, setStrategie] = useState("arima");
  const [t, setT] = useState(28);          // luni, 9 decembrie, ora 04:00
  const [ruleaza, setRuleaza] = useState(false);
  const [selectata, setSelectata] = useState(null);
  const T = retea.ore;

  const repaus = useMemo(() => decizii(strategie, retea, serii, rezultate), [strategie, retea, serii, rezultate]);
  const evaluare = useMemo(() => evalueaza(serii.real, repaus, retea.celule.map((c) => c.grup), retea,
    stareAnterioara(strategie, retea, serii, rezultate)), [repaus, strategie, serii, retea, rezultate]);

  useEffect(() => {
    if (!ruleaza) return undefined;
    const id = setInterval(() => setT((x) => (x + 1) % T), 350);
    return () => clearInterval(id);
  }, [ruleaza, T]);

  const ora = evaluare.ore[t];
  const ingust = useIngust();
  const centru = [(retea.limite[0][0] + retea.limite[1][0]) / 2, (retea.limite[0][1] + retea.limite[1][1]) / 2];
  const cel = selectata != null ? retea.celule[selectata] : null;
  // clic pe celula: o selecteaza; al doilea clic pe aceeasi celula o deselecteaza
  const alege = (e, i) => { L.DomEvent.stopPropagation(e); setSelectata((s) => (s === i ? null : i)); };
  useEffect(() => {
    const esc = (e) => e.key === "Escape" && setSelectata(null);
    window.addEventListener("keydown", esc);
    return () => window.removeEventListener("keydown", esc);
  }, []);

  return (
    <>
      <h2>Harta rețelei</h2>
      <p className="intro">
        Zona studiată din Milano (aproximativ 7 × 7 km) este acoperită de {retea.celule.length} celule de capacitate 5G, care pot fi
        oprite, și de {retea.grupuri.length} celule de acoperire, mereu active (chenarele punctate). Culoarea arată încărcarea fiecărei
        celule în ora selectată; celulele gri sunt în repaus, iar traficul lor este preluat de celula de acoperire.
      </p>
      <div className="grila-harta">
        <div>
          <div className="harta">
            <MapContainer center={centru} zoom={ingust ? 12 : 13} style={{ height: "100%" }} scrollWheelZoom={false}>
              <TileLayer attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
                url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
              <UrmaresteHarta onZoom={setZoom} onClicGol={() => setSelectata(null)} />
              {detaliat && patrate.patrate.map((p, k) => {
                // fata de un sfert din capacitatea celulei; rosul (peste capacitate) se foloseste doar pentru celula intreaga
                const r = patrate.incarcare[k][t] / 1000;
                const off = repaus[p.celula][t];
                const totalCelula = patrate.incarcare.slice(p.celula * 4, p.celula * 4 + 4).reduce((s, v) => s + v[t], 0);
                return (
                  <Rectangle key={`p${p.id}`} bounds={p.limite} eventHandlers={{ click: (e) => alege(e, p.celula) }}
                    pathOptions={{ color: "#ffffff", weight: 0.4, fillColor: off ? "#b9c2cb" : culoareIncarcare(Math.min(r, 0.999)), fillOpacity: off ? 0.75 : 0.72 }}>
                    <Tooltip sticky>
                      Pătratul {p.id} (celula {p.celula + 1}): {totalCelula > 0 ? nr((patrate.incarcare[k][t] / totalCelula) * 100, 0) : 0}% din
                      traficul celulei{off ? " · celula e în repaus" : ""}
                    </Tooltip>
                  </Rectangle>
                );
              })}
              {retea.celule.map((c) => {
                const r = serii.real[c.i][t];
                const off = repaus[c.i][t];
                return (
                  <Rectangle key={c.i} bounds={c.limite} eventHandlers={{ click: (e) => alege(e, c.i) }}
                    interactive={!detaliat}
                    pathOptions={{ color: "#ffffff", weight: detaliat ? 1.6 : 0.6,
                      fill: !detaliat, fillColor: off ? "#b9c2cb" : culoareIncarcare(r), fillOpacity: off ? 0.75 : 0.72 }}>
                    <Tooltip sticky>Celula {c.i + 1}: încărcare {nr(r * 100, 1)}%{off ? " · în repaus" : ""}</Tooltip>
                  </Rectangle>
                );
              })}
              {retea.grupuri.map((g) => (
                <Rectangle key={`g${g.g}`} bounds={g.limite} interactive={false}
                  pathOptions={{ color: "#1f5f99", weight: 2, dashArray: "6 6", fill: false }} />
              ))}
              {cel && (
                // celula selectata: contur portocaliu gros, cu margine alba, desenat peste toate straturile
                <>
                  <Rectangle bounds={cel.limite} interactive={false} pathOptions={{ color: "#ffffff", weight: 7, fill: false }} />
                  <Rectangle bounds={cel.limite} interactive={false} pathOptions={{ color: "#e67e22", weight: 4, fill: false }} />
                </>
              )}
            </MapContainer>
          </div>
          <div className="card" style={{ marginTop: 12 }}>
            <div className="rand">
              <button className="buton principal" onClick={() => setRuleaza(!ruleaza)}>{ruleaza ? "Pauză" : "Redă ziua"}</button>
              <b style={{ minWidth: 150 }}>{eticheta(retea, t)}</b>
              <input type="range" min={0} max={T - 1} value={t} onChange={(e) => setT(+e.target.value)} style={{ flex: 1 }} />
            </div>
            <div className="legenda" style={{ marginTop: 8 }}>
              <span><Termen k="incarcare">încărcare</Termen> 0%</span>
              <span className="scala">{SCALA_INCARCARE.map((c) => <i key={c} style={{ background: c }} />)}</span>
              <span>100%</span>
              <span><i style={{ background: "#c0392b" }} /><Termen k="peste_capacitate">peste capacitate</Termen></span>
              <span><i style={{ background: "#b9c2cb" }} /><Termen k="repaus">celulă în repaus</Termen></span>
              <span><i style={{ border: "2px dashed #1f5f99" }} /><Termen k="acoperire">celulă de acoperire</Termen></span>
            </div>
            <p className="nota" style={{ marginTop: 6 }}>
              {detaliat
                ? "Vedere detaliată: fiecare celulă (chenar alb) e împărțită în cele 4 pătrate ale grilei Telecom Italia, de aproximativ 235 m, colorate după traficul propriu, raportat la un sfert din capacitatea celulei. Depășirea capacității (roșu) și deciziile de oprire rămân la nivelul celulei."
                : "Măriți harta (+) pentru a vedea cele 4 pătrate de aproximativ 235 m din fiecare celulă."}
            </p>
          </div>
        </div>

        <div className="coloana">
          <div className="card control">
            <span>Strategia de oprire a celulelor</span>
            <select value={strategie} onChange={(e) => setStrategie(e.target.value)}>
              {["mereu_pornit", "reactiv", "arima", "lstm", "gnn", "rl", "oracol"].map((s) => (
                <option key={s} value={s}>{NUME_STRATEGIE[s]}</option>
              ))}
            </select>
            <p className="nota" style={{ margin: 0 }}>{GLOSAR[TERMEN_STRATEGIE[strategie]][1]}</p>
          </div>
          <div className="card">
            <h3>În ora selectată</h3>
            <div className="kpis">
              <div className="kpi"><small><Termen k="repaus">Celule în repaus</Termen></small><strong>{ora.repaus} / {retea.celule.length}</strong></div>
              <div className="kpi verde"><small><Termen k="economie">Economie în această oră</Termen></small><strong>{nr((1 - ora.putere / ora.ref) * 100, 1)}%</strong></div>
              <div className="kpi"><small><Termen k="putere" /></small><strong>{nr(ora.putere / 1000, 1)} kW</strong></div>
              <div className={`kpi ${ora.nedeservit > 0 ? "rosu" : ""}`}><small><Termen k="nedeservit" /></small><strong>{ora.nedeservit > 0 ? "da" : "nu"}</strong></div>
            </div>
          </div>
          <div className="card">
            <h3>Pe toată perioada de test (14 zile)</h3>
            <div className="kpis">
              <div className="kpi verde"><small><Termen k="economie" /></small><strong>{nr(evaluare.economie, 1)}%</strong></div>
              <div className="kpi"><small><Termen k="nedeservit" /></small><strong>{nr(evaluare.nedeservit, 3)}%</strong></div>
              <div className="kpi"><small><Termen k="celule_ora" /></small><strong>{nr(evaluare.celuleRepaus, 0)}%</strong></div>
              <div className="kpi"><small><Termen k="energie" /></small><strong>{nr(evaluare.energieKWh / 1000, 1)} MWh</strong></div>
            </div>
          </div>
          {cel && (
            <div className="card">
              <div className="rand" style={{ justifyContent: "space-between", marginBottom: 10 }}>
                <h3 style={{ margin: 0 }}><span className="marcaj-selectie" />Celula {cel.i + 1}</h3>
                <button className="buton" onClick={() => setSelectata(null)} aria-label="Deselectează celula">✕</button>
              </div>
              <table><tbody>
                <tr><td>Încărcare reală</td><td className="num">{nr(serii.real[cel.i][t] * 100, 1)}%</td></tr>
                <tr><td style={{ color: CULORI_MODEL.gnn }}>Încărcare prezisă (GNN)</td><td className="num">{nr(serii.predictii.gnn[cel.i][t] * 100, 1)}%</td></tr>
                <tr><td>Stare</td><td className="num">{repaus[cel.i][t] ? "repaus" : "activă"}</td></tr>
                <tr><td><Termen k="acoperire">Celula de acoperire</Termen></td><td className="num">{cel.grup + 1}</td></tr>
              </tbody></table>
            </div>
          )}
        </div>
      </div>
    </>
  );
}
