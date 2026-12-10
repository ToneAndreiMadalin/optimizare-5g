import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import Termen, { TERMEN_STRATEGIE } from "../Termen.jsx";
import { CULORI_MODEL, NUME_MODEL, NUME_STRATEGIE, useDate, useIngust, nr } from "../data.js";

const CULORI_STRATEGIE = { reactiv: "#9a9a9a", arima: CULORI_MODEL.arima, lstm: CULORI_MODEL.lstm, gnn: CULORI_MODEL.gnn, oracol: "#1a1a1a" };

export default function Comparatie() {
  const { rezultate } = useDate();
  const ingust = useIngust();
  const modele = Object.entries(rezultate.modele).filter(([, v]) => v.MAE != null);
  const minMae = Math.min(...modele.map(([, v]) => v.MAE));
  const strategii = ["mereu_pornit", "reactiv", "arima", "lstm", "gnn", "rl", "oracol"].filter((s) => rezultate.strategii[s]);
  const curbe = ["reactiv", "arima", "lstm", "gnn", "oracol"].filter((s) => rezultate.strategii[s]?.curba);
  // axa orizontala: repere fixe, lizibile (altfel Recharts pune o eticheta la fiecare punct al curbelor)
  const maxNedeservit = Math.max(...curbe.flatMap((s) => rezultate.strategii[s].curba.map((c) => c.nedeservit)));
  const REPERE = [0, 0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.15, 0.25, 0.5, 1, 2, 5];
  const maxX = REPERE.find((r) => r >= maxNedeservit) ?? maxNedeservit;
  // pe telefon, reperele mici s-ar suprapune (scara radical le aduna langa 0)
  const repereX = REPERE.filter((r) => r <= maxX && (!ingust || r === 0 || r === maxX || r >= 0.01));

  return (
    <>
      <h2>Comparația metodelor</h2>
      <p className="intro">Rezultatele tuturor modelelor și strategiilor pe perioada de test (8–21 decembrie 2013), calculate pe aceleași date.</p>
      <div className="grila-2">
        <div className="card">
          <h3>Modele de predicție</h3>
          <div className="tabel-scroll"><table>
            <thead><tr><th>Model</th><th style={{ textAlign: "right" }}><Termen k="mae" /></th><th style={{ textAlign: "right" }}><Termen k="rmse" /></th><th style={{ textAlign: "right" }}><Termen k="mae_noapte" /></th></tr></thead>
            <tbody>{modele.map(([m, v]) => (
              <tr key={m} className={v.MAE === minMae ? "bun" : ""}>
                <td style={{ color: CULORI_MODEL[m] }}><Termen k={m}>{NUME_MODEL[m]}</Termen></td>
                <td className="num">{nr(v.MAE, 2)}</td><td className="num">{nr(v.RMSE, 2)}</td><td className="num">{nr(v.MAE_noapte, 2)}</td>
              </tr>))}
            </tbody>
          </table></div>
          <p className="nota">Erori medii pe celulă, în procente din capacitatea unei celule. „Noaptea” = orele 00:00–06:00.</p>
        </div>
        <div className="card">
          <h3>Strategii de oprire a celulelor</h3>
          <div className="tabel-scroll"><table>
            <thead><tr><th>Strategie</th><th style={{ textAlign: "right" }}><Termen k="prag">Prag</Termen></th><th style={{ textAlign: "right" }}><Termen k="economie">Economie</Termen></th><th style={{ textAlign: "right" }}><Termen k="nedeservit">Nedeservit</Termen></th><th style={{ textAlign: "right" }}><Termen k="comutari" /></th></tr></thead>
            <tbody>{strategii.map((s) => {
              const v = rezultate.strategii[s];
              return (
                <tr key={s}>
                  <td><Termen k={TERMEN_STRATEGIE[s]}>{NUME_STRATEGIE[s]}</Termen></td>
                  <td className="num">{v.prag != null ? `${nr(v.prag * 100, 0)}%` : "–"}</td>
                  <td className="num">{nr(v.test.economie, 1)}%</td>
                  <td className="num">{nr(v.test.nedeservit, 3)}%</td>
                  <td className="num">{nr(v.test.comutari)}</td>
                </tr>);
            })}</tbody>
          </table></div>
          <p className="nota">Pragul fiecărei strategii a fost ales pe săptămâna de validare: cea mai mare economie cu trafic nedeservit sub {nr(rezultate.limitaNedeservit, 1)}%.</p>
        </div>
      </div>
      <div className="card" style={{ marginTop: 16 }}>
        <h3>Compromisul energie – calitate (toate pragurile, perioada de test)</h3>
        <ResponsiveContainer width="100%" height={ingust ? 420 : 380}>
          <LineChart margin={{ top: 10, right: ingust ? 16 : 30, left: ingust ? 0 : 10, bottom: 20 }}>
            <CartesianGrid stroke="#eef1f4" />
            <XAxis type="number" dataKey="nedeservit" name="Trafic nedeservit" tick={{ fontSize: 12 }} scale="sqrt"
              ticks={repereX} interval={0} domain={[0, maxX]} tickFormatter={(v) => `${String(v).replace(".", ",")}%`}
              label={{ value: "trafic nedeservit (%, scară radical)", position: "insideBottom", dy: 16, fontSize: 12 }} />
            <YAxis type="number" dataKey="economie" tick={{ fontSize: 12 }} tickFormatter={(v) => `${nr(v)}%`}
              width={ingust ? 44 : 60} label={ingust ? undefined : { value: "energie economisită (%)", angle: -90, position: "insideLeft", dy: 70, fontSize: 12 }} />
            <Tooltip formatter={(v) => `${nr(v, 3)}%`} />
            <Legend verticalAlign="top" height={ingust ? 64 : 36} />
            {curbe.map((s) => (
              <Line key={s} data={rezultate.strategii[s].curba} dataKey="economie" name={NUME_STRATEGIE[s]}
                stroke={CULORI_STRATEGIE[s]} dot={{ r: 2 }} strokeWidth={2} isAnimationActive={false} />
            ))}
          </LineChart>
        </ResponsiveContainer>
        <p className="nota">Fiecare punct corespunde unui prag. O strategie e mai bună dacă, la același trafic nedeservit, economisește mai multă energie (curba e mai sus).</p>
      </div>
    </>
  );
}
