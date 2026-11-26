# L'IA per il dimensionamento di circuiti elettronici analogici

Codici e dati della tesi di laurea triennale in Ingegneria Informatica
*"L'IA per il dimensionamento di circuiti elettronici analogici: riduzione del numero di simulazioni SPICE nel caso di un amplificatore BJT"*.

Il caso di studio è un amplificatore a emettitore comune con transistore 2N2222, simulato con LTspice.
Si dimensionano sette componenti (RB1, RB2, RC, RE, CB, CC, CE), scelti tra valori commerciali
(serie E24 per le resistenze, E12 per i condensatori), con due obiettivi:

1. guadagno massimo Av;
2. banda massima Bw con Av > 1;

sempre rispettando i vincoli VBE > 0,6 V, VCB > 1,6 V e Tj < 100 °C.

Sono confrontati tre metodi: campionamento casuale (Latin Hypercube, 1000 simulazioni),
ottimizzazione bayesiana (processo gaussiano + Expected Improvement) e un agente basato su LLM (Claude Code).

## Struttura

```
CodiciSimulazioni/
  simulazioni/
    amplificatore.net                  netlist LTspice del circuito
    esperimenti_ltspice.py             interfaccia Python-LTspice e dataset Latin Hypercube (1000 prove)
    ottimizzazione.py                  ottimizzazione bayesiana (GP + classificatore dei vincoli, EI pesato)
    risultati_esperimenti.csv          le 1000 prove del Latin Hypercube
    risultati_ottimizzazione_*_seme*.csv   risultati della BO (Av e Bw, semi da 1 a 5)
  dati_simulazioni/
    RisultatiEsperimenti.xlsx          analisi in Excel e fronte di Pareto
CodiciAgente/
  prompt_Av.md, prompt_Bw.md           istruzioni date all'agente
  simula.py, simula.cmd                strumento con cui l'agente simula un circuito
  agente_*_seme*.csv                   risultati dell'agente (Av e Bw, semi da 1 a 5)
```

I file CSV usano il formato Excel italiano (separatore `;`, virgola decimale).

## Requisiti

- Windows con LTspice installato
- Python 3.15 con: numpy 2.5.4, scipy 1.18.1, scikit-learn 1.9.1, PyLTSpice 6.0.1

L'ambiente Python va creato in `CodiciSimulazioni/.venv`:

```
cd CodiciSimulazioni
python -m venv .venv
.venv\Scripts\pip install numpy scipy scikit-learn PyLTSpice
```

## Come si eseguono

**Dataset Latin Hypercube** (da `CodiciSimulazioni/simulazioni`):

```
..\.venv\Scripts\python.exe esperimenti_ltspice.py
```

**Ottimizzazione bayesiana**: impostare `OBIETTIVO` ("Av" o "Bw") e `SEME` (da 1 a 5) in cima a
`ottimizzazione.py`, poi:

```
..\.venv\Scripts\python.exe ottimizzazione.py
```

**Agente**: aprire Claude Code nella cartella `CodiciAgente` e scrivere, per esempio,
`Segui le istruzioni di prompt_Av.md con SEME = 1`. L'agente crea il file con le 20 prove iniziali
(`.\simula.cmd Av 1`) e poi simula i circuiti che sceglie (`.\simula.cmd Av 1 RB1 RB2 RC RE CB CC CE`).
