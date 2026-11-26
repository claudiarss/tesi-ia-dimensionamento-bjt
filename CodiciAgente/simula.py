"""Strumento dell'agente: simula un circuito con LTspice e aggiunge il risultato al CSV agente_OBIETTIVO_semeSEME.csv.
Uso: python simula.py OBIETTIVO SEME                        crea il CSV con le 20 prove iniziali
     python simula.py OBIETTIVO SEME RB1 RB2 RC RE CB CC CE  simula un circuito (ohm e farad, es. 4700 1e-6)"""
import csv
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "CodiciSimulazioni" / "simulazioni"))
from esperimenti_ltspice import prova, numero, RESISTENZE, CAPACITA, FILE_RISULTATI

COMPONENTI = ["RB1", "RB2", "RC", "RE", "CB", "CC", "CE"]
LISTE = [RESISTENZE] * 4 + [CAPACITA] * 3

obiettivo, seme = sys.argv[1], int(sys.argv[2])
file_csv = Path(__file__).parent / f"agente_{obiettivo}_seme{seme}.csv"

# Prima volta: CSV con le 20 prove iniziali, le stesse dell'ottimizzazione bayesiana con lo stesso seme
if not file_csv.exists():
    with open(FILE_RISULTATI, encoding="utf-8-sig") as f:
        righe = f.read().splitlines()   # intestazione + 1000 prove del Latin Hypercube
    scelte = np.random.default_rng(seme).choice(len(righe) - 1, 20, replace=False)
    with open(file_csv, "w", encoding="utf-8-sig") as f:
        f.write(righe[0] + ";origine\n")
        for i in scelte:
            f.write(righe[i + 1] + ";LHS\n")
    print(f"Creato {file_csv.name} con le 20 prove iniziali.")
    sys.exit()

# Controllo dei valori: solo valori commerciali
modifiche = {}
for componente, lista, testo in zip(COMPONENTI, LISTE, sys.argv[3:], strict=True):   # servono 7 valori
    valore = float(testo)
    if valore not in lista:
        sys.exit(f"{componente} = {testo} non è un valore commerciale: non simulo.")
    modifiche[componente] = valore

# Simulazione e scrittura nel CSV
with open(file_csv, encoding="utf-8-sig") as f:
    numero_prova = len(f.readlines()) - 20   # righe = intestazione + 20 iniziali + simulazioni dell'agente
risultati = prova(f"agente_{numero_prova}", modifiche)
riga = {"prova": f"AG {numero_prova}"} | modifiche | risultati
with open(file_csv, "a", newline="", encoding="utf-8-sig") as f:
    csv.writer(f, delimiter=";").writerow([numero(v) for v in riga.values()] + ["agente"])
for nome, v in riga.items():
    print(f"{nome} = {numero(v)}")
