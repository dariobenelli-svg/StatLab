# StatLab

Applicazione per analisi statistiche e grafici da laboratorio, ispirata a GraphPad Prism.
Gira sul proprio computer e si usa dal browser; i dati non lasciano mai la macchina.
La connessione a internet serve solo alla prima installazione, per scaricare le librerie
(Streamlit, scipy, statsmodels, matplotlib). L'app accetta connessioni solo da questo computer
(`address = "localhost"` in `.streamlit/config.toml`) e le statistiche d'uso di Streamlit sono disattivate.

## Installazione (una volta sola)

1. Installa **Python 3.11 o successivo** da <https://www.python.org/downloads/>.
   Su Windows, nella prima schermata dell'installer, spunta **"Add python.exe to PATH"**.
2. Estrai questa cartella dove preferisci (per esempio in Documenti).

## Avvio come app per Mac (consigliato)

1. Fai doppio clic su `Crea app StatLab (Mac).command` (una sola volta; la prima volta macOS
   chiede conferma in Impostazioni di Sistema > Privacy e sicurezza > «Apri comunque»).
2. Nella cartella compare `StatLab.app`: trascinala nel Dock o in Applicazioni.
3. Clic sull'icona: StatLab si apre nel browser, senza finestra del Terminale.
   Per chiuderlo: Cmd+Q, oppure clic destro sull'icona nel Dock > Esci.

Se sposti la cartella StatLab, esegui di nuovo il punto 1.

## Avvio come applicazione su Linux (consigliato)

1. Controlla che ci sia Python 3.11 o successivo con il modulo `venv`. Su Debian e Ubuntu:
   `sudo apt install python3 python3-venv`.
2. Una sola volta, apri un terminale nella cartella di StatLab e scrivi:
   `bash "Crea icona StatLab (Linux).sh"`. Lo script installa i componenti e aggiunge StatLab, con la sua
   icona, al menu delle applicazioni (standard freedesktop: GNOME, KDE, Xfce, Cinnamon e altri).
3. Clic sull'icona: StatLab si apre nel browser, senza finestra del terminale.
   Per chiuderlo: clic destro sull'icona > Chiudi StatLab.

Se sposti la cartella StatLab, esegui di nuovo il punto 2.

## Avvio con il Terminale

* **Windows**: doppio clic su `Avvia StatLab (Windows).bat`
* **Mac**: doppio clic su `Avvia StatLab (Mac).command`
  (la prima volta: clic destro, Apri, poi conferma)
* **Linux**: in un terminale, nella cartella di StatLab, `bash "Avvia StatLab (Linux).sh"`

Al primo avvio vengono scaricati i componenti necessari (qualche minuto, serve la rete);
dalle volte successive parte in pochi secondi. L'app si apre da sola nel browser all'indirizzo
<http://localhost:8501>. Per chiuderla basta chiudere la finestra nera del terminale.

In alternativa, da terminale: `pip install -r requirements.txt` e poi `streamlit run app.py`.

## La guida

Nella sezione **❓ Guida** del programma c'è una guida passo per passo pensata per chi usa StatLab per la prima volta: un capitolo per ogni sezione, con dati d'esempio da copiare e incollare, la spiegazione di ogni riga dei risultati, gli errori più comuni e un glossario. La guida è in inglese e in italiano e segue la lingua dell'interfaccia (l'inglese è la lingua predefinita). I capitoli sono file di testo nella cartella `guida`.

## Cosa fa

| Scheda | Analisi |
|---|---|
| **Colonne** | descrittiva e normalità (Shapiro-Wilk); test t di Student, Welch, appaiato; Mann-Whitney; Wilcoxon; ANOVA a una via con Tukey, Dunnett, Šidák, Holm-Šidák, Bonferroni; ANOVA di Welch con Games-Howell; Kruskal-Wallis con Dunn; ANOVA per misure ripetute con correzione di Geisser-Greenhouse e confronti di Šidák, Holm-Šidák, Bonferroni o Dunnett (per dati appaiati, come Prism); Friedman con Dunn. Per Mann-Whitney (gruppo più piccolo fino a 100 valori), Friedman (tabelle piccole e medie) e Spearman (fino a 9 coppie) la P è esatta anche con valori pari, come in Prism; la tabella dei risultati indica sempre se la P è esatta o approssimata |
| **XY** | regressione lineare; dose-risposta a 4 parametri e a pendenza standard (EC50/IC50 con IC 95%); decadimento esponenziale (emivita); associazione esponenziale da zero a plateau (tempo di dimezzamento); crescita esponenziale (tempo di raddoppiamento); Michaelis-Menten; confronto tra curve (test F della somma extra dei quadrati); interpolazione di incogniti da una curva standard |
| **Raggruppate** | ANOVA a due vie (tipo III, anche con gruppi sbilanciati), con o senza interazione, confronti entro ciascun livello con Šidák, Holm-Šidák, Bonferroni, Tukey |
| **Raggruppate, misure ripetute** | ANOVA a due vie per misure ripetute: disegno misto (es. genotipo tra soggetti, tempo ripetuto) o entrambi i fattori ripetuti, con correzione di Geisser-Greenhouse e confronti multipli |
| **Tabella raggruppata stile Prism** | righe = livelli del primo fattore, colonne = gruppi con repliche, senza colonna del gruppo; con le misure ripetute i soggetti sono dedotti dalla posizione delle repliche |
| **Controlli sul disegno** | avvisi su n = 2, test non parametrici che non possono risultare significativi, controllo normalizzato riga per riga usato come gruppo, gruppi sbilanciati senza Welch, repliche tecniche vs biologiche |
| **Normalizzazioni** | percentuale del controllo, fold change, log₂ fold change, log₁₀; sulla media del controllo o riga per riga; test t o Wilcoxon a un campione contro il valore teorico |
| **SuperPlot (dati annidati)** | molte cellule o pozzetti per esperimento: test sulle medie (o mediane) delle repliche biologiche, appaiato se ogni esperimento contiene tutte le condizioni; ANOVA annidata; scomposizione della variabilità, correlazione intra-replica e n effettivo; confronto didattico con l'analisi sbagliata per cellula; grafico SuperPlot |
| **Interpretazione dei dati** | in ogni sezione, un riquadro che spiega i risultati in italiano: differenze con intervallo di confidenza al 95% nelle unità dei dati, dimensione dell'effetto (g di Hedges, d_z, rank-biserial, η²), e lettura corretta dei risultati non significativi («non significativo» non vuol dire «nessun effetto»: viene indicato con quali effetti i dati restano compatibili e se l'intervallo è largo) |
| **Figura a più pannelli** | sezione 🖼️ Figura: i grafici delle altre sezioni si aggiungono con «➕ Aggiungi alla figura» e si compongono in un'unica figura con lettere A, B, C; larghezze standard delle riviste (8,5, 11,4, 17,4 cm), stesso corpo del testo in tutti i pannelli, pannelli larghi più colonne, esportazione TIFF 600 dpi, SVG e PDF con testo modificabile |
| **Lingue** | interfaccia, risultati, interpretazione, grafici ed Excel esportato in italiano e inglese (menu 🌐 nella barra laterale); la scelta viene ricordata. I progetti salvati non dipendono dalla lingua: un file salvato in inglese si riapre identico in italiano |
| **Correlazione** | Pearson con IC 95%, Spearman, retta con banda di confidenza |
| **Volcano plot** | da repliche (t test per riga, log₂FC, FDR di Benjamini-Hochberg) o da tabelle con FC e P già calcolati; soglie, etichette, esportazione dei significativi |
| **Sopravvivenza** | Kaplan-Meier, mediana di sopravvivenza, log-rank, Gehan-Breslow-Wilcoxon, hazard ratio |

Grafici: barre con punti, punti con media ed errore, box plot, violino, barre raggruppate, curve XY
con fit, curve di Kaplan-Meier; barre di errore DS, SEM o IC 95%; asterischi o valori di P
sui confronti. Esportazione in PNG (300 dpi), TIFF (600 dpi), SVG e PDF con testo modificabile.
I risultati si scaricano in Excel.

## Salvare il lavoro

* **💾 Salva il progetto** (barra laterale): crea un file `.statlab` con le tabelle e le impostazioni di
  tutte le schede. Il browser lo salva nella cartella Download (in Chrome puoi attivare «Chiedi dove
  salvare ogni file» per scegliere la cartella).
* **Apri un progetto salvato**: carica il file e premi «Apri questo progetto»; ritrovi dati,
  impostazioni e grafici come li avevi lasciati. I risultati vengono ricalcolati dai dati, quindi
  chiunque riapra il file ottiene gli stessi numeri.
* Il file `.statlab` è testo in formato JSON: si può leggere con qualsiasi editor, anche senza StatLab,
  e registra la data e le versioni delle librerie usate.
* **Salvataggio automatico**: StatLab conserva una copia delle ultime 5 sessioni di lavoro nella
  cartella `autosalvataggi`; si riaprono da «Sessioni recenti» nella barra laterale.

## Inserire i dati

* scrivere direttamente nella tabella, oppure incollare con Ctrl+V un blocco copiato da Excel;
* oppure, nel riquadro "Importa", incollare il blocco con le intestazioni o caricare un .xlsx/.csv.

La virgola decimale degli Excel in italiano viene riconosciuta.

## Affidabilità dei calcoli

La cartella `tests` contiene 189 test, tra cui il confronto con 7 analisi pubblicate su dati pubblici (cartella `tests/dati_pubblici`: sleep, PlantGrowth, ToothGrowth, InsectSprays, RoundingTimes, aml, Puromycin) e con i risultati di GraphPad Prism su esercizi del corso Babraham (`tests/test_prism.py`: Mann-Whitney con valori pari, Spearman, Friedman con Dunn, ANOVA per misure ripetute con Dunnett). I dati del corso Babraham hanno una licenza non commerciale e non sono inclusi: il test li scarica dal sito Babraham e, se non ci riesce, viene saltato. I test non modificano mai le sessioni salvate né le preferenze.

* `test_validazione.py`: confronto con scipy, statsmodels, scikit-posthocs e pingouin.
* `test_nist.py`: confronto con i valori certificati dei **NIST Statistical Reference Datasets**
  (34 dataset: ANOVA, statistica univariata, regressione lineare e non lineare), letti dai file
  originali in `tests/nist/`. Il dettaglio delle cifre corrette per ogni dataset è in
  `tests/NIST_rapporto.txt` (si rigenera con `python tests/nist_report.py`).

Esito in sintesi: 12-15 cifre corrette sui dataset di difficoltà bassa, 8-10 su quelli di
difficoltà media, 6-10 sui parametri della regressione non lineare (tutti e 13 i problemi,
compresi quelli di difficoltà alta). Due limiti noti e documentati nei test:
* SmLs07-09 (valori con 13 cifre significative): 3-4 cifre corrette, perché la doppia precisione
  arrotonda i dati già in lettura; con dati rappresentati esattamente l'algoritmo ne ritrova 15;
* BoxBOD dal primo punto di partenza NIST non converge; con i valori iniziali stimati
  automaticamente da StatLab invece sì.

Per eseguire i test:

```
pip install -r requirements-test.txt
python -m pytest tests -q
```

Per un lavoro destinato alla pubblicazione resta prudente verificare almeno l'analisi principale
con un secondo software.

## Limiti attuali

ANOVA a tre vie, regressione multipla, bande di confidenza
sulle curve, fit globali con parametri condivisi e lettura dei file .pzfx di Prism non sono
(ancora) disponibili.
