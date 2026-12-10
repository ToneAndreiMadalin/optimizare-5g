"""Parametrii comuni ai experimentelor (zona studiata, impartirea datelor, modelul retelei 5G)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATE = ROOT / "date"
REZ = ROOT / "rezultate"
WEB_DATA = ROOT / "web" / "public" / "data"
FIG_TEZA = ROOT.parent / "lucrare" / "figuri"

# --- zona studiata: 30 x 30 patrate (~7 x 7 km) in jurul Domului (patratul 5060) --------------------
# Grila are 100 x 100 patrate de ~235 m; id = rand * 100 + coloana + 1, randul 0 fiind la sud.
RAND0, COL0, LATURA = 35, 44, 30
CELULA = 2              # o celula de capacitate = 2 x 2 patrate (~470 m)
GRUP = 5                # o celula de acoperire = 5 x 5 celule de capacitate (~2,3 km)
N_LAT = LATURA // CELULA            # 15 -> 225 celule de capacitate
N_GRUP = N_LAT // GRUP              # 3  -> 9 celule de acoperire

# --- impartirea in timp (ora locala; 51 de zile: 1 noiembrie - 21 decembrie 2013) --------------------
ZI_START = "2013-11-01"
NR_ZILE = 51
ANTRENARE = (0, 30 * 24)            # 1 - 30 noiembrie
VALIDARE = (30 * 24, 37 * 24)       # 1 - 7 decembrie
TEST = (37 * 24, 51 * 24)           # 8 - 21 decembrie

# --- reteaua 5G simulata ----------------------------------------------------------------------------
# Capacitatea unei celule se exprima in aceleasi unitati ca activitatea din setul de date: este
# percentila 99 a cererii orare din perioada de antrenare, pe toate celulele. Incarcarea rho = cerere / C.
PERCENTILA_CAPACITATE = 99
CAPACITATE_ACOPERIRE = 1.5          # capacitatea unei celule de acoperire, in multipli de C
RHO_MAX = 0.8                       # incarcarea maxima admisa pe celula de acoperire (marja de calitate)

# Modelul de consum EARTH (Auer et al., 2011), parametrii pentru o statie macro:
# P_in = N_TRX * (P0 + dP * P_out)  pentru P_out > 0;   P_in = N_TRX * P_sleep  in repaus
EARTH = dict(N_TRX=6, P0=130.0, dP=4.7, P_MAX=20.0, P_SLEEP=75.0)

# --- proba rapida a codului pe primele zile descarcate (LICENTA_PROBA=1); nu se foloseste in lucrare
import os
if os.environ.get("LICENTA_PROBA"):
    NR_ZILE = 8
    ANTRENARE, VALIDARE, TEST = (0, 120), (120, 156), (156, 192)
    REZ = ROOT / "rezultate_proba"
    WEB_DATA = ROOT / "rezultate_proba" / "web"
    FIG_TEZA = ROOT / "rezultate_proba" / "fig"
