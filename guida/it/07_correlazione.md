# 🔗 Correlazione: due misure sugli stessi campioni

Usa questa sezione quando hai misurato **due variabili diverse sugli stessi campioni** e vuoi sapere se vanno insieme. Esempi: livello di mRNA e livello della proteina corrispondente negli stessi campioni; peso corporeo e glicemia negli stessi animali; espressione di due geni nelle stesse biopsie.

### Come disporre i dati

Due colonne, una riga per campione:

| mRNA (u.a.) | Proteina (u.a.) |
|---|---|
| 3.90 | 3.41 |
| 1.66 | 1.66 |
| 1.89 | 1.47 |
| … | … |

### Esempio

1. Premi **📋 Carica l'esempio**: 16 campioni, due misure ciascuno, chiamate «Misura X» e «Misura Y» (sono i numeri della tabella qui sopra).
2. In **🧮 Analisi** controlla **Variabile X** e **Variabile Y**.

La tabella riporta due coefficienti:

- **r di Pearson = 0.9378** (IC 95% da 0.8260 a 0.9786): misura quanto i punti si dispongono lungo una **retta**. Presuppone dati circa gaussiani.
- **ρ di Spearman = 0.9367**: usa i ranghi invece dei valori e misura se le due variabili crescono (o calano) insieme, anche non in linea retta. È più adatto se la relazione è curva o se ci sono valori anomali. Con pochi campioni (fino a 9) StatLab calcola il P esatto; la riga **Calcolo di P (Spearman)** dice quale metodo è stato usato.

Il valore va da meno 1 (una sale quando l'altra scende) a più 1 (salgono insieme); 0 significa nessuna relazione. **R² = 0.8794** dice che la retta spiega circa l'88% della variabilità di Y. Le righe **Retta: pendenza** e **Retta: intercetta** descrivono la retta di regressione.

L'**intervallo di confidenza di r** è importante quanto il P: con pochi campioni anche un r alto può avere un intervallo molto largo. Qui va da 0.83 a 0.98, quindi la relazione è almeno moderata.

### Il grafico

Nella scheda **📈 Grafico**:

- **Retta di regressione con banda di confidenza al 95%**: la banda mostra dove passa plausibilmente la retta vera.
- **Scritta sul grafico**: **r di Pearson e P**, **ρ di Spearman e P** oppure **Nessuna**.
- **Colore dei punti**, titoli degli assi e dimensioni come nelle altre sezioni.

### Correlazione o regressione?

La correlazione chiede **se** due misure vanno insieme, e le tratta allo stesso modo: scambiare X e Y non cambia r. Se invece una variabile è quella che **controlli** tu (la dose, il tempo, la concentrazione di uno standard) e vuoi prevedere l'altra, usa la sezione **📉 XY e curve**.

### Errori comuni

- **Correlazione non è causalità.** Due misure possono andare insieme perché dipendono entrambe da una terza variabile.
- **Mescolare misure di soggetti diversi.** Ogni riga deve contenere due misure dello **stesso** campione.
- **Un solo punto anomalo** può creare o distruggere una correlazione di Pearson: guarda sempre il grafico, e in caso di dubbio confronta con Spearman.
- **Misure ripetute sullo stesso soggetto.** Se lo stesso animale compare in più righe, le righe non sono indipendenti e il P non è affidabile.
