# 📖 Glossario

Le parole che compaiono nei risultati, spiegate senza formule.

**P (valore di P).** La probabilità di osservare una differenza grande almeno quanto quella trovata, **se in realtà non ci fosse alcuna differenza**. Un P piccolo dice che i dati sono poco compatibili con l'assenza di effetto. Non dice quanto è grande l'effetto, né che l'effetto è importante.

**Significatività e asterischi.** Per convenzione, P < 0.05 si dice «statisticamente significativo». StatLab usa gli asterischi come Prism: ns P ≥ 0.05; \* P < 0.05; \*\* P < 0.01; \*\*\* P < 0.001; \*\*\*\* P < 0.0001.

**Non significativo non vuol dire «nessuna differenza».** Spesso vuol dire che i dati non bastano per dirlo. StatLab lo ricorda nell'interpretazione e riporta l'intervallo di confidenza, che dice quali differenze sono ancora compatibili con i dati.

**Intervallo di confidenza al 95% (IC 95%).** L'intervallo di valori entro cui si trova plausibilmente il valore vero (di una differenza, di un EC50, di una correlazione). È spesso più informativo del P: un intervallo stretto indica una stima precisa; un intervallo che comprende lo zero (o 1, per i rapporti) indica che il risultato non è significativo.

**Dimensione dell'effetto.** Quanto è grande una differenza, indipendentemente dal numero di campioni. StatLab ne usa diverse:

- **g di Hedges**: la differenza tra due medie divisa per la deviazione standard. Valori indicativi: 0.2 piccolo, 0.5 medio, 0.8 grande.
- **d_z**: lo stesso concetto per dati appaiati, calcolato sulle differenze.
- **η² (eta quadro)**: la quota della variabilità totale spiegata dai gruppi.
- **r rank-biserial**: per i test non parametrici; va da meno 1 a più 1.

Le soglie piccolo, medio e grande sono convenzionali: conta di più che cosa significa la differenza dal punto di vista biologico.

**DS, ES (SEM) e IC 95% nelle barre di errore.**

- **DS (deviazione standard)**: quanto variano i singoli valori. Descrive i dati.
- **ES o SEM (errore standard della media)**: quanto è precisa la stima della media. Diminuisce aumentando n.
- **IC 95%**: l'intervallo di confidenza della media.

Scrivi sempre nella didascalia quale hai usato. Molte riviste preferiscono DS o IC 95% al SEM.

**n, repliche biologiche e tecniche.** n è il numero di **repliche biologiche indipendenti**: esperimenti fatti in giorni diversi con colture diverse, animali, pazienti. Le **repliche tecniche** (pozzetti dello stesso campione, letture ripetute, cellule dello stesso esperimento) vanno mediate prima dell'analisi oppure trattate come nella sezione 🧫 SuperPlot.

**Test parametrico e non parametrico.** I test parametrici (t, ANOVA) usano i valori e presuppongono una distribuzione circa gaussiana. I non parametrici (Mann-Whitney, Wilcoxon, Kruskal-Wallis, Friedman) usano i ranghi, cioè l'ordine dei valori, e non fanno quell'ipotesi; con pochi dati sono meno potenti.

**Distribuzione gaussiana (normale).** La distribuzione a campana, simmetrica intorno alla media. Il test di **Shapiro-Wilk** verifica se i dati se ne allontanano; con pochi valori ha poca potenza.

**Dati appaiati.** Valori legati a coppie o a gruppi: stesso soggetto, stesso esperimento, prima e dopo. Vedi il capitolo «Come scegliere il test».

**Confronti multipli (post hoc) e P corretto.** Facendo molti confronti, aumenta la probabilità di trovarne almeno uno significativo per caso. I metodi di correzione (Tukey, Dunnett, Šidák, Holm-Šidák, Bonferroni, Dunn) ne tengono conto: il **P corretto** è già aggiustato per il numero di confronti.

**Varianze uguali o diverse.** Il test t classico e l'ANOVA presuppongono che i gruppi abbiano una variabilità simile. Se non è così, la **correzione di Welch** (e il post hoc di **Games-Howell**) è più affidabile.

**Sfericità e correzione di Geisser-Greenhouse.** Nelle misure ripetute, l'ANOVA presuppone che le differenze tra tutte le coppie di condizioni abbiano la stessa variabilità. La correzione di Geisser-Greenhouse corregge il test quando questa ipotesi non regge: lasciala attiva.

**Confronti pianificati.** Pochi confronti scelti in base all'ipotesi **prima** di vedere i risultati. La correzione per i confronti multipli (per esempio quella di **Holm**, che ordina i P dal più piccolo e applica una soglia via via meno severa) riguarda solo questi confronti, quindi la potenza è maggiore che confrontando tutto con tutto.

**Differenza tra due effetti.** Il test che chiede se l'effetto di una condizione cambia tra due livelli dell'altro fattore (per esempio se l'effetto di un gene è diverso con e senza farmaco). Un confronto significativo e uno non significativo non bastano a dirlo.

**Media geometrica.** La media calcolata sui logaritmi e riportata nella scala originale. È la media giusta per i rapporti e i fold change: un raddoppio e un dimezzamento si compensano.

**Grafico a foresta.** Un grafico con una riga per confronto: la stima (differenza o rapporto) con il suo intervallo di confidenza e una linea verticale di nessun effetto (0, oppure 1 per i rapporti). Un intervallo che non tocca la linea indica un confronto significativo.

**Interazione.** In un disegno con due fattori, c'è interazione quando l'effetto di un fattore dipende dal livello dell'altro (per esempio, il trattamento funziona nel WT ma non nel KO).

**Fold change e log₂ fold change.** Il fold change è il rapporto trattato/controllo: 2 significa il doppio, 0.5 la metà. Il log₂ fold change rende simmetrici aumenti e diminuzioni: un raddoppio vale 1, un dimezzamento vale meno 1, nessun cambiamento vale 0.

**FDR (false discovery rate).** Nelle analisi di molte variabili insieme (volcano plot), la quota attesa di falsi positivi tra i risultati dichiarati significativi. Il **P aggiustato di Benjamini-Hochberg** la controlla.

**EC50 / IC50.** La concentrazione che produce metà dell'effetto massimo (EC50) o metà dell'inibizione (IC50).

**Emivita e tempo di raddoppiamento.** Il tempo in cui una quantità che decade si dimezza, o una quantità che cresce raddoppia.

**Censurato.** Nell'analisi di sopravvivenza, un soggetto per cui l'evento non è stato osservato fino alla fine del suo periodo di osservazione.

**Hazard ratio.** Il rapporto tra i rischi istantanei dell'evento in due gruppi: 2 significa rischio doppio, 0.5 rischio dimezzato.

**Pseudoreplicazione.** Trattare come indipendenti misure che non lo sono (per esempio le cellule di uno stesso esperimento). Gonfia artificialmente la significatività.
