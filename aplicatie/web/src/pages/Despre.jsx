import { NUME_MODEL, useDate } from "../data.js";
import { Glosar } from "../Termen.jsx";

function descarca(nume, text) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([text], { type: "text/csv" }));
  a.download = nume;
  a.click();
}

export default function Despre() {
  const { retea, serii, rezultate } = useDate();

  const csvSerii = () => {
    const modele = Object.keys(serii.predictii);
    const rand = ["celula", "ora", "real", ...modele].join(",");
    const linii = [rand];
    retea.celule.forEach((c) => {
      for (let t = 0; t < retea.ore; t++) {
        linii.push([c.i + 1, t, serii.real[c.i][t], ...modele.map((m) => serii.predictii[m][c.i][t])].join(","));
      }
    });
    descarca("predictii_test.csv", linii.join("\n"));
  };
  const csvStrategii = () => {
    const linii = ["strategie,prag,economie_pct,nedeservit_pct,comutari"];
    Object.entries(rezultate.strategii).forEach(([s, v]) => linii.push([s, v.prag ?? "", v.test.economie, v.test.nedeservit, v.test.comutari].join(",")));
    descarca("strategii_test.csv", linii.join("\n"));
  };

  return (
    <div className="text">
      <h2>Despre aplicație</h2>
      <p>
        Aplicația face parte din lucrarea de licență <i>Optimizarea rețelelor de telecomunicații 5G prin învățare automată</i>.
        Ea arată cum poate fi redus consumul de energie al unei rețele 5G prin oprirea temporară a celulelor slab încărcate,
        pe baza predicției traficului din ora următoare.
      </p>
      <h3>Datele</h3>
      <p>
        Cererea de trafic provine din setul public <i>Telecommunications – SMS, Call, Internet – MI</i> publicat de Telecom Italia
        (Barlacchi et al., Scientific Data, 2015), sub licența ODbL. Setul descrie activitatea de Internet mobil din Milano în
        noiembrie–decembrie 2013, pe o grilă de pătrate de aproximativ 235 m, la intervale de 10 minute. Datele au fost agregate pe ore.
        Fiind colectate înainte de lansarea 5G, ele sunt folosite ca estimare a cererii de trafic, peste care este simulată o rețea 5G.
      </p>
      <h3>Rețeaua simulată</h3>
      <p>
        Zona studiată (30 × 30 pătrate în jurul Domului) este acoperită de {retea.celule.length} celule de capacitate, fiecare deservind
        2 × 2 pătrate, și de {retea.grupuri.length} celule de acoperire, fiecare peste 5 × 5 celule de capacitate. Celulele de acoperire sunt
        mereu active și preiau traficul celulelor oprite, până la {Math.round(retea.rhoMax * 100)}% din capacitatea lor. Consumul de
        energie este calculat cu modelul EARTH (Auer et al., 2011).
      </p>
      <h3>Modelele și strategiile</h3>
      <p>
        Modele de predicție: {Object.values(NUME_MODEL).join(", ")}. Antrenare pe 1–30 noiembrie, validare pe 1–7 decembrie,
        test pe 8–21 decembrie 2013. Strategiile de decizie: prag aplicat pe ultima valoare observată, prag aplicat pe predicții
        și un agent de învățare prin recompensă (Deep Q-Network).
      </p>
      <h3>Glosar</h3>
      <p>
        Termenii subliniați cu linie punctată din aplicație au o explicație scurtă, care apare când țineți mouse-ul deasupra lor
        sau când îi atingeți pe telefon. Aceleași explicații sunt adunate mai jos.
      </p>
      <Glosar />
      <h3>Export</h3>
      <div className="rand">
        <button className="buton" onClick={csvSerii}>Predicțiile pe perioada de test (CSV)</button>
        <button className="buton" onClick={csvStrategii}>Rezultatele strategiilor (CSV)</button>
      </div>
      <p className="nota">Hartă: © colaboratorii OpenStreetMap. Datele de trafic: © Telecom Italia, licența ODbL 1.0.</p>
    </div>
  );
}
