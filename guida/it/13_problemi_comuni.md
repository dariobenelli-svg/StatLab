# 🛠️ Problemi comuni

**Ho incollato i dati nella tabella ma le colonne si chiamano ancora «Gruppo A», «Gruppo B».**
Incollando direttamente nella tabella entrano solo i valori. Per avere anche le intestazioni, incolla nel riquadro **«Oppure incolla qui un blocco copiato da Excel…»**, fai clic fuori dal riquadro e premi **Usa i dati incollati**. In alternativa, rinomina le colonne con il campo **Nomi delle colonne, separati da punto e virgola** e **Applica i nomi delle colonne**.

**Nella scheda Analisi leggo «Inserisci prima i dati nella scheda 📋 Dati».**
La tabella è vuota. Inserisci i dati, oppure premi **📋 Carica l'esempio** per provare.

**Un numero non viene letto, o una colonna non compare tra i gruppi.**
Controlla che nelle celle ci siano solo numeri: niente unità di misura («12 mg»), simboli («12%») o valori come «<0,1». La virgola decimale va bene, e anche il punto. Le celle vuote sono ignorate.

**Sotto la tabella compare un avviso giallo «Colonna …: celle escluse dall'analisi…».**
StatLab ha trovato celle che non contengono un numero e le elenca con il numero di riga: per esempio «n.d.», «<0,1», un errore di Excel come «#DIV/0!» o del testo. Quelle celle sono escluse dall'analisi, quindi il test viene calcolato su meno valori di quelli che vedi. Correggi le celle nella tabella (o nel foglio di partenza) e l'avviso sparisce. Finché ci sono avvisi, lo stesso promemoria compare anche sopra i risultati nella scheda 🧮 Analisi. Le scritte che indicano un valore mancante («n.d.», «NA», «-») sono trattate come celle vuote e segnalate da un avviso azzurro.

**L'avviso dice che un valore «si può leggere in due modi».**
Un numero come «1,234» può essere un decimale (uno virgola due tre quattro) oppure, in inglese, milleduecentotrentaquattro. StatLab lo legge come decimale, e lo segnala quando nella stessa colonna ci sono anche numeri interi o decimali scritti con l'altro separatore, cioè quando le migliaia sono plausibili. Se intendevi le migliaia, scrivi il numero senza separatore (1234).

**«Servono almeno due colonne con dei valori.»**
Per confrontare gruppi servono almeno due colonne con dei numeri. Controlla anche il menu **Gruppi da analizzare**: se togli dei gruppi, non vengono analizzati né disegnati.

**Il test appaiato ha escluso delle righe.**
Con i dati appaiati servono valori completi in ogni riga: una riga con una cella vuota non ha la sua coppia e viene esclusa. StatLab dice quante righe ha escluso.

**«Il fit non converge».**
La curva scelta non riesce ad adattarsi ai dati. Le cause più comuni sono il modello sbagliato (per esempio dose-risposta per dati lineari), troppo pochi punti, X in scala sbagliata (concentrazioni già in log₁₀ dichiarate come concentrazioni, o viceversa), oppure dati che non raggiungono i plateau.

**L'EC50 ha un intervallo di confidenza enorme.**
Le concentrazioni non coprono abbastanza la curva: mancano punti sul plateau superiore o inferiore. Aggiungi concentrazioni, oppure valuta il modello a pendenza standard (Hill = ±1), che stima un parametro in meno.

**Il volcano plot è vuoto o i fold change sono strani.**
Controlla la casella **I valori sono già in scala log₂** e l'assegnazione delle repliche ai due gruppi.

**Ho cambiato i dati ma il pannello nella Figura è rimasto quello vecchio.**
È voluto: ogni pannello è una copia del grafico al momento in cui l'hai aggiunto. Aggiungilo di nuovo e togli il pannello vecchio con 🗑️.

**Ho chiuso il browser senza salvare.**
Riapri StatLab e guarda nella barra laterale il riquadro **↩️ Sessioni recenti (salvate in automatico)**.

**Il risultato è diverso da quello di un altro programma.**
Controlla che il test sia lo stesso (appaiato o no, Welch o Student, quale post hoc, una o due code). Alcune differenze sono legittime: per esempio, con campioni piccoli StatLab calcola P esatti per Mann-Whitney, Spearman e Friedman, come Prism, mentre altri programmi usano approssimazioni. Se la differenza resta, segnalala: i confronti con altri programmi sono preziosi per migliorare StatLab.

**Un ultimo consiglio.** Per un lavoro da pubblicare, conviene ricontrollare almeno l'analisi chiave con un secondo programma. StatLab è stato verificato su dati di riferimento (NIST, dataset pubblici, risultati di Prism), ma è sempre buona pratica.
