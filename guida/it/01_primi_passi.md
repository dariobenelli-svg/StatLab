# 🚀 Primi passi

StatLab serve a fare le analisi statistiche più comuni in un laboratorio di biologia e a preparare i grafici per un articolo. Non serve saper programmare: si incollano i dati, si risponde a due o tre domande sul disegno dell'esperimento e il programma sceglie il test, lo esegue, spiega il risultato a parole e disegna il grafico.

I dati restano sul tuo computer. StatLab si apre nel browser, ma lavora solo in locale: nulla viene inviato in rete.

### Com'è fatta la schermata

**In alto** ci sono i pulsanti delle sezioni. Ogni sezione corrisponde a un tipo di dati:

| Sezione | Quando usarla |
|---|---|
| 🧭 Scegli l'analisi | Non sai quale test usare: poche domande sull'esperimento e StatLab propone l'analisi, spiega perché e apre la sezione giusta già impostata |
| 🔢 Colonne | Confrontare gruppi: controllo contro uno o più trattamenti |
| 📉 XY e curve | Dose-risposta, cinetiche, rette di taratura |
| 🧩 Raggruppate | Due fattori insieme, per esempio tempo e genotipo |
| 🧫 SuperPlot | Molte cellule o molti pozzetti per ogni esperimento |
| 🔗 Correlazione | Due misure fatte sugli stessi campioni |
| 🌋 Volcano plot | Centinaia o migliaia di geni o proteine |
| ⏳ Sopravvivenza | Tempo fino a un evento (curve di Kaplan-Meier) |
| 🖼️ Figura | Comporre più grafici in un'unica figura con pannelli A, B, C |
| ❓ Guida | Questa guida |

**Dentro ogni sezione** ci sono sempre tre schede, da usare in ordine:

1. **📋 Dati**: inserisci i valori.
2. **🧮 Analisi**: scegli il disegno sperimentale e leggi i risultati.
3. **📈 Grafico**: personalizza il grafico e scaricalo.

**A sinistra**, nella barra laterale, ci sono la lingua dell'interfaccia e i comandi per salvare e riaprire il lavoro (capitolo «Progetti e salvataggi»).

### Il primo esempio in due minuti

Il modo più rapido per capire come funziona StatLab è provarlo con i dati d'esempio.

1. Apri la sezione **🔢 Colonne**.
2. Nella scheda **📋 Dati** la tabella è vuota. Premi **📋 Carica l'esempio**: compaiono quattro colonne, Controllo, Trattamento A, Trattamento B e Trattamento C, con cinque o sei valori ciascuna.
3. Apri la scheda **🧮 Analisi**. StatLab ha già scelto un test: nel riquadro azzurro leggi «Test eseguito: ANOVA ordinaria a una via». Subito sotto c'è il valore di P, seguito da un riquadro verde con la conclusione.
4. Scorri verso il basso: il riquadro **💡 Interpretazione dei dati** spiega ogni confronto a parole, per esempio «Trattamento B è più alto di 1.172».
5. Apri la scheda **📈 Grafico**: c'è già un grafico a barre con i singoli punti e gli asterischi di significatività. Sotto il grafico ci sono i pulsanti per scaricarlo.

Ogni sezione ha il suo pulsante **📋 Carica l'esempio**. Provarli tutti è il modo migliore per vedere che cosa sa fare il programma.

### Inserire i tuoi dati

Hai tre possibilità, tutte nella scheda **📋 Dati**.

**1. Incollare un blocco copiato da Excel (il modo consigliato).**

1. In Excel seleziona i dati **compresa la riga delle intestazioni** (i nomi dei gruppi) e copia con Cmd+C (Mac) o Ctrl+C (Windows).
2. In StatLab apri il riquadro **📥 Importa da Excel/CSV, incolla o cambia le colonne** (con la tabella vuota è già aperto).
3. Incolla nel riquadro di destra, **«Oppure incolla qui un blocco copiato da Excel, riga delle intestazioni inclusa»**.
4. Fai clic fuori dal riquadro, poi premi **Usa i dati incollati**.

Prova con questo blocco: passa sopra con il mouse, premi l'icona di copia in alto a destra e incollalo nella sezione 🔢 Colonne.

```text
Controllo	Trattato
12.1	15.3
10.8	14.1
13.5	16.8
11.2	13.9
12.9	15.7
11.7	16.2
```

**2. Caricare un file.** Nello stesso riquadro, a sinistra, puoi scegliere un file Excel (.xlsx) o CSV e premere **Usa il file caricato**. StatLab legge il primo foglio: la prima riga deve contenere i nomi delle colonne.

**3. Scrivere o incollare direttamente nella tabella.** Puoi scrivere nelle celle come in un foglio di calcolo e aggiungere righe in fondo. Attenzione: se incolli con Cmd+V direttamente nella tabella entrano solo i valori, non le intestazioni. Per i nomi delle colonne usa il metodo 1, oppure il campo descritto qui sotto.

**Qualche regola utile:**

- La **virgola decimale** va bene: 1,25 e 1.25 sono letti allo stesso modo.
- Le **celle vuote** sono semplicemente ignorate: i gruppi possono avere numerosità diverse.
- Per **rinominare, aggiungere o togliere colonne** usa il campo «Nomi delle colonne, separati da punto e virgola» e poi **Applica i nomi delle colonne**.
- **Svuota la tabella** cancella i valori ma lascia i nomi delle colonne.

### Leggere i risultati: cosa trovi sempre

In ogni scheda **🧮 Analisi** i risultati seguono lo stesso ordine:

1. **Il test eseguito**, nel riquadro azzurro. StatLab lo sceglie in base alle risposte che hai dato.
2. **Il valore di P**, grande, con gli asterischi. Accanto, un riquadro verde se il risultato è significativo, azzurro se non lo è.
3. **🛡️ Controlli sul disegno sperimentale**: avvisi sui problemi più comuni, come gruppi troppo piccoli o repliche tecniche contate come biologiche. Non bloccano l'analisi; sono un secondo paio d'occhi.
4. **💡 Interpretazione dei dati**: il risultato spiegato a parole, con le differenze nelle unità dei tuoi dati e il loro intervallo di confidenza.
5. **Le tabelle** con tutti i numeri, da riportare nei metodi o nelle didascalie.
6. Il pulsante **⬇️ Scarica i risultati in Excel**, che salva tutte le tabelle in un unico file.

Se un termine non ti è chiaro (P, intervallo di confidenza, dimensione dell'effetto), lo trovi spiegato nel capitolo «Glossario».
