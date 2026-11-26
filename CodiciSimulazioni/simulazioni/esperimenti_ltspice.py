
import csv
from pathlib import Path
import numpy as np
from scipy.stats import qmc
from PyLTSpice import SimRunner, SpiceEditor, RawRead, LTspice

# percorsi
CARTELLA = Path(__file__).parent
NETLIST = CARTELLA / "amplificatore.net"
USCITA = CARTELLA / "risultati"
FILE_RISULTATI = CARTELLA / "risultati_esperimenti.csv"   # storico di tutte le prove, si apre con Excel
RL = 500   

# valori commerciali disponibili: resistori serie E24 (100 Ω - 10 kΩ), condensatori serie E12 (10 nF - 100 µF)
RESISTENZE = [100, 110, 120, 130, 150, 160, 180, 200, 220, 240, 270, 300,
              330, 360, 390, 430, 470, 510, 560, 620, 680, 750, 820, 910,
              1000, 1100, 1200, 1300, 1500, 1600, 1800, 2000, 2200, 2400, 2700, 3000,
              3300, 3600, 3900, 4300, 4700, 5100, 5600, 6200, 6800, 7500, 8200, 9100,
              10000]
CAPACITA = [10e-9, 12e-9, 15e-9, 18e-9, 22e-9, 27e-9, 33e-9, 39e-9, 47e-9, 56e-9, 68e-9, 82e-9,
            100e-9, 120e-9, 150e-9, 180e-9, 220e-9, 270e-9, 330e-9, 390e-9, 470e-9, 560e-9, 680e-9, 820e-9,
            1e-6, 1.2e-6, 1.5e-6, 1.8e-6, 2.2e-6, 2.7e-6, 3.3e-6, 3.9e-6, 4.7e-6, 5.6e-6, 6.8e-6, 8.2e-6,
            10e-6, 12e-6, 15e-6, 18e-6, 22e-6, 27e-6, 33e-6, 39e-6, 47e-6, 56e-6, 68e-6, 82e-6,
            100e-6]

# --- Dataset ---
N_PROVE = 1000
SEME = 1   # stesso seme = stesse prove: il dataset è ripetibile

def valore(lista, u):
   """Numero tra 0 e 1 → valore commerciale: 0 → il primo della lista, 0,99 → l'ultimo."""
   return lista[int(u * len(lista))]

campioni = qmc.LatinHypercube(d=7, rng=SEME).random(N_PROVE)   # 1000 righe × 7 colonne, numeri tra 0 e 1
PROVE = {}
for i, u in enumerate(campioni):   # u = i 7 numeri della prova i
   PROVE[i] = {"RB1": valore(RESISTENZE, u[0]), "RB2": valore(RESISTENZE, u[1]),
               "RC": valore(RESISTENZE, u[2]), "RE": valore(RESISTENZE, u[3]),
               "CB": valore(CAPACITA, u[4]), "CC": valore(CAPACITA, u[5]), "CE": valore(CAPACITA, u[6])}


def simula(netlist, nome_file):
   """ Lancia una simulazione e restituisce i risultati letti dal file .raw """
   # indica info per la simulazione
   runner = SimRunner(simulator=LTspice, output_folder=str(USCITA))
   # lancia la simulazione
   raw, log = runner.run_now(netlist, run_filename=nome_file)
   return RawRead(str(raw))

def traccia(raw, nome):
   return raw.get_trace(nome).get_wave()
    # get_trace(nome) permette di scegliere una grandezza fra tutte quelle salvate nel raw
    # get_wave() prende tutti i valori di quella grandezza e li mette in un array

def analisi_ac(raw):
   """ Analisi in frequenza: Av, fL e fH a -3 dB """
   f = np.abs(traccia(raw, "frequency"))
   av = np.abs(traccia(raw, "V(out)") / traccia(raw, "V(in)"))
   av_max = av.max()
   banda = f[av >= av_max / np.sqrt(2)]   # le frequenze in cui il guadagno è sopra i -3 dB
   if banda[0] == f[0] or banda[-1] == f[-1]:
       print("Attenzione: allarga la direttiva .ac")
   return {
       "Av [V/V]": av_max,
       "Av [dB]": 20 * np.log10(av_max),
       # Hz → kHz: divido per 1000
       "fL [kHz]": banda[0] / 1e3,    # la prima frequenza dentro la banda
        # Hz → MHz: divido per 1 000 000
       "fH [MHz]": banda[-1] / 1e6,   # l'ultima frequenza dentro la banda
   }

def prova(nome, modifiche):
   """Applica le modifiche al circuito di partenza, simula e analizza."""
   netlist = SpiceEditor(str(NETLIST)) # modifica i file .net
   netlist.set_parameters(**modifiche)   # mette i valori della prova nei .param della netlist (RB1=..., RB2=..., ...)
   raw = simula(netlist, f"{nome}.net")
   risultati = analisi_ac(raw)
   # Punto di lavoro (.op.raw): un solo valore per ogni grandezza
   op = RawRead(str(USCITA / f"{nome}.op.raw"))
   def punto(grandezza):
       return traccia(op, grandezza)[0]

   vb, vc, ve = punto("V(b)"), punto("V(c)"), punto("V(e)")
   vce, vbe, vcb = vc - ve, vb - ve, vc - vb
   ic = punto("Ic(Q1)")
   ptot = -punto("I(Vcc)") * punto("V(vcc)")   # potenza presa da VCC (in SPICE la corrente di un generatore che eroga è negativa)
   # Massima ampiezza d'uscita: prima di saturare (Vce,sat ≈ 0,2 V) o di interdire (Ic·(RC‖RL))
   rc_parallelo_rl = modifiche["RC"] * RL / (modifiche["RC"] + RL)
   vout_max = max(0, min(vce - 0.2, ic * rc_parallelo_rl))

   risultati |= { "Vce [V]": vce,  "Vbe [V]": vbe,   "Vcb [V]": vcb,   "Ic [mA]": ic * 1e3,
                    "Ptot [mW]": ptot * 1e3,     "Vout max [V]": vout_max,  
                    "Rendimento max [%]": vout_max**2 / (2 * RL) / ptot * 100,   # Pout/Ptot, con Pout = Vout^2/2RL
                     "Tj [°C]": 30 + ic * vce * 300,   # ambiente + ic * vce * R_th
   }
   # Zona di lavoro: attiva diretta
   if vbe < 0.5:
       risultati["zona"] = "interdizione"
   elif vc <= vb:
       risultati["zona"] = "saturazione"
   else:
       risultati["zona"] = "attiva"
   # Vincoli: polarizzazione, zona attiva con margine, temperatura
   ok = vbe > 0.6 and vcb > 1.6 and risultati["Tj [°C]"] < 100
   risultati["ammissibile"] = "sì" if ok else "no"
   for f in USCITA.glob(f"{nome}.*"):   # simulazione riuscita: i dati sono nel CSV, cancello i suoi file
       f.unlink()
   return risultati

def numero(v):
   """Formato Excel italiano: 4 cifre significative e virgola decimale (i testi restano come sono)."""
   return v if isinstance(v, str) else f"{v:.4g}".replace(".", ",")

def main():
   """Simula tutte le prove e scrive una riga per prova in risultati.csv """
   nuovo = not FILE_RISULTATI.exists()   # file nuovo
   with open(FILE_RISULTATI, "a", newline="", encoding="utf-8-sig") as f:
       w = csv.writer(f, delimiter=";")
       for nome, modifiche in PROVE.items():
           try:
               risultati = prova(nome, modifiche)
           except Exception as e:   # una simulazione non riuscita non deve fermare tutto il dataset
               print(f"Prova {nome}: simulazione non riuscita ({e})")
               continue
           riga = {"prova": nome} | modifiche | risultati   # tutte le colonne della riga, in ordine
           if nuovo:
               w.writerow(riga.keys())   # intestazione: i nomi delle colonne
               nuovo = False
           w.writerow([numero(v) for v in riga.values()])
           f.flush()   # salva su disco
           if (nome + 1) % 50 == 0:
               print(f"{nome + 1}/{N_PROVE} prove fatte")
   print(f"\nRisultati aggiunti a {FILE_RISULTATI}")

if __name__ == "__main__":
   main()