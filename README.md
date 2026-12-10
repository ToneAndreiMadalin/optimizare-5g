# Optimizarea rețelelor de telecomunicații 5G prin învățare automată

Partea practică a unei lucrări de licență: predicția traficului dintr-o rețea 5G (ARIMA, LSTM, rețea neuronală pe grafuri T-GCN) și oprirea inteligentă a stațiilor de bază slab încărcate (strategii cu prag și un agent Deep Q-Network), pe date reale de trafic din Milano. Rezultatele pot fi explorate într-o aplicație web interactivă: **https://toneandreimadalin.github.io/optimizare-5g/**

- `aplicatie/pipeline/` — prelucrarea datelor, modelele, simularea rețelei și experimentele (Python, PyTorch, statsmodels, Gymnasium)
- `aplicatie/web/` — aplicația web (React, Vite, Leaflet, Recharts)

Instrucțiunile de rulare sunt în [aplicatie/README.md](aplicatie/README.md).

## Date

Datele de trafic provin din setul *Telecommunications – SMS, Call, Internet – MI* publicat de Telecom Italia pe Harvard Dataverse ([doi:10.7910/DVN/EGZHFV](https://doi.org/10.7910/DVN/EGZHFV)), descris în Barlacchi et al., *A multi-source dataset of urban life in the city of Milan and the Province of Trentino*, Scientific Data 2, 2015. Setul este distribuit sub licența [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/); datele derivate din `aplicatie/web/public/data/` sunt distribuite sub aceeași licență.

Fundalul hărții: © colaboratorii [OpenStreetMap](https://www.openstreetmap.org/copyright).
