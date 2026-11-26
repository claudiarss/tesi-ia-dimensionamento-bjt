""" Passo 2: simulazioni con OB e GP """
import csv
from pathlib import Path
import numpy as np
from scipy.stats import norm
from sklearn.gaussian_process import GaussianProcessRegressor, GaussianProcessClassifier
from sklearn.gaussian_process.kernels import ConstantKernel, Matern, WhiteKernel
from esperimenti_ltspice import prova, numero, RESISTENZE, CAPACITA

CARTELLA = Path(__file__).parent
FILE_PROVE = CARTELLA / "risultati_esperimenti.csv"  # 1000 prove da LHS
COMPONENTI = ["RB1", "RB2", "RC", "RE", "CB", "CC", "CE"]
CATALOGO = np.array([RESISTENZE] * 4 + [CAPACITA] * 3) 

OBIETTIVO = "Av"   # da cambiare in Bw se si vuole calcolare la banda
SEME = 1           # ripetizioni: semi da 1 a 5
FILE_IA = CARTELLA / f"risultati_ottimizzazione_{OBIETTIVO}_seme{SEME}.csv"
N_INIZIALI = 20
N_IA = 150 if OBIETTIVO == "Av" else 100   # budget: 170 simulazioni per Av, 120 per Bw

def converti_in_numeri(riga):
    """ (CSV) formato Excel → numeri [tranne zona e ammissibile] """
    numeri = {}
    for nome, testo in riga.items():
        if nome in ("zona", "ammissibile"):
            numeri[nome] = testo
        else:
            numeri[nome] = float(testo.replace(",", ".")) #conversione
    return numeri

def valuta(esito):
    """Dall'esito di una simulazione: definisce valore da massimizzare (in log10) e se il circuito è accettabile."""
    av = esito["Av [V/V]"]
    fl = esito["fL [kHz]"] / 1000   # fL da kHz a MHz
    bw = esito["fH [MHz]"] - fl      # Bw = fH − fL in MHz
    if OBIETTIVO == "Av":
        valore = av
        accettabile = esito["ammissibile"] == "sì"
    else:
        valore = bw
        accettabile = esito["ammissibile"] == "sì" and av > 1   # vincolo
    return np.log10(valore), accettabile


generatore_casuale = np.random.default_rng(SEME)

""" Lettura e preparazione del file """
with open(FILE_PROVE, encoding="utf-8-sig") as f:
    prove_lhs = list(csv.DictReader(f, delimiter=";"))
file_ia = open(FILE_IA, "w", newline="", encoding="utf-8-sig")
scrittore = csv.writer(file_ia, delimiter=";")
scrittore.writerow(list(prove_lhs[0].keys()) + ["origine"])


posizioni = []  # posizione dei valori nelle liste
valori_obiettivo, accettabili = [], [] 

for i in generatore_casuale.choice(len(prove_lhs), N_INIZIALI, replace=False):
    riga = prove_lhs[i]
    valori = list(riga.values())
    scrittore.writerow(valori + ["LHS"])
    esito = converti_in_numeri(riga)
    # posizione di ogni componente nella sua lista dei 49 valori commerciali
    posizioni_circuito = []
    for componente in COMPONENTI:
        if componente.startswith("R"):         # RB1, RB2, RC, RE
            valori_commerciali = RESISTENZE
        else:                                  # CB, CC, CE
            valori_commerciali = CAPACITA
        valore_componente = esito[componente]                       # es. RB1 = 750 Ω
        posizione = valori_commerciali.index(valore_componente)     # 750 è il 22° della lista → posizione 21
        posizioni_circuito.append(posizione)
    posizioni.append(posizioni_circuito)
    valore, accettabile = valuta(esito)
    valori_obiettivo.append(valore)
    accettabili.append(accettabile)

# Modello 1 (regressione): prevede l'obiettivo, con la sua incertezza
kernel = (ConstantKernel(1.0) * Matern(length_scale=np.ones(7), length_scale_bounds=(1e-2, 1e2), nu=2.5)
          + WhiteKernel(1e-3, (1e-8, 1e-1)))
gp = GaussianProcessRegressor(kernel, normalize_y=True, n_restarts_optimizer=3, random_state=SEME)
# Modello 2 (classificazione): prevede la probabilità che il circuito rispetti i vincoli
classificatore = GaussianProcessClassifier(1.0 * Matern(length_scale=np.ones(7), nu=2.5))

# Ciclo dell'IA
for k in range(1, N_IA + 1):
    X = np.log10(CATALOGO[np.arange(7), np.array(posizioni)])   # i 7 componenti in log10

    migliore = -np.inf # inizializza il miglior risultatao a -infinito
    # cerca il circuito migliore fra le simulazioni accettabili fatte finora
    for valore, accettabile, circuito in zip(valori_obiettivo, accettabili, posizioni):
        if accettabile and valore > migliore:
            migliore = valore
            circuito_migliore = circuito

    # valori per il GP: i circuiti non accettabili non possono superare il migliore
    valori_per_gp = []
    for valore, accettabile in zip(valori_obiettivo, accettabili):
        if accettabile:
            valori_per_gp.append(valore)
        else:
            valori_per_gp.append(min(valore, migliore))

    gp.fit(X, valori_per_gp)
    classificatore.fit(X, accettabili)

    # Circuiti candidati: 20000 a caso + i "vicini" del migliore (un componente spostato di un valore commerciale)
    candidati = list(generatore_casuale.integers(0, 49, size=(20000, 7)))
    for j in range(7):
        for passo in (-1, 1):
            nuova_posizione = circuito_migliore[j] + passo   # valore commerciale precedente o successivo
            if 0 <= nuova_posizione <= 48:                   # solo se esiste nella lista
                vicino = list(circuito_migliore)             # copia del circuito record
                vicino[j] = nuova_posizione                  # cambia solo il componente j
                if vicino not in posizioni:                  # solo se mai simulato
                    candidati.append(vicino)
    candidati = np.array(candidati)
    Xc = np.log10(CATALOGO[np.arange(7), candidati])

    # Expected Improvement × probabilità di rispettare i vincoli: quanto ci si aspetta di migliorare
    media, sigma = gp.predict(Xc, return_std=True)
    z = (media - migliore) / sigma
    miglioramento_atteso = (media - migliore) * norm.cdf(z) + sigma * norm.pdf(z)
    probabilita = classificatore.predict_proba(Xc)        # due colonne: P(non accettabile), P(accettabile)
    p_vincoli = probabilita[:, 1]                         # solo la probabilità di essere accettabile
    wEI = miglioramento_atteso * p_vincoli                # EI pesato per la probabilità di ammissibilità
    numero_scelto = np.argmax(wEI)                        # posizione del wEI più alto
    scelto = candidati[numero_scelto]                     # il circuito da simulare

    # Simulazione vera con LTspice del circuito scelto
    modifiche = {}
    for j in range(7):
        posizione = scelto[j]
        modifiche[COMPONENTI[j]] = CATALOGO[j][posizione].item()   # es. modifiche["RB1"] = 1000
    try:
        risultati = prova(f"ia_{k}", modifiche)
    except Exception as e:   # simulazione fallita: si salta questo circuito
        print(f"IA {k}: simulazione non riuscita ({e}), saltata")
        continue
    riga = {"prova": f"IA {k}"} | modifiche | risultati
    scrittore.writerow([numero(v) for v in riga.values()] + ["IA"])
    file_ia.flush()   # salva subito su disco
    valore, accettabile = valuta(risultati)
    posizioni.append(list(scelto))
    valori_obiettivo.append(valore)
    accettabili.append(accettabile)
file_ia.close()
