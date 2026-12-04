# 🧩 Raggruppate: due fattori insieme

Usa questa sezione quando i gruppi sono definiti da **due fattori** contemporaneamente. Esempi:

- genotipo (WT, KO) e tempo (0 h, 24 h, 48 h);
- trattamento (veicolo, farmaco) e linea cellulare (A, B, C);
- dieta (standard, grassa) e sesso (maschi, femmine).

L'analisi è l'**ANOVA a due vie**. Risponde a tre domande: il primo fattore ha un effetto? Il secondo fattore ha un effetto? E soprattutto: **l'effetto di un fattore cambia a seconda dell'altro** (interazione)? Per esempio: il KO risponde al tempo in modo diverso dal WT?

### Come disporre i dati

In **📋 Dati** scegli prima il **Formato della tabella**.

**Stile Prism** (il più comodo): la prima colonna contiene i livelli del primo fattore, uno per riga; le colonne successive contengono i gruppi del secondo fattore, ciascuno con le sue repliche in colonne adiacenti.

| Tempo | WT 1 | WT 2 | WT 3 | WT 4 | KO 1 | KO 2 | KO 3 | KO 4 |
|---|---|---|---|---|---|---|---|---|
| 0 h | 1.032 | 0.955 | 0.778 | 1.057 | 0.972 | 0.849 | 0.893 | 1.053 |
| 24 h | 2.031 | 1.898 | 1.682 | 2.063 | 1.542 | 1.379 | 1.254 | 1.655 |
| 48 h | 2.923 | 3.016 | 2.833 | 3.048 | 1.894 | 1.936 | 1.842 | 1.958 |

Sotto la tabella imposta:

- **Repliche per gruppo**: quante colonne adiacenti appartengono allo stesso gruppo (qui 4);
- **Nome del secondo fattore (le colonne)**: il nome predefinito è «Gruppo»; puoi scrivere per esempio «Genotipo»;
- **Nome della variabile misurata**: il predefinito è «Valore»; puoi scrivere per esempio «Espressione relativa».

Il nome del primo fattore è il titolo della prima colonna (qui «Tempo»). StatLab conferma ciò che ha capito: «Gruppi riconosciuti (Gruppo): WT, KO, con 4 repliche ciascuno; livelli di Tempo: 0 h, 24 h, 48 h». Controlla sempre questa riga. Negli esempi che seguono il secondo fattore ha il nome predefinito, «Gruppo».

**Formato lungo**: una riga per ogni singola misura, con una colonna per ciascun fattore e una per il valore. È il formato che esce da molti strumenti e database. Per le misure ripetute aggiungi una colonna che identifica il soggetto o l'esperimento.

| Esperimento | Tempo | Genotipo | Valore |
|---|---|---|---|
| Esp 1 | 0 h | WT | 1.032 |
| Esp 1 | 0 h | KO | 0.972 |
| Esp 1 | 24 h | WT | 2.031 |
| … | … | … | … |

In questo formato, in **🧮 Analisi**, indichi quale colonna è il **Fattore A (asse X)**, quale il **Fattore B (colori)**, quale il **Valore misurato** e, con le misure ripetute, quale il **Soggetto / esperimento**.

### Il disegno sperimentale

In **🧮 Analisi** il primo menu è il **Disegno sperimentale**. Ci sono tre possibilità, ed è importante scegliere quella giusta:

1. **Tutte le misure indipendenti**: ogni valore viene da un soggetto o campione diverso. Esempio: 24 topi diversi, 4 per ciascuna combinazione di genotipo e tempo, sacrificati al tempo indicato.
2. **Misure ripetute su un fattore (es. gli stessi animali nel tempo)**: ogni soggetto è misurato a tutti i livelli di un fattore, ma appartiene a un solo livello dell'altro. Esempio: 4 topi WT e 4 KO, ciascuno pesato a 0, 24 e 48 ore. Il tempo è ripetuto, il genotipo no. StatLab chiede quale dei due fattori è ripetuto.
3. **Misure ripetute su entrambi i fattori (es. ogni esperimento ha tutte le condizioni)**: ogni esperimento contiene tutte le combinazioni. Esempio: in ogni esperimento hai coltivato in parallelo cellule WT e KO e le hai raccolte a 0, 24 e 48 ore.

Nel formato Prism StatLab deduce i soggetti dalla posizione delle repliche, come fa Prism. Con le misure ripetute su entrambi i fattori, la replica 1 di ogni gruppo e di ogni riga è lo stesso esperimento, la replica 2 un altro esperimento, e così via. Quindi la colonna «WT 1» e la colonna «KO 1» devono venire dallo stesso esperimento.

### Esempio: genotipo e tempo

1. Premi **📋 Carica l'esempio**: è la tabella mostrata sopra.
2. In **🧮 Analisi** lascia **Tutte le misure indipendenti**.
3. Il riquadro in alto riporta il **P dell'interazione**: P < 0.0001.

La tabella **Tabella ANOVA** ha una riga per ciascun effetto:

- **Tempo**: il valore cambia nel tempo (P < 0.0001);
- **Gruppo**: WT e KO differiscono in media (P < 0.0001);
- **Interazione**: l'effetto del tempo è diverso nei due genotipi (P < 0.0001).

**Come leggere l'interazione.** Quando l'interazione è significativa, gli effetti principali da soli possono ingannare: dire «il KO è più basso del WT» è vero a 24 e 48 ore, ma non a 0 ore. StatLab lo ricorda con un avviso giallo e rimanda ai confronti livello per livello.

**I confronti multipli.** Il menu **Confronti multipli** propone «Livelli di Gruppo entro ogni Tempo» (WT contro KO a ciascun tempo), oppure «Livelli di Tempo entro ogni Gruppo» (i tempi confrontati tra loro, separatamente nel WT e nel KO). Scegli quello che corrisponde alla tua domanda biologica. Nell'esempio:

| Confronto | Differenza | P corretto |
|---|---|---|
| 0 h: WT vs KO | 0.014 | 0.998 (ns) |
| 24 h: WT vs KO | 0.461 | 0.0002 |
| 48 h: WT vs KO | 1.048 | < 0.0001 |

Il KO parte uguale al WT e cresce meno nel tempo: è esattamente ciò che l'interazione aveva segnalato. La tabella **Medie per cella** riporta N, media, DS ed ES di ogni combinazione.

Il menu **Correzione** sceglie il metodo per i confronti multipli (Šidák, Holm-Šidák, Bonferroni o Tukey). **Includi l'interazione A × B** va tolto solo se hai una ragione precisa per ritenere che l'interazione non esista.

**Prova con le misure ripetute.** Scegli ora **Misure ripetute su entrambi i fattori**: StatLab tratta la replica 1 come esperimento 1, la replica 2 come esperimento 2, e così via. Il test diventa «ANOVA a due vie, misure ripetute su entrambi i fattori», e i confronti diventano test appaiati entro ciascun esperimento. Il disegno corretto dipende da come hai fatto l'esperimento, non da quale P risulta più piccolo.

### Normalizzazione

Il riquadro **⚖️ Normalizzazione (percentuale o fold change rispetto a un livello di riferimento)** esprime i dati in percentuale o fold change rispetto a un livello di uno dei due fattori. Per esempio, scegliendo come riferimento il livello «0 h» del fattore Tempo, ogni valore diventa un fold change rispetto allo 0 h dello stesso genotipo. Con le misure ripetute, la casella **Per ciascun soggetto/esperimento** normalizza ogni esperimento sul proprio riferimento, come si fa di solito con western blot e qPCR.

### Il grafico

- **Tipo di grafico**: **Barre + punti**, **Barre**, **Punti (media ± errore)** oppure **Linee (media ± errore)**. Le linee sono le più adatte agli andamenti nel tempo.
- **Metti Gruppo sull'asse X e Tempo nei colori**: scambia i due fattori nel grafico.
- Le altre opzioni (barre di errore, colori, significatività, dimensioni) funzionano come nella sezione Colonne.

### Errori comuni

- **Analizzare con tante ANOVA a una via o tanti test t separati.** Perdi l'informazione sull'interazione e moltiplichi i confronti: usa l'ANOVA a due vie.
- **Ignorare le misure ripetute.** Se gli stessi animali o gli stessi esperimenti compaiono in più celle, il disegno indipendente non è corretto.
- **Repliche non allineate nel formato Prism.** Con le misure ripetute, la colonna 1 di ogni gruppo deve corrispondere allo stesso soggetto o esperimento.
- **Leggere solo gli effetti principali quando c'è interazione.** Guarda i confronti livello per livello.

### Confronti pianificati

Se **prima dell'esperimento** avevi deciso pochi confronti precisi (per esempio gene A contro il vettore vuoto e A+B contro gene A, in ciascun trattamento), nella scheda **🧮 Analisi** apri **«🎯 Confronti pianificati e differenza tra due effetti»** e scegli solo quelli. Ogni confronto usa il suo test (t appaiato se ogni esperimento contiene le due condizioni) e la correzione di Holm riguarda solo i confronti scelti: la potenza è maggiore che confrontando tutto con tutto.

Sotto, il test **«L'effetto di una condizione cambia tra due livelli dell'altro fattore?»** risponde a domande come «l'effetto di gene B è diverso con e senza farmaco?». Un confronto significativo e uno no non bastano a dirlo: serve questo test.

Se lo stesso confronto è significativo in un livello e non nell'altro, StatLab lo segnala con un avviso giallo e dà subito il risultato del test diretto della differenza tra i due effetti. Sotto c'è il **grafico dei rapporti in ogni esperimento**: un simbolo per esperimento (lo stesso in tutti i livelli), la media geometrica con l'intervallo di confidenza e quanti esperimenti stanno sopra 1. Mostra quanto l'effetto è coerente, meglio di un singolo P.

Infine il **grafico a foresta** riassume i confronti scelti: una riga per confronto, con la differenza (o il rapporto, se i dati sono in logaritmo) e il suo intervallo di confidenza, e la linea verticale di nessun effetto (0, oppure 1 per i rapporti). Le righe significative sono colorate. Puoi scegliere gli intervalli **corretti come i P** (con Bonferroni l'intervallo usa α/m; con Holm usa la soglia che Holm applica a quel confronto, quindi un intervallo che non tocca la linea corrisponde a un P corretto sotto 0.05) oppure quelli **al 95% per ciascun confronto**, più stretti ma da leggere senza correzione. Una nota: gli intervalli costruiti sulle soglie di Holm sono coerenti con i P corretti, ma non sono intervalli simultanei in senso stretto; se ti servono intervalli simultanei usa Bonferroni. Puoi aggiungere in fondo la riga della **differenza tra i due effetti**, in grigio se non è significativa: è il modo più diretto per vedere se due effetti che sembrano diversi lo sono davvero.

La regola che rende validi i confronti pianificati: si scelgono **prima di vedere i risultati**, in base all'ipotesi, e conviene annotarli nel quaderno di laboratorio. Scegliere i confronti dopo aver visto quali vengono significativi gonfia i falsi positivi: in quel caso usa i confronti multipli dell'ANOVA.
