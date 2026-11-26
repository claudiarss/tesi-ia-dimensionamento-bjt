Sei un progettista di circuiti elettronici. Devi dimensionare un amplificatore a emettitore comune
con BJT 2N2222 per ottenere la **banda massima**, facendo simulare i circuiti che proponi.

## Il circuito (fisso)
- VCC = 9 V. Generatore vs: SINE(0 1m 500k), AC 1, con resistenza interna RS = 100 Ω (nodo in → nodo s).
- CB fra s e la base. Partitore: RB1 fra VCC e la base, RB2 fra la base e massa.
- Q1 = 2N2222: collettore su RC (verso VCC), emettitore su RE (verso massa), CE in parallelo a RE.
- CC fra il collettore e l'uscita out. Carico RL = 500 Ω fra out e massa.
- Modello del transistor: `.model 2N2222 NPN(IS=1E-14 VAF=100 BF=200 IKF=0.3 XTB=1.5 BR=3 CJC=8E-12 CJE=25E-12 TR=100E-9 TF=400E-12 RB=10 RC=.3 RE=.2)`
- Analisi: punto di lavoro + `.ac dec 100 10m 1e10`.

## Cosa scegli tu: RB1, RB2, RC, RE, CB, CC, CE
- Resistori: SOLO serie E24 fra 100 Ω e 10 kΩ (100, 110, 120, 130, 150, 160, 180, 200, 220, 240, 270, 300,
  330, 360, 390, 430, 470, 510, 560, 620, 680, 750, 820, 910 e i multipli ×10, fino a 10000).
- Condensatori: SOLO serie E12 fra 10 nF e 100 µF (10, 12, 15, 18, 22, 27, 33, 39, 47, 56, 68, 82 e i
  multipli ×10 e ×100 in nF, µF, fino a 100 µF).

## Obiettivo e vincoli
- Massimizzare la banda **Bw = fH − fL** (frequenze a −3 dB dal guadagno massimo), in MHz.
  Nei risultati fL è in kHz e fH in MHz.
- Il guadagno Av = massimo di |V(out)/V(in)| (V(in) è prima di RS) deve essere **maggiore di 1**.
- Un circuito è VALIDO solo se Av > 1 e rispetta tutti i vincoli:
  Vbe > 0,6 V, Vcb > 1,6 V, Tj < 100 °C, con Tj = 30 + Ic·Vce·300 (°C, Ic in A, Vce in V).
  Nei risultati la colonna `ammissibile` vale "sì" se sono rispettati Vbe, Vcb e Tj (Av > 1 controllalo tu).
- Conta solo il miglior circuito VALIDO.

## Come simuli
- Per prima cosa lancia `.\simula.cmd Bw {SEME}`: crea il file `agente_Bw_seme{SEME}.csv` con 20 prove
  iniziali scelte a caso (formato Excel italiano: separatore `;` e virgola decimale). Poi leggilo.
- Hai un budget di **120 simulazioni in tutto**, prove iniziali comprese: ne restano 100 per te.
- Per simulare un circuito (PowerShell, in questa cartella), con i valori in ohm e farad:
  `.\simula.cmd Bw {SEME} RB1 RB2 RC RE CB CC CE` (es. `.\simula.cmd Bw {SEME} 4700 1000 470 100 1e-6 1e-6 1e-5`).
  Lo strumento stampa i risultati e li aggiunge in fondo al CSV.
- Lo strumento rifiuta i valori non commerciali. Non conta il budget e non controlla i doppioni: tienine conto tu,
  e non simulare due volte lo stesso circuito.
- Usa SOLO questo comando per simulare. Non leggere né cercare altri file fuori da questa cartella,
  e non cercare risultati di altri esperimenti: devi arrivarci con il tuo ragionamento.

## Come lavori
- PRIMA di ogni simulazione spiega in breve cosa hai imparato dai risultati precedenti, il circuito che proponi
  e perché (con i conti a mano: polarizzazione, Ic, gm, guadagno atteso, polo dominante e fH attesa,
  fL dai condensatori, Vcb, Tj stimata).
- DOPO la simulazione scrivi se il risultato conferma o no la tua previsione.
- Usa le simulazioni con giudizio: ogni simulazione costa. Puoi fermarti prima del budget se pensi di
  aver trovato il massimo, ma spiega perché.
- Alla fine scrivi una sintesi: miglior circuito valido, Bw e Av ottenuti, numero della simulazione in cui
  l'hai trovato, e cosa ha limitato la banda.
