# 🧫 SuperPlot: molte cellule per esperimento

Questa sezione serve quando in ogni esperimento misuri **molte unità**: cellule al microscopio, campi, nuclei, pozzetti, eventi al citofluorimetro. È una situazione frequentissima, ed è anche quella in cui si sbaglia più spesso l'analisi.

### Il problema: le cellule non sono repliche indipendenti

Immagina di fare tre esperimenti, e in ognuno di misurare 40 cellule di controllo e 40 cellule trattate. Hai 120 cellule per condizione, ma **solo 3 esperimenti indipendenti**. Le cellule dello stesso esperimento si somigliano tra loro: stessa piastra, stesso giorno, stessi reagenti, stessa taratura del microscopio.

Se analizzi le 120 cellule come se fossero 120 repliche indipendenti, il test crede di avere molta più informazione di quella che hai davvero, e il P risulta molto più piccolo del dovuto. Si chiama **pseudoreplicazione**: è uno degli errori più comuni negli articoli di biologia cellulare, e i revisori lo cercano.

La soluzione dei **SuperPlot** (Lord et al., J Cell Biol 2020) è semplice: il test si fa su **una sola misura per esperimento**, la media (o la mediana) delle sue cellule. Così n è il numero di esperimenti. Il grafico però mostra tutte le cellule, colorate per esperimento, insieme alle medie degli esperimenti.

### Come disporre i dati

Una riga per ogni singola misura (cellula, campo, pozzetto), con tre colonne:

| Condizione | Esperimento | Intensità per cellula |
|---|---|---|
| Controllo | Esp 1 | 1.872 |
| Controllo | Esp 1 | 2.057 |
| … | … | … |
| Trattamento A | Esp 3 | 4.512 |

È il formato in cui escono di solito i dati da ImageJ/Fiji o dal citofluorimetro: basta aggiungere le colonne con la condizione e l'esperimento.

### Esempio

1. Premi **📋 Carica l'esempio**: tre condizioni (Controllo, Trattamento A, Trattamento B), tre esperimenti, 40 cellule per condizione in ciascun esperimento, 360 righe in tutto.
2. In **🧮 Analisi** controlla che le tre colonne siano assegnate bene: **Condizione**, **Replica biologica** (qui «Esperimento») e **Valore misurato**.
3. **Riassunto di ogni replica**: **Media** (predefinita) oppure **Mediana**. La mediana è più robusta se in alcuni esperimenti ci sono cellule anomale.
4. **Ogni replica contiene tutte le condizioni (test appaiato)**: è attiva, perché in ogni esperimento ci sono tutte e tre le condizioni. In questo caso il test appaiato è quello corretto: le condizioni dello stesso esperimento sono state trattate in parallelo e non sono indipendenti.

Il test eseguito è «ANOVA a una via per misure ripetute, sulle medie delle repliche biologiche»: P = 0.0323. I controlli sul disegno ricordano che n = 3 esperimenti per condizione, non 120 cellule.

Nei confronti multipli, Trattamento B contro Controllo è significativo (P = 0.029). Trattamento A contro Controllo non lo è (P = 0.072), anche se la differenza media è più grande: tra un esperimento e l'altro l'effetto di A cambia molto, e con tre esperimenti questa variabilità pesa. È un'informazione importante, che l'analisi per cellula avrebbe nascosto.

### Che cosa succederebbe trattando le cellule come indipendenti

Apri il riquadro **⚠️ Che cosa succederebbe trattando ogni cellula come indipendente**. Con tutte le 360 cellule, la stessa ANOVA darebbe P < 0.0001. StatLab lo mostra in rosso proprio per dire che **quel P è sbagliato**.

La tabella **Scomposizione della variabilità** spiega perché. La **correlazione intra-replica (ICC)** misura quanto si somigliano le cellule dello stesso esperimento. Qui è 0.06: sembra poco, ma con 40 cellule per esperimento basta a far valere le 360 cellule quanto circa 106 misure indipendenti, non 360. E per confrontare le condizioni conta il numero di esperimenti, non quello delle cellule.

### Il grafico

Il SuperPlot mostra:

- **punti piccoli**: le singole cellule, colorate per esperimento;
- **simboli grandi**: la media (o mediana) di ogni esperimento, dello stesso colore delle sue cellule;
- **linea e barre**: la media e la variabilità degli esperimenti, cioè dei dati usati nel test.

Con il test appaiato, i simboli grandi dello stesso esperimento sono collegati da una linea. In **Altre opzioni** puoi regolare la dimensione e la trasparenza delle cellule: con migliaia di cellule conviene renderle piccole e più trasparenti.

### Errori comuni

- **Usare la sezione Colonne con tutte le cellule.** È proprio la pseudoreplicazione da evitare.
- **Confondere repliche tecniche e biologiche.** La replica biologica è un esperimento indipendente (giorni diversi, colture diverse), un animale o un paziente. Due vetrini dello stesso esperimento sono repliche tecniche.
- **Due soli esperimenti.** Con n = 2 il test sulle repliche ha pochissima potenza. Tre esperimenti sono il minimo; di più è meglio.
