"""Descarca o zi din setul Telecom Italia (Milano) si o agrega pe ore.

Setul: "Telecommunications - SMS, Call, Internet - MI", Harvard Dataverse, doi:10.7910/DVN/EGZHFV
(Barlacchi et al., 2015). Fiecare fisier zilnic contine, pentru fiecare patrat al grilei (10 000) si
fiecare interval de 10 minute, activitatea de SMS, apeluri si Internet, pe coduri de tara.

Rezultat: date/zile/<zi>.npz cu doua matrice 10000 x 24 (patrat x ora locala):
  internet - activitatea de Internet
  voce_sms - SMS-uri + apeluri (intrare si iesire)

Rulare: python descarca_date.py 2013-11-01 <email>   (sau variabila de mediu DATAVERSE_EMAIL)
"""
import json, os, subprocess, sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1] / "date"
DATASET = "doi:10.7910/DVN/EGZHFV"
API = "https://dataverse.harvard.edu/api"
COLS = ["square", "t", "country", "sms_in", "sms_out", "call_in", "call_out", "internet"]


def curl_json(*args):
    out = subprocess.run(["curl", "-s", "--fail", *args], capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def file_ids():
    cache = ROOT / "fisiere.json"
    if not cache.exists():
        files = curl_json(f"{API}/datasets/:persistentId/?persistentId={DATASET}")["data"]["latestVersion"]["files"]
        cache.write_text(json.dumps({f["dataFile"]["filename"]: f["dataFile"]["id"] for f in files}))
    return json.loads(cache.read_text())


def signed_url(fid, email):
    """Formularul de acces (guestbook) al setului cere doar o adresa de email."""
    body = json.dumps({"guestbookResponse": {"email": email}})
    return curl_json("-X", "POST", "-H", "Content-Type: application/json", "-d", body,
                     f"{API}/access/datafile/{fid}?signed=true")["data"]["signedUrl"]


def main(day, email):
    out = ROOT / "zile" / f"{day}.npz"
    if out.exists():
        return
    raw = ROOT / "brut" / f"{day}.txt"
    raw.parent.mkdir(parents=True, exist_ok=True)
    fid = file_ids()[f"sms-call-internet-mi-{day}.txt"]
    for attempt in range(3):
        r = subprocess.run(["curl", "-s", "-L", "--fail", "-o", str(raw), signed_url(fid, email)])
        if r.returncode == 0:
            break
    else:
        sys.exit(f"{day}: descarcarea a esuat")

    df = pd.read_csv(raw, sep="\t", header=None, names=COLS).fillna(0)
    start = pd.Timestamp(day, tz="Europe/Rome").value // 10**6          # ms la ora 00:00 locala
    df["hour"] = ((df["t"] - start) // 3_600_000).astype(int)
    df["voce_sms"] = df[["sms_in", "sms_out", "call_in", "call_out"]].sum(axis=1)
    g = df.groupby(["square", "hour"])[["internet", "voce_sms"]].sum().reset_index()
    arr = {k: np.zeros((10000, 24), dtype=np.float32) for k in ("internet", "voce_sms")}
    for k in arr:
        arr[k][g["square"].values - 1, g["hour"].values] = g[k].values
    np.savez_compressed(out, **arr)
    raw.unlink()
    print(day, "ok", flush=True)


if __name__ == "__main__":
    # formularul de acces al setului cere o adresa de email: argumentul 2 sau variabila DATAVERSE_EMAIL
    email = sys.argv[2] if len(sys.argv) > 2 else os.environ.get("DATAVERSE_EMAIL")
    if not email:
        sys.exit("Setati adresa de email: python descarca_date.py <zi> <email>  sau  DATAVERSE_EMAIL=...")
    main(sys.argv[1], email)
