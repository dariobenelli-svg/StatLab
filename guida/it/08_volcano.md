# 🌋 Volcano plot: molti geni o proteine

Usa questa sezione quando confronti **due condizioni** su **centinaia o migliaia di variabili** insieme: geni in un esperimento di trascrittomica, proteine in proteomica, metaboliti. Il volcano plot mette in un unico grafico l'entità del cambiamento (asse X, log₂ fold change) e la sua evidenza statistica (asse Y, meno log₁₀ del P). In alto a destra e in alto a sinistra stanno le variabili che cambiano molto e in modo affidabile.

### Due modi di usarla

In **🧮 Analisi**, alla domanda **Cosa contiene la tabella?**, scegli:

- **Valori delle repliche dei due gruppi**: incolli i dati grezzi (una colonna per replica) e StatLab calcola fold change, P e P aggiustato per ogni riga.
- **Fold change e P già calcolati**: incolli l'output di un altro programma (DESeq2, limma, Perseus…) che contiene già log₂ fold change e P, e StatLab disegna il grafico.

### Come disporre i dati (repliche)

Una riga per gene o proteina; la prima colonna contiene i nomi, poi le repliche del controllo e quelle del trattato:

| Gene | Controllo 1 | Controllo 2 | Controllo 3 | Trattato 1 | Trattato 2 | Trattato 3 |
|---|---|---|---|---|---|---|
| G0001 | 808553 | 1039838 | 710666 | 2816384 | 2640697 | 2639110 |
| G0002 | 1138295 | 1129797 | 1042687 | 2527360 | 3277113 | 2965821 |
| … | … | … | … | … | … | … |

### Esempio

1. Premi **📋 Carica l'esempio**: 1500 geni, tre repliche per gruppo, intensità grezze.
2. In **🧮 Analisi** lascia **Valori delle repliche dei due gruppi**. Controlla:
   - **Colonna con i nomi**: Gene;
   - **Repliche del gruppo di riferimento (controllo)** e **Repliche del gruppo confrontato (trattato)**: StatLab divide le colonne a metà, ma controlla che siano giuste;
   - **I valori sono già in scala log₂**: lascialo spento per intensità grezze; accendilo se i tuoi dati sono già log₂ (per esempio molti output di proteomica);
   - **Test per ogni riga**: **t di Welch** (predefinito), **t di Student**, oppure **t appaiato** se ogni replica del trattato corrisponde a una replica del controllo (stessa coltura, stesso animale).
3. Imposta le soglie: **Soglia |log₂FC|** = 1 (cioè un raddoppio o un dimezzamento) e **Soglia P** = 0.05.
4. Lascia attivo **Usa il P aggiustato (FDR, consigliato)**.

StatLab riporta quanti geni sono **Aumentati** (38), **Diminuiti** (28) e **Analizzati** (1500). La tabella **Significativi** elenca i geni oltre le soglie, con log2FC, P, P aggiustato (BH) ed esito. **⬇️ Scarica i risultati in Excel** salva i significativi e la tabella completa.

### Perché il P aggiustato

Con 1500 test, anche se nessun gene cambiasse davvero, circa 75 avrebbero P < 0.05 per puro caso (il 5% di 1500). Il **P aggiustato con il metodo di Benjamini-Hochberg** controlla la **FDR** (false discovery rate): con una soglia di 0.05, tra i geni dichiarati significativi ci si aspetta circa il 5% di falsi positivi. Se togli la casella del P aggiustato, StatLab ti avverte proprio di questo.

### Il grafico

- **Etichetta i più significativi**: scrive il nome dei primi N geni (per P). Tutte le etichette richieste vengono mostrate; se si affollano, aumenta le dimensioni del grafico.
- **Etichetta anche questi nomi (separati da virgola)**: per segnalare i tuoi geni di interesse anche se non sono tra i più significativi.
- I colori di **Aumentati**, **Diminuiti** e **Non signif.** si possono cambiare.

### Errori comuni

- **Due sole repliche per gruppo.** Il t test per riga stima la variabilità da due valori: la lista dei significativi è poco affidabile. Servono almeno 3 repliche biologiche, meglio 4 o più. StatLab lo segnala.
- **Dati già in log₂ trattati come grezzi** (o viceversa): i fold change risultano assurdi. Controlla la casella «I valori sono già in scala log₂».
- **Valori zero o negativi**: non si possono trasformare in logaritmo e vengono esclusi.
- **Usare il P non aggiustato** per dichiarare una lista di geni significativi.
- Per l'RNA-seq a conteggi grezzi gli strumenti dedicati (DESeq2, edgeR) modellano meglio i dati: in quel caso incolla il loro output con l'opzione **Fold change e P già calcolati**.
