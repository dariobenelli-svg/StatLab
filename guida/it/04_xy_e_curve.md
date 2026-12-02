# 📉 XY e curve: dose-risposta, cinetiche, taratura

Questa sezione serve quando misuri una risposta (Y) a diversi valori di un'altra variabile (X), per esempio la concentrazione di un farmaco, la dose, il tempo o la concentrazione di uno standard, e vuoi descrivere la relazione con una curva. Dalla curva ricavi i numeri che contano: EC50 o IC50, emivita, tempo di raddoppiamento, Km e Vmax, oppure la concentrazione di un campione incognito.

### Come disporre i dati

- **Prima colonna**: i valori di X.
- **Colonne successive**: i valori di Y. Le repliche della stessa serie stanno in colonne **adiacenti**, con lo stesso nome seguito da un numero.

| Concentrazione (nM) | Controllo 1 | Controllo 2 | Controllo 3 | Trattato 1 | Trattato 2 | Trattato 3 |
|---|---|---|---|---|---|---|
| 0.1 | 5.3 | 2.8 | −2.3 | 2.9 | 4.9 | −1.2 |
| 1 | 7.1 | 9.6 | 0.8 | 5.9 | 3.1 | 5.9 |
| … | … | … | … | … | … | … |

Nella scheda **🧮 Analisi**, il menu **Repliche per serie** dice a StatLab quante colonne adiacenti appartengono alla stessa serie. Qui sono 3: le prime tre colonne Y formano la serie «Controllo», le altre tre la serie «Trattato». StatLab prova a indovinarlo da solo, ma controlla sempre.

### Esempio 1: due curve dose-risposta

1. Premi **📋 Carica l'esempio**: concentrazioni da 0.1 a 1000 nM, due serie con tre repliche ciascuna.
2. In **🧮 Analisi**, il **Modello** predefinito è **Dose-risposta, pendenza variabile (4 parametri)**. Sotto il menu compare l'equazione.
3. In **I valori di X sono** lascia **Concentrazioni (le trasformo io in log₁₀)**: le curve dose-risposta si adattano sul logaritmo della concentrazione, ed è StatLab a fare la trasformazione. Se nella tua tabella X è già in log₁₀, scegli **Già in scala log₁₀**.

Per ogni serie compaiono due tabelle. La prima contiene i **parametri** della curva:

| Parametro | Significato |
|---|---|
| Bottom | Il livello minimo della curva (il plateau in basso) |
| Top | Il livello massimo (il plateau in alto) |
| LogEC50 | Il logaritmo della concentrazione che dà metà dell'effetto |
| HillSlope | La ripidità della curva; 1 è la pendenza «standard» |
| EC50 / IC50 | La concentrazione che dà metà dell'effetto: il numero da riportare |

Per il Controllo l'EC50 è 19.26 nM (IC 95% da 16.49 a 22.50), per il Trattato 141.4 nM (da 104.6 a 191.1). Si chiama EC50 per una stimolazione e IC50 per un'inibizione: il calcolo è lo stesso.

La seconda tabella riporta la **bontà dell'adattamento**: R² (vicino a 1 se la curva passa vicino ai punti), la somma dei quadrati, Sy.x (la dispersione dei punti attorno alla curva, nelle unità di Y), i gradi di libertà e i punti analizzati.

**Le curve sono diverse?** Con due o più serie StatLab confronta le curve con il **test F della somma extra dei quadrati**: verifica se una sola curva può descrivere tutti i dati. Qui P < 0.0001: le curve differiscono. Il riquadro **💡 Interpretazione dei dati** commenta anche la precisione dell'EC50: se il suo intervallo di confidenza copre molti ordini di grandezza, la stima è poco affidabile, e di solito mancano punti sul plateau superiore o inferiore.

Nella scheda **📈 Grafico**, **Punti** permette di mostrare **Media ± errore** oppure **Tutte le repliche**. **Asse X logaritmico** è già attivo per le curve dose-risposta.

### Esempio 2: retta di taratura (Bradford) e campioni incogniti

Hai misurato l'assorbanza di sei standard di albumina, in doppio, e vuoi la concentrazione di tre campioni. Copia e incolla questo blocco:

```text
BSA (µg/mL)	Assorbanza 1	Assorbanza 2
0	0.002	0.004
125	0.118	0.124
250	0.231	0.239
500	0.452	0.461
750	0.668	0.659
1000	0.881	0.893
```

1. In **🧮 Analisi**, **Repliche per serie** è 2: le due colonne di assorbanza sono la stessa serie, misurata in doppio.
2. Cambia il **Modello** in **Retta (regressione lineare)**. Il modello dose-risposta è quello predefinito: per una retta di taratura va cambiato.
3. La tabella dei parametri dà pendenza e intercetta; R² = 0.99954.
4. Apri **🔎 Interpola valori incogniti (curva standard)** e scrivi le assorbanze dei campioni, una per riga:

```text
0.350
0.512
0.950
```

StatLab calcola le concentrazioni: 387.0 e 571.5 µg/mL per i primi due campioni. Il terzo dà 1070 µg/mL, ma la colonna **Entro gli standard?** dice «no: estrapolato»: un'assorbanza di 0.950 è più alta di quella dello standard più concentrato. Fuori dal range degli standard la stima può essere molto imprecisa, perché nessuno ha verificato che la relazione resti lineare. La soluzione è diluire il campione e ripetere la misura.

Per i saggi che non sono lineari su tutto il range (ELISA, per esempio) usa come curva standard il modello dose-risposta a 4 parametri: l'interpolazione funziona allo stesso modo.

### Quale modello scegliere

| Modello | Quando usarlo | Parametri principali |
|---|---|---|
| Retta (regressione lineare) | Rette di taratura, relazioni lineari | Pendenza, intercetta |
| Dose-risposta, pendenza variabile (4 parametri) | Curve sigmoidi dose-risposta, ELISA | EC50/IC50, HillSlope, Top, Bottom |
| Dose-risposta, pendenza standard (Hill = ±1) | Come sopra, quando hai pochi punti e la pendenza attesa è standard | EC50/IC50, Top, Bottom |
| Decadimento esponenziale a una fase | Degradazione di una proteina o di un mRNA, decadimento di un segnale | K, emivita (ln2/K), plateau |
| Associazione esponenziale (da zero a plateau) | Legame che cresce fino a saturazione nel tempo | Plateau, K, tempo di dimezzamento |
| Crescita esponenziale | Crescita cellulare o batterica nella fase esponenziale | Y0, K, tempo di raddoppiamento |
| Michaelis-Menten | Cinetica enzimatica: velocità in funzione del substrato | Vmax, Km |

Un esempio tipico: per misurare l'emivita di una proteina dopo cicloesimide, X è il tempo dopo l'aggiunta e Y la quantità di proteina residua (spesso in percentuale del tempo zero); il modello è il **Decadimento esponenziale a una fase** e il numero da riportare è l'**emivita**.

### Errori comuni

- **Usare il modello sbagliato.** Il modello predefinito è dose-risposta: per una taratura lineare va cambiato in Retta.
- **Il controllo senza farmaco (X = 0) nelle curve dose-risposta.** Il logaritmo di zero non esiste: StatLab esclude quelle righe dal calcolo della curva e lo segnala. Il controllo resta comunque utile: per esempio per esprimere le risposte in percentuale del controllo prima di incollarle.
- **Pochi punti sui plateau.** Se le concentrazioni non arrivano a far vedere bene il minimo e il massimo, EC50 e HillSlope sono incerti: guarda l'ampiezza dei loro intervalli di confidenza.
- **Interpolare fuori dagli standard.** Guarda la colonna «Entro gli standard?».
