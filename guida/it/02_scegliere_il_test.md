# 🧭 Come scegliere il test

In StatLab non scegli il test per nome: rispondi ad alcune domande sul tuo esperimento e il programma esegue il test adatto. Queste sono le domande, nell'ordine in cui conviene farsele.

### 1. Che tipo di dati ho?

| I miei dati sono… | Sezione |
|---|---|
| Una misura per campione, in due o più gruppi (controllo, trattamento A, trattamento B) | 🔢 Colonne |
| Una risposta misurata a diverse dosi, concentrazioni o tempi, da descrivere con una curva | 📉 XY e curve |
| Gruppi definiti da due fattori insieme (per esempio genotipo e tempo) | 🧩 Raggruppate |
| Molte cellule, campi o pozzetti misurati in ciascun esperimento | 🧫 SuperPlot |
| Due misure diverse fatte sugli stessi campioni, di cui voglio sapere se vanno insieme | 🔗 Correlazione |
| Centinaia o migliaia di geni o proteine confrontati tra due condizioni | 🌋 Volcano plot |
| Il tempo trascorso fino a un evento (morte, recidiva, comparsa di un sintomo) | ⏳ Sopravvivenza |

### 2. Le misure sono indipendenti o appaiate?

È la domanda più importante, e la più trascurata.

- **Gruppi indipendenti**: ogni valore viene da un soggetto o da un campione diverso, e non c'è un legame tra un valore del controllo e un valore del trattato. Esempio: 6 topi di controllo e 6 topi trattati.
- **Dati appaiati o misure ripetute**: i valori sono legati a coppie (o a gruppi). Esempi: lo stesso paziente prima e dopo la terapia; lo stesso esperimento in cui hai trattato in parallelo un pozzetto di controllo e uno trattato; lo stesso animale misurato a 0, 24 e 48 ore.

Perché conta tanto? Se ogni esperimento ha un livello di base diverso (succede quasi sempre con western blot, qPCR, colture cellulari), il test appaiato confronta ogni trattato con il **suo** controllo ed elimina la variabilità tra esperimenti. Nel capitolo «Colonne» c'è un esempio in cui lo stesso insieme di dati dà P = 0.063 con il test per gruppi indipendenti e P = 0.001 con il test appaiato.

La scelta va fatta in base a **come hai fatto l'esperimento**, non in base al P che ne esce.

### 3. I dati seguono una distribuzione gaussiana?

- **Gaussiana (test parametrico)**: i valori si distribuiscono a campana intorno alla media. È il caso di molte misure continue: pesi, concentrazioni entro un intervallo ristretto, tempi di reazione. I test parametrici (t, ANOVA) sono più potenti.
- **Non gaussiana (test non parametrico)**: distribuzioni asimmetriche, valori anomali, punteggi ordinali (per esempio una scala da 1 a 5). I test non parametrici (Mann-Whitney, Kruskal-Wallis, Wilcoxon, Friedman) usano i ranghi invece dei valori.

Come decidere? Nella scheda **🧮 Analisi** apri **📊 Statistica descrittiva e verifica della normalità**: la colonna «Shapiro-Wilk P» sotto 0.05 suggerisce che un gruppo non sia gaussiano. Però con pochi valori (meno di 8 per gruppo) questo test non riesce quasi mai a dire nulla: conta anche quello che sai della misura. Densitometrie, fold change e concentrazioni su molti ordini di grandezza sono spesso asimmetrici; spesso il logaritmo li rende gaussiani (vedi «Normalizzazione» nel capitolo «Colonne»).

Un avvertimento pratico: con pochi valori i test non parametrici possono essere incapaci di dare P < 0.05, qualunque siano i dati. Per esempio, un Mann-Whitney con 3 valori per gruppo non scende mai sotto P = 0.1, e un test di Wilcoxon a un campione con meno di 6 valori non può arrivare a 0.05. StatLab te lo segnala nei controlli sul disegno.

### La tabella riassuntiva

| Situazione | Dati gaussiani | Dati non gaussiani |
|---|---|---|
| 2 gruppi indipendenti | Test t (Welch se le varianze differiscono) | Mann-Whitney |
| 2 gruppi appaiati | Test t appaiato | Wilcoxon |
| 3 o più gruppi indipendenti | ANOVA a una via con Tukey, Dunnett, Šidák… (Welch e Games-Howell se le varianze differiscono) | Kruskal-Wallis con Dunn |
| 3 o più condizioni sugli stessi soggetti | ANOVA per misure ripetute (Geisser-Greenhouse) | Friedman con Dunn |
| Ogni gruppo contro un valore fisso (per esempio 100%) | Test t a un campione | Test di Wilcoxon dei ranghi con segno |
| 2 fattori (per esempio tempo e genotipo) | ANOVA a due vie | Non disponibile |
| 2 fattori, con misure ripetute | ANOVA a due vie per misure ripetute | Non disponibile |
| Dose-risposta, cinetiche, taratura | Regressione lineare o non lineare | |
| Relazione tra due misure | Correlazione di Pearson | Correlazione di Spearman |
| Molte cellule per esperimento | Test sulle medie degli esperimenti (SuperPlot) | Test sulle mediane degli esperimenti |
| Migliaia di geni o proteine | Volcano plot: test t per riga e FDR | |
| Tempo all'evento | Kaplan-Meier e log-rank | |

### Quale confronto multiplo (post hoc)?

Con tre o più gruppi, il test globale (ANOVA o Kruskal-Wallis) dice solo se **almeno un** gruppo differisce. Per sapere **quali**, servono i confronti multipli. StatLab li propone nel menu **Confronti multipli (post hoc)**:

- **Tukey (tutti contro tutti)**: se ti interessano tutte le coppie di gruppi.
- **Dunnett (ognuno contro il controllo)**: se ti interessa solo il confronto di ogni trattamento con un controllo. Fa meno confronti, quindi è più potente. Scegli poi il gruppo nel menu **Gruppo di controllo**.
- **Šidák** o **Holm-Šidák**: per un insieme di confronti; Holm-Šidák è un po' più potente.
- **Bonferroni**: il più prudente.
- **Games-Howell**: quando le varianze dei gruppi sono diverse (ANOVA di Welch).
- **Dunn**: dopo i test non parametrici.

Decidi quali confronti ti interessano **prima** di guardare i risultati: è quello che chiedono revisori e riviste.
