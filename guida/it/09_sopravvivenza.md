# ⏳ Sopravvivenza: tempo fino a un evento

Usa questa sezione quando misuri **quanto tempo passa prima che succeda qualcosa**: la morte di un animale, la recidiva di un tumore, la comparsa di un sintomo, la formazione di una colonia. Il risultato sono le **curve di Kaplan-Meier**, che mostrano la percentuale di soggetti ancora senza evento nel tempo.

### Il concetto chiave: i dati censurati

Non sempre si osserva l'evento in tutti i soggetti. Un animale può essere ancora vivo alla fine dello studio, un paziente può uscire dal follow-up. Di questi soggetti sai solo che l'evento **non era ancora avvenuto** fino a un certo tempo: si dicono **censurati**. Non vanno eliminati né trattati come se avessero avuto l'evento: il metodo di Kaplan-Meier li usa correttamente, finché sono stati osservati.

### Come disporre i dati

Una riga per soggetto, con tre colonne:

| Giorni | Evento (1=sì, 0=censurato) | Gruppo |
|---|---|---|
| 34 | 1 | Controllo |
| 2 | 0 | Controllo |
| 64 | 1 | Trattamento |
| … | … | … |

- **Tempo**: il tempo di osservazione di ciascun soggetto (giorni, settimane, mesi).
- **Evento**: 1 se l'evento è avvenuto in quel momento, 0 se il soggetto è censurato (ultimo controllo senza evento).
- **Gruppo**: facoltativo; serve per confrontare due o più gruppi.

### Esempio

1. Premi **📋 Carica l'esempio**: 18 animali di controllo e 18 trattati.
2. In **🧮 Analisi** controlla le colonne **Tempo**, **Evento (1/0)** e **Gruppo**.

La tabella **Riepilogo per gruppo** riporta per ogni gruppo il numero di soggetti, gli eventi, i censurati e la **mediana di sopravvivenza**: il tempo a cui metà dei soggetti ha avuto l'evento. Qui 22 giorni nel controllo e 64 nel trattamento.

La tabella dei risultati riporta:

- **Test log-rank (Mantel-Cox)**: P = 0.0338. È il test standard per confrontare curve di sopravvivenza.
- **Test di Gehan-Breslow-Wilcoxon**: P = 0.0554. Dà più peso alle differenze nei tempi precoci, quando molti soggetti sono ancora osservati. Scegli prima quale test usare: di solito il log-rank.
- **Hazard ratio**: 2.152 (IC 95% da 0.967 a 4.790). Dice quante volte è più alto il rischio dell'evento nel controllo rispetto al trattamento, in ogni momento. Un hazard ratio di 2 significa rischio doppio.
- **Rapporto tra mediane**: il rapporto tra le mediane di sopravvivenza dei due gruppi.

Un dettaglio che può sorprendere: qui il log-rank è significativo (P = 0.034), ma l'intervallo di confidenza dell'hazard ratio comprende di poco 1. I due numeri si calcolano con approssimazioni diverse, e nei casi al limite possono non concordare. Il messaggio corretto è che l'effetto c'è probabilmente, ma la sua entità è stimata in modo impreciso. Il riquadro **💡 Interpretazione dei dati** lo spiega a parole.

### Il grafico

- **Sopravvivenza in percentuale**: asse Y da 0 a 100%; togli la spunta per avere la probabilità da 0 a 1.
- **Segna i dati censurati**: piccoli segni verticali sulle curve, nei tempi dei soggetti censurati. Le riviste li richiedono quasi sempre.
- **Scrivi il P del log-rank sul grafico**.

### Errori comuni

- **Eliminare i soggetti censurati**, oppure contarli come eventi: in entrambi i casi la curva è sbagliata.
- **Usare 1 e 0 al contrario.** 1 è l'evento, 0 è il censurato.
- **Il tempo deve essere quello di ciascun soggetto**, non la data di calendario: per ogni soggetto conta il tempo dall'inizio dell'osservazione.
- **Curve che si incrociano.** Il log-rank pesa allo stesso modo tutto il periodo di osservazione: se le curve si incrociano, può non vedere differenze reali in una parte del tempo. Guarda sempre il grafico.
