# 📁 Progetti e salvataggi

### Salvare il lavoro

Nella barra laterale, sotto **📁 Progetto**:

1. Scrivi un nome nel campo **Nome del progetto**, per esempio «Western blot p53 marzo».
2. Premi **💾 Salva il progetto**. Il browser scarica un file con estensione **.statlab** (di solito nella cartella Download).

Il file contiene le tabelle e le impostazioni di **tutte** le sezioni: dati, normalizzazioni, test scelti, opzioni dei grafici. I risultati non vengono salvati come numeri: quando riapri il progetto, StatLab li ricalcola dai dati. Così il progetto resta coerente anche con le versioni future del programma.

Il file .statlab è un normale file di testo leggibile (formato JSON): non serve StatLab per vedere che cosa contiene.

### Riaprire un progetto

1. Nella barra laterale, in **Apri un progetto salvato (.statlab)**, scegli il file.
2. Premi **📂 Apri questo progetto**.

Compare un messaggio verde con il nome del file e la data in cui era stato salvato.

### Le sessioni recenti

StatLab salva automaticamente il lavoro mentre procedi. Nel riquadro **↩️ Sessioni recenti (salvate in automatico)** trovi le ultime cinque sessioni, con data e ora: se hai chiuso il browser senza salvare, puoi recuperare il lavoro da lì. Le sessioni automatiche stanno nella cartella «autosalvataggi» del programma, sul tuo computer. Per un lavoro importante, però, salva sempre il progetto con un nome: le sessioni automatiche più vecchie vengono sostituite.

### Che cosa non viene salvato

I pannelli della sezione 🖼️ Figura non vengono salvati nel progetto: riaprendolo, li ricomponi con **➕ Aggiungi alla figura**.

### Esportare i risultati

- **⬇️ Scarica i risultati in Excel**, in ogni scheda di analisi, salva tutte le tabelle dei risultati in un unico file Excel, un foglio per tabella. È il modo più comodo per conservare i numeri da citare nei metodi o per allegare i dati a un articolo.
- I grafici si scaricano in PNG, TIFF, SVG o PDF sotto ciascun grafico.

### La lingua

Il menu **🌐 Lingua · Language**, in cima alla barra laterale, cambia la lingua dell'interfaccia (italiano o inglese). StatLab ricorda la scelta per le volte successive. I progetti non dipendono dalla lingua: un progetto salvato in italiano si apre senza problemi in inglese, e viceversa.

### Dove stanno i tuoi dati

StatLab lavora solo sul tuo computer. Anche se si apre nel browser, nessun dato viene inviato in rete: il programma accetta collegamenti solo dal tuo computer stesso, e le statistiche d'uso di Streamlit (la libreria su cui è costruito) sono disattivate.
