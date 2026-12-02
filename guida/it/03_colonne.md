# 🔢 Colonne: confrontare gruppi

È la sezione che userai più spesso: serve a confrontare due o più gruppi, per esempio un controllo e uno o più trattamenti, misurati con una sola variabile (densitometria di un western blot, espressione di un gene in qPCR, peso, conta cellulare, attività enzimatica).

### Come disporre i dati

Una colonna per gruppo, con il nome del gruppo in cima e i valori uno sotto l'altro.

| Controllo | Trattamento A | Trattamento B |
|---|---|---|
| 1.02 | 1.45 | 2.10 |
| 0.95 | 1.62 | 1.95 |
| 1.10 | 1.38 | 2.32 |

- I gruppi possono avere numerosità diverse: lascia vuote le celle mancanti.
- Per **dati appaiati** (ogni riga è lo stesso esperimento, animale o paziente) l'ordine delle righe conta: la prima riga di ogni colonna deve appartenere allo stesso esperimento, la seconda a un altro, e così via.

### Esempio 1: tre trattamenti e un controllo (ANOVA)

1. Nella scheda **📋 Dati** premi **📋 Carica l'esempio**.
2. Vai in **🧮 Analisi**. Le scelte predefinite sono **Gruppi indipendenti**, **Gaussiana (test parametrico)** e varianze **Uguali**. Con quattro gruppi, StatLab esegue l'**ANOVA ordinaria a una via**.
3. Leggi il risultato: P < 0.0001 (\*\*\*\*), quindi almeno un gruppo differisce dagli altri.
4. Nel menu **Confronti multipli (post hoc)** è selezionato **Tukey (tutti contro tutti)**: la tabella «Confronti multipli» elenca tutte le sei coppie di gruppi.

Ora prova a cambiare il post hoc in **Dunnett (ognuno contro il controllo)** e scegli **Controllo** nel menu **Gruppo di controllo**. I confronti diventano tre, ogni trattamento contro il controllo. Guarda Trattamento C contro Controllo: con Tukey P = 0.114, con Dunnett P = 0.070. Dunnett fa meno confronti e quindi è più potente; va scelto quando ti interessano solo i confronti con il controllo, e la scelta va fatta prima di vedere i dati.

**Come leggere l'interpretazione.** Per ogni confronto trovi una frase come questa:

> **Trattamento A vs Controllo**: Trattamento A è più alto di 0.5470 (IC 95% da 0.3328 a 0.7612; P < 0.0001 corretto per i confronti multipli). Dimensione dell'effetto: g di Hedges = 4.753 (grande).

- **0.5470** è la differenza tra le medie, nelle unità dei tuoi dati.
- **IC 95% da 0.3328 a 0.7612** è l'intervallo di confidenza: la differenza vera è plausibilmente compresa lì dentro. Se l'intervallo non comprende lo zero, la differenza è significativa.
- **g di Hedges** misura quanto è grande la differenza rispetto alla variabilità dei dati (capitolo «Glossario»).

**Le tabelle.** «Tabella ANOVA» riporta le somme dei quadrati, i gradi di libertà, F e P: sono i numeri da citare nei metodi, per esempio «F (3, 19) = 101.9, P < 0.0001». «Statistica descrittiva» (anche nel riquadro apribile **📊 Statistica descrittiva e verifica della normalità**) riporta per ogni gruppo N, media, deviazione standard, errore standard, mediana e il test di normalità.

### Esempio 2: due gruppi (test t)

Copia questo blocco e incollalo come spiegato in «Primi passi» (riquadro di incolla, poi **Usa i dati incollati**):

```text
Controllo	Trattato
12.1	15.3
10.8	14.1
13.5	16.8
11.2	13.9
12.9	15.7
11.7	16.2
```

Con due gruppi indipendenti e dati gaussiani, StatLab esegue il **Test t di Student per dati non appaiati**. Risultato: P = 0.0004. L'interpretazione dice che il Trattato è più alto di 3.300, con intervallo di confidenza da 1.900 a 4.700.

Se i due gruppi hanno variabilità molto diverse, scegli **Varianze: Diverse (correzione di Welch)**. Molti statistici consigliano di usare Welch sempre: perde pochissimo quando le varianze sono uguali.

### Esempio 3: dati appaiati (perché il disegno conta)

Hai fatto quattro esperimenti in giorni diversi. In ognuno hai misurato un campione di controllo e uno trattato in parallelo:

```text
Controllo	Trattato
100	130
85	108
120	150
95	118
```

1. Incolla i dati e vai in **🧮 Analisi**.
2. Con **Gruppi indipendenti** il test t dà P = 0.063: non significativo.
3. Ora scegli **Dati appaiati o misure ripetute**: il test t appaiato dà P = 0.0010.

Che cosa è successo? Il livello di base cambia molto da un esperimento all'altro (da 85 a 120), ma in ogni esperimento il trattato è più alto del suo controllo di circa 25 unità. Il test per gruppi indipendenti vede soprattutto la grande variabilità tra esperimenti; il test appaiato guarda le differenze dentro ciascun esperimento, che sono molto regolari.

Nel grafico, in **Altre opzioni**, la casella **Collega i punti appaiati** unisce con una linea i valori dello stesso esperimento. Così il lettore vede subito l'effetto.

Ricorda: scegli appaiato se **l'esperimento è stato fatto così**, non perché dà un P più piccolo.

### Esempio 4: percentuale del controllo e valore teorico

Spesso i dati si presentano come percentuale del controllo (o fold change). Con gli stessi dati dell'esempio 3:

1. Nella scheda **📋 Dati**, sotto la tabella, trovi **Normalizzazione**. In **Trasforma i dati** scegli **Percentuale del controllo**.
2. In **Gruppo di controllo** scegli Controllo.
3. In **Riferimento** scegli **Riga per riga (ogni esperimento sul proprio controllo)**.
4. Apri **Vedi i dati normalizzati**: il controllo vale 100 in ogni riga; il trattato vale 130, 127.1, 125 e 124.2.

Ora il controllo vale sempre 100: non ha variabilità e non può essere confrontato come un gruppo qualsiasi. StatLab lo segnala. La domanda corretta diventa: il trattato è diverso da 100?

5. In **🧮 Analisi** scegli **Confronto con un valore teorico**. Il **Valore teorico** è già impostato a 100.
6. Risultato: «Test t a un campione contro 100.0». Il trattato è più alto di 26.57 punti percentuali (IC 95% da 22.46 a 30.68; P = 0.0003). Il controllo, costante, è escluso automaticamente.

Le altre normalizzazioni disponibili:

- **Fold change rispetto al controllo**: il controllo vale 1; il valore teorico diventa 1.
- **log2 fold change rispetto al controllo**: il controllo vale 0; un raddoppio vale 1, un dimezzamento vale meno 1. Spesso rende gaussiani i fold change, che sono asimmetrici.
- **log10 dei valori**: per misure che variano su molti ordini di grandezza.
- **Sulla media del gruppo di controllo** (invece di riga per riga): divide tutto per la media del controllo; in questo caso il controllo conserva la sua variabilità e i gruppi si confrontano normalmente.

### Il grafico

Nella scheda **📈 Grafico**:

- **Tipo di grafico**: **Barre + punti** (il più usato), **Punti singoli (scatter dot plot)**, **Box plot**, **Violino**, **Barre**. Molte riviste oggi chiedono di mostrare i singoli punti: preferisci Barre + punti o Punti singoli.
- **Barre di errore**: **DS** (deviazione standard, descrive la dispersione dei dati), **ES (SEM)** (errore standard, descrive la precisione della media), **IC 95%**. Scrivi sempre nella didascalia quale hai usato.
- **Mostra le significatività sul grafico**: aggiunge le linee con gli asterischi dei confronti multipli. **Solo i confronti significativi** evita di affollare il grafico con i «ns».
- **Tavolozza colori**: la predefinita, Okabe-Ito, è leggibile anche da chi non distingue i colori. In **🎨 Colori dei singoli gruppi** puoi cambiare il colore di ogni gruppo.
- **Larghezza (cm)**, **Altezza (cm)**, **Dimensione testo**: le misure reali della figura.
- **Carattere**: Arial, Helvetica, Calibri, Verdana, Times New Roman o Georgia; con **Altro carattere installato…** puoi scrivere il nome di qualsiasi carattere presente sul computer. Scegli quello del testo dell'articolo o quello richiesto dalla rivista: vale per tutti i testi del grafico, compresi pedici e apici. Se il carattere non è installato, StatLab lo dice e usa un carattere equivalente. Il carattere resta scritto nei file SVG e PDF, così il testo rimane modificabile con lo stesso carattere.
- In **Altre opzioni**: asse Y logaritmico, rotazione delle etichette, dimensione dei punti, limiti dell'asse Y.

Sotto il grafico scegli il formato da scaricare:

- **PNG 300 dpi**: per presentazioni e documenti.
- **TIFF 600 dpi**: il formato richiesto più spesso dalle riviste al momento dell'invio.
- **SVG (modificabile)** e **PDF (vettoriale)**: il testo resta modificabile in Illustrator o Inkscape.

**➕ Aggiungi alla figura** copia il grafico nella sezione 🖼️ Figura (capitolo «Figura»).

### Errori comuni

- **Contare i pozzetti come repliche.** Tre pozzetti dello stesso esperimento sono repliche tecniche: vanno mediati e contano come un solo valore. n è il numero di esperimenti indipendenti. Se hai molte cellule per esperimento, usa la sezione 🧫 SuperPlot.
- **n = 2 per gruppo.** Con due valori non si può stimare la variabilità in modo affidabile; StatLab lo segnala.
- **Confrontare il controllo normalizzato riga per riga come se fosse un gruppo.** Usa il confronto con il valore teorico (esempio 4).
- **Scegliere il test dopo aver visto il P.** Il disegno (appaiato o no, quali confronti) si decide prima.
