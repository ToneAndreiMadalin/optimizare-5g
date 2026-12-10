# Aplicația: date, modele, simulare și site

## 1. Experimentele (Python)

```bash
cd aplicatie/pipeline
P=../../.venv/bin/python
export DATAVERSE_EMAIL=adresa@exemplu.ro   # formularul de acces al setului de date cere un email
# 51 de zile din setul Telecom Italia (~17 GB descărcați, agregați pe ore; brutul se șterge)
python3 -c "import datetime as d; s=d.date(2013,11,1); print('\n'.join(str(s+d.timedelta(i)) for i in range(51)))" \
  | xargs -P 6 -I{} $P descarca_date.py {}
$P pregatire.py      # rețeaua simulată (225 celule de capacitate, 9 de acoperire)
$P modele.py         # naiv, medie istorică, ARIMA, LSTM, GNN  (~ zeci de minute)
$P experimente.py    # strategiile cu prag, pragul ales pe validare
$P rl.py             # agentul DQN
$P grafice.py        # figurile din capitolul 3 -> lucrare/figuri
$P export_web.py     # datele pentru site -> web/public/data
```

Parametrii (zona, împărțirea datelor, capacități, modelul EARTH) sunt în `pipeline/config.py`.
Setul de date cere, la descărcare, o adresă de email (formularul Dataverse), dată prin `DATAVERSE_EMAIL`.

## 2. Site-ul (React + Vite)

```bash
cd aplicatie/web
npm install
npm run dev        # http://localhost:5173
npm test           # testele simulării (JS vs. rezultatele din Python)
npm run build      # site static în web/dist
```

## 3. Publicare pe GitHub Pages

Publicarea este automată: la fiecare push pe ramura `main`, workflow-ul `.github/workflows/pages.yml` rulează testele, construiește site-ul și îl publică. Prima dată, în GitHub: Settings → Pages → Source: **GitHub Actions**. Adresa va fi `https://<utilizator>.github.io/<repository>/`.
