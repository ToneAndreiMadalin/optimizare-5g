import { useMemo, useState } from "react";
import { Brush, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import Termen from "../Termen.jsx";
import { CULORI_MODEL, NUME_MODEL, eticheta, useDate, useIngust, nr } from "../data.js";

const MODELE = ["naiv", "medie", "arima", "lstm", "gnn"];

export default function Predictie() {
  const { retea, serii } = useDate();
  const ingust = useIngust();
  const [celula, setCelula] = useState("total");
  const [vizibile, setVizibile] = useState({ lstm: true, gnn: true, arima: false, naiv: false, medie: false });

  // seria aleasa: o celula sau suma tuturor celulelor (traficul zonei)
  const date = useMemo(() => {
    const ia = (arr, t) => (celula === "total" ? arr.reduce((s, r) => s + r[t], 0) : arr[+celula][t]);
    return Array.from({ length: retea.ore }, (_, t) => {
      const rand = { t, eticheta: eticheta(retea, t, true), real: ia(serii.real, t) * 100 };
      MODELE.forEach((m) => { rand[m] = ia(serii.predictii[m], t) * 100; });
      return rand;
    });
  }, [celula, retea, serii]);

  const erori = MODELE.map((m) => {
    let s = 0, s2 = 0;
    date.forEach((d) => { const e = d[m] - d.real; s += Math.abs(e); s2 += e * e; });
    return { m, mae: s / date.length, rmse: Math.sqrt(s2 / date.length) };
  });
  const minim = Math.min(...erori.map((e) => e.mae));
  const unitate = celula === "total" ? "suma încărcărilor, % din capacitatea unei celule" : "% din capacitatea celulei";

  return (
    <>
      <h2>Predicția traficului</h2>
      <p className="intro">
        Fiecare model prezice încărcarea celulelor pentru ora următoare, folosind doar istoricul disponibil până atunci.
        Graficul compară predicțiile cu traficul real din perioada de test (8–21 decembrie 2013). Folosiți bara de jos pentru a mări un interval.
      </p>
      <div className="card" style={{ marginBottom: 16 }}>
        <div className="rand">
          <label className="control" style={{ minWidth: 240 }}>
            <span>Celula</span>
            <select value={celula} onChange={(e) => setCelula(e.target.value)}>
              <option value="total">Toată zona (suma celor {retea.celule.length} celule)</option>
              {retea.celule.map((c) => <option key={c.i} value={c.i}>Celula {c.i + 1}</option>)}
            </select>
          </label>
          <div className="legenda" style={{ fontSize: 13 }}>
            {MODELE.map((m) => (
              <label key={m} style={{ cursor: "pointer" }}>
                <input type="checkbox" checked={vizibile[m]} onChange={() => setVizibile({ ...vizibile, [m]: !vizibile[m] })} />
                <span style={{ color: CULORI_MODEL[m], fontWeight: 600 }}> {NUME_MODEL[m]}</span>
              </label>
            ))}
          </div>
        </div>
      </div>
      <div className="card">
        <ResponsiveContainer width="100%" height={ingust ? 360 : 420}>
          <LineChart data={date} margin={{ top: 10, right: ingust ? 12 : 20, left: ingust ? 0 : 10, bottom: 10 }}>
            <CartesianGrid stroke="#eef1f4" />
            <XAxis dataKey="eticheta" minTickGap={ingust ? 30 : 60} tick={{ fontSize: 12 }} />
            <YAxis tick={{ fontSize: 12 }} tickFormatter={(v) => nr(v)} width={ingust ? 48 : 60} label={ingust ? undefined : { value: unitate, angle: -90, position: "insideLeft", fontSize: 12, dy: 90 }} />
            <Tooltip formatter={(v) => `${nr(v, 1)}%`} />
            <Legend wrapperStyle={{ paddingTop: ingust ? 6 : 0 }} />
            <Line isAnimationActive={false} dataKey="real" name="Trafic real" stroke={CULORI_MODEL.real} dot={false} strokeWidth={2} />
            {MODELE.filter((m) => vizibile[m]).map((m) => (
              <Line isAnimationActive={false} key={m} dataKey={m} name={NUME_MODEL[m]} stroke={CULORI_MODEL[m]} dot={false} strokeWidth={1.6} strokeDasharray="5 3" />
            ))}
            <Brush dataKey="eticheta" height={26} stroke="#1f5f99" startIndex={0} endIndex={Math.min(71, retea.ore - 1)} />
          </LineChart>
        </ResponsiveContainer>
      </div>
      <div className="card" style={{ marginTop: 16 }}>
        <h3>Erorile modelelor pentru selecția curentă</h3>
        <table>
          <thead><tr><th>Model</th><th style={{ textAlign: "right" }}><Termen k="mae" /></th><th style={{ textAlign: "right" }}><Termen k="rmse" /></th></tr></thead>
          <tbody>
            {erori.map((e) => (
              <tr key={e.m} className={e.mae === minim ? "bun" : ""}>
                <td style={{ color: CULORI_MODEL[e.m] }}><Termen k={e.m}>{NUME_MODEL[e.m]}</Termen></td>
                <td className="num">{nr(e.mae, 2)}</td><td className="num">{nr(e.rmse, 2)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="nota">Erorile sunt exprimate în procente din capacitatea unei celule ({unitate}).</p>
      </div>
    </>
  );
}
