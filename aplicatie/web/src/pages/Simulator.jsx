import { useMemo, useState } from "react";
import { Area, AreaChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import Termen, { GLOSAR, TERMEN_STRATEGIE } from "../Termen.jsx";
import { NUME_STRATEGIE, eticheta, useDate, nr } from "../data.js";
import { decizii, stareAnterioara } from "../lib/strategii.js";
import { evalueaza } from "../lib/simulare.js";

const ESTIMATORI = ["reactiv", "arima", "lstm", "gnn", "oracol"];

export default function Simulator() {
  const { retea, serii, rezultate } = useDate();
  const [estimator, setEstimator] = useState("arima");
  const [prag, setPrag] = useState(rezultate.strategii.arima.prag);
  const grup = retea.celule.map((c) => c.grup);

  const ev = useMemo(() => evalueaza(serii.real, decizii(estimator, retea, serii, rezultate, prag), grup, retea,
    stareAnterioara(estimator, retea, serii, rezultate, prag)),
    [estimator, prag, retea, serii, rezultate]);
  const rl = rezultate.strategii.rl.test;
  const date = ev.ore.map((o, t) => ({ eticheta: eticheta(retea, t, true), consum: o.putere / 1000,
    economisit: (o.ref - o.putere) / 1000, repaus: o.repaus }));

  return (
    <>
      <h2>Simulator de strategii</h2>
      <p className="intro">
        Alegeți ce informație folosește strategia despre traficul din ora următoare și pragul de încărcare sub care o celulă poate fi oprită.
        Aplicația recalculează deciziile pentru fiecare oră din perioada de test și arată energia economisită și traficul care nu a putut fi deservit.
      </p>
      <div className="grila-harta">
        <div className="card">
          <h3>Consumul rețelei, oră cu oră</h3>
          <ResponsiveContainer width="100%" height={360}>
            <AreaChart data={date} margin={{ top: 10, right: 20, left: 0, bottom: 10 }}>
              <CartesianGrid stroke="#eef1f4" />
              <XAxis dataKey="eticheta" minTickGap={60} tick={{ fontSize: 12 }} />
              <YAxis width={64} tick={{ fontSize: 12 }} tickFormatter={(v) => `${nr(v)} kW`} />
              <Tooltip formatter={(v) => `${nr(v, 1)} kW`} />
              <Legend />
              <Area isAnimationActive={false} dataKey="consum" name="Consum cu strategia aleasă" stackId="1" stroke="#1f5f99" fill="#cfe0f0" />
              <Area isAnimationActive={false} dataKey="economisit" name="Energie economisită" stackId="1" stroke="#1f7f73" fill="#a3d6c8" />
            </AreaChart>
          </ResponsiveContainer>
          <ResponsiveContainer width="100%" height={160}>
            <AreaChart data={date} margin={{ top: 10, right: 20, left: 0, bottom: 0 }}>
              <CartesianGrid stroke="#eef1f4" />
              <XAxis dataKey="eticheta" minTickGap={60} tick={{ fontSize: 12 }} />
              <YAxis width={64} tick={{ fontSize: 12 }} domain={[0, retea.celule.length]} />
              <Tooltip />
              <Area isAnimationActive={false} dataKey="repaus" name="Celule în repaus" stroke="#5c6670" fill="#dde3e9" />
            </AreaChart>
          </ResponsiveContainer>
        </div>
        <div className="coloana">
          <div className="card control">
            <span>Informația folosită pentru decizie</span>
            <select value={estimator} onChange={(e) => setEstimator(e.target.value)}>
              {ESTIMATORI.map((s) => <option key={s} value={s}>{NUME_STRATEGIE[s]}</option>)}
            </select>
            <p className="nota" style={{ margin: 0 }}>{GLOSAR[TERMEN_STRATEGIE[estimator]][1]}</p>
            <span style={{ marginTop: 10 }}><Termen k="prag">Pragul de oprire</Termen>: <b>{nr(prag * 100, 0)}%</b> din capacitate</span>
            <input type="range" min={0.02} max={0.6} step={0.02} value={prag} onChange={(e) => setPrag(+e.target.value)} />
            <button className="buton" onClick={() => setPrag(rezultate.strategii[estimator].prag)}>
              Pragul ales pe validare ({nr(rezultate.strategii[estimator].prag * 100, 0)}%)
            </button>
          </div>
          <div className="card">
            <h3>Rezultat (14 zile)</h3>
            <div className="kpis">
              <div className="kpi verde"><small><Termen k="economie" /></small><strong>{nr(ev.economie, 1)}%</strong></div>
              <div className={`kpi ${ev.nedeservit > 0.1 ? "rosu" : ""}`}><small><Termen k="nedeservit" /></small><strong>{nr(ev.nedeservit, 3)}%</strong></div>
              <div className="kpi"><small><Termen k="congestie" /></small><strong>{nr(ev.oreCongestie)}</strong></div>
              <div className="kpi"><small><Termen k="comutari" /></small><strong>{nr(ev.comutari)}</strong></div>
            </div>
            <p className="nota">Pentru comparație, agentul RL (DQN): economie {nr(rl.economie, 1)}%, trafic nedeservit {nr(rl.nedeservit, 3)}%.</p>
          </div>
        </div>
      </div>
    </>
  );
}
