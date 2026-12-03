"""Finestra guidata: poche domande sull'esperimento e un consiglio sull'analisi.

Il percorso è deterministico (stesse risposte, stesso consiglio) e ogni consiglio dice perché, quali sono le
alternative e i limiti. Le impostazioni proposte vengono scritte nello stato della sezione di destinazione, dove
restano modificabili. I testi sono qui in italiano e in inglese, accanto alla logica che li usa.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import i18n


def L(it: str, en: str) -> str:
    """Testo nella lingua dell'interfaccia (l'inglese per le lingue senza traduzione)."""
    return it if i18n.lang() == "it" else en


# ------------------------------------------------------------------------------------------- domande

@dataclass
class Question:
    key: str
    text: tuple            # (it, en)
    help: tuple            # (it, en): l'esempio di bancone che chiarisce la domanda
    options: list          # [(valore, (it, en))]
    when: object = None    # funzione(risposte) -> bool: la domanda compare solo se vera


def _q(key, text, help_, options, when=None):
    return Question(key, text, help_, options, when)


QUESTIONS = [
    _q("goal", ("Cosa vuoi ottenere dai tuoi dati?", "What do you want to learn from your data?"),
       ("Pensa alla domanda dell'esperimento, non al grafico che vuoi fare.",
        "Think of the question the experiment asks, not of the graph you want to draw."),
       [("compare", ("Confrontare gruppi o condizioni (trattato contro controllo, genotipi, costrutti)",
                     "Compare groups or conditions (treated vs control, genotypes, constructs)")),
        ("curve", ("Seguire una misura nel tempo o con la dose e ricavarne un parametro (emivita, EC50, pendenza)",
                   "Follow a measure over time or dose and get a parameter (half-life, EC50, slope)")),
        ("assoc", ("Vedere se due misure sugli stessi campioni sono legate",
                   "See whether two measures on the same samples are related")),
        ("survival", ("Confrontare il tempo fino a un evento (sopravvivenza, comparsa di un tumore)",
                      "Compare the time until an event (survival, tumour onset)")),
        ("counts", ("Confrontare conteggi in categorie (cellule positive o negative, fenotipo sì o no)",
                    "Compare counts in categories (positive or negative cells, phenotype yes or no)"))]),

    # ---- A. confronto di gruppi
    _q("factors", ("Quanti fattori hai variato nell'esperimento?", "How many factors did you vary?"),
       ("Un fattore è ciò che cambi tra le condizioni. Solo il trattamento: uno. Costrutto e trattamento "
        "(per esempio vuoto, gene A, A+B, ciascuno non trattato o con farmaco): due.",
        "A factor is what you change between conditions. Treatment only: one. Construct and treatment "
        "(for example empty vector, gene A, A+B, each untreated or with drug): two."),
       [("one", ("Uno", "One")), ("two", ("Due", "Two")),
        ("more", ("Tre o più (per esempio costrutto, trattamento e linea cellulare)",
                  "Three or more (for example construct, treatment and cell line)"))],
       lambda a: a.get("goal") == "compare"),
    _q("levels", ("Quante condizioni confronti?", "How many conditions do you compare?"),
       ("Contando anche il controllo.", "Including the control."),
       [("two", ("Due", "Two")), ("many", ("Più di due", "More than two"))],
       lambda a: a.get("goal") == "compare" and a.get("factors") == "one"),
    _q("unit", ("Su che cosa hai misurato i valori che confronti?", "What did you measure the values on?"),
       ("Se in ogni vetrino o esperimento misuri molte cellule, le cellule non sono repliche indipendenti: "
        "l'esperimento lo è.",
        "If you measure many cells on each slide or in each experiment, the cells are not independent "
        "replicates: the experiment is."),
       [("sample", ("Un valore per campione, pozzetto medio o animale", "One value per sample, averaged well or animal")),
        ("cells", ("Molte cellule per ogni esperimento (immunofluorescenza, imaging)",
                   "Many cells in each experiment (immunofluorescence, imaging)"))],
       lambda a: a.get("goal") == "compare" and a.get("factors") in ("one", "two")),
    _q("paired", ("Ogni esperimento contiene tutte le condizioni?", "Does each experiment contain all conditions?"),
       ("Sì se in ogni giorno di lavoro (o in ogni animale, o in ogni paziente) hai misurato tutte le condizioni "
        "in parallelo: per esempio ogni trasfezione con tutti i costrutti, trattati e non trattati. "
        "No se ogni condizione viene da campioni diversi e indipendenti.",
        "Yes if on each working day (or in each animal, or each patient) you measured all conditions side by "
        "side: for example each transfection with all constructs, treated and untreated. No if each condition "
        "comes from different, independent samples."),
       [("yes", ("Sì, ogni esperimento le contiene tutte", "Yes, each experiment contains all of them")),
        ("no", ("No, i campioni sono indipendenti", "No, the samples are independent")),
        ("onefactor", ("Solo per uno dei due fattori (per esempio gli stessi animali misurati a più tempi)",
                       "Only for one of the two factors (for example the same animals measured at several times)"))],
       lambda a: a.get("goal") == "compare" and a.get("factors") in ("one", "two")),
    _q("compare_to", ("Quali confronti ti interessano?", "Which comparisons do you need?"),
       ("Decidilo prima di guardare i risultati: meno confronti significa più potenza in ciascuno.",
        "Decide before looking at the results: fewer comparisons give more power to each one."),
       [("control", ("Ogni condizione contro il controllo", "Each condition against the control")),
        ("all", ("Tutte le condizioni tra loro", "All conditions with each other"))],
       lambda a: a.get("goal") == "compare" and a.get("factors") == "one" and a.get("levels") == "many"),
    _q("values", ("Che tipo di valori sono?", "What kind of values are they?"),
       ("Rapporti, fold change, concentrazioni, densitometrie e luminescenza sono sempre positivi e di solito "
        "asimmetrici: crescono per moltiplicazione, non per somma.",
        "Ratios, fold changes, concentrations, densitometry and luminescence are always positive and usually "
        "skewed: they grow by multiplication, not by addition."),
       [("ratio", ("Rapporti, fold change, concentrazioni, densitometrie, luminescenza",
                   "Ratios, fold changes, concentrations, densitometry, luminescence")),
        ("symmetric", ("Misure che variano in modo simmetrico (pesi, lunghezze, temperature, pH)",
                       "Measures that vary symmetrically (weights, lengths, temperatures, pH)")),
        ("ordinal", ("Punteggi o classi ordinate (score istologici, scale da 0 a 3)",
                     "Scores or ordered classes (histology scores, 0 to 3 scales)"))],
       lambda a: a.get("goal") == "compare" and a.get("factors") in ("one", "two")),

    # ---- B. curva e parametro
    _q("param", ("Quale parametro ti serve?", "Which parameter do you need?"),
       ("Il parametro è il numero che riassume la curva e che riporterai nel lavoro.",
        "The parameter is the number that summarises the curve and that you will report."),
       [("halflife", ("Emivita (stabilità di una proteina con cicloesimide, di un mRNA con actinomicina D)",
                      "Half-life (protein stability with cycloheximide, mRNA with actinomycin D)")),
        ("ec50", ("EC50 o IC50 (dose-risposta, vitalità a dosi crescenti)",
                  "EC50 or IC50 (dose-response, viability at increasing doses)")),
        ("slope", ("Pendenza o velocità (tratto lineare di una cinetica o di una crescita)",
                   "Slope or rate (linear part of a kinetics or growth)")),
        ("km", ("Km e Vmax (cinetica enzimatica)", "Km and Vmax (enzyme kinetics)")),
        ("standard", ("Leggere campioni incogniti su una curva standard (Bradford, ELISA)",
                      "Read unknown samples on a standard curve (Bradford, ELISA)"))],
       lambda a: a.get("goal") == "curve"),
    _q("curves", ("Una curva sola, o vuoi confrontare il parametro tra condizioni?",
                  "One curve, or do you want to compare the parameter between conditions?"),
       ("Per esempio l'emivita della proteina selvatica contro quella mutante.",
        "For example the half-life of the wild-type protein against the mutant."),
       [("one", ("Una curva", "One curve")), ("several", ("Due o più condizioni", "Two or more conditions"))],
       lambda a: a.get("goal") == "curve" and a.get("param") != "standard"),

    # ---- C. associazione
    _q("shape", ("Come appare la relazione tra le due misure?", "What does the relation between the two measures look like?"),
       ("Se non lo sai ancora, disegna prima il grafico a punti nella sezione Correlazione.",
        "If you do not know yet, first draw the scatter plot in the Correlation section."),
       [("linear", ("Circa lineare, senza valori estremi", "Roughly linear, without extreme values")),
        ("monotone", ("Cresce o cala ma non in linea retta, o ci sono valori estremi",
                      "It rises or falls but not in a straight line, or there are extreme values")),
        ("unknown", ("Non lo so ancora", "I do not know yet"))],
       lambda a: a.get("goal") == "assoc"),

    # ---- domande comuni
    _q("replicates", ("Le repliche che hai sono indipendenti?", "Are your replicates independent?"),
       ("Indipendenti: esperimenti in giorni diversi, animali, pazienti, colture separate. Non indipendenti "
        "(repliche tecniche): pozzetti della stessa piastra, letture ripetute dello stesso campione.",
        "Independent: experiments on different days, animals, patients, separate cultures. Not independent "
        "(technical replicates): wells of the same plate, repeated readings of the same sample."),
       [("bio", ("Sì, esperimenti o animali indipendenti", "Yes, independent experiments or animals")),
        ("tech", ("Ho solo repliche tecniche di un esperimento", "I only have technical replicates of one experiment")),
        ("both", ("Entrambe: più pozzetti in ognuno di più esperimenti", "Both: several wells in each of several experiments"))],
       lambda a: a.get("goal") in ("compare", "curve", "assoc") and a.get("factors") != "more"),
    _q("n", ("Quante repliche indipendenti hai per condizione?", "How many independent replicates per condition?"),
       ("Conta gli esperimenti o gli animali, non i pozzetti.", "Count experiments or animals, not wells."),
       [("2", ("Due o meno", "Two or fewer")), ("3", ("Da tre a cinque", "Three to five")),
        ("6", ("Sei o più", "Six or more"))],
       lambda a: a.get("goal") in ("compare", "curve") and a.get("factors") != "more"
       and a.get("replicates") in ("bio", "both")),
]


def visible(answers: dict) -> list:
    """Le domande da mostrare, nell'ordine, dato quello che è già stato risposto."""
    return [q for q in QUESTIONS if q.when is None or q.when(answers)]


def complete(answers: dict) -> bool:
    return all(q.key in answers for q in visible(answers))


# ------------------------------------------------------------------------------------------- consiglio

NAV = {"compare1": "🔢 Colonne", "compare2": "🧩 Raggruppate", "cells": "🧫 SuperPlot", "curve": "📉 XY e curve",
       "assoc": "🔗 Correlazione", "survival": "⏳ Sopravvivenza"}


@dataclass
class Advice:
    title: str
    nav: str | None                     # sezione di destinazione; None = fuori da ciò che StatLab sa fare
    why: list = field(default_factory=list)
    alternatives: list = field(default_factory=list)   # [(nome, quando)]
    cautions: list = field(default_factory=list)
    settings: dict = field(default_factory=dict)       # chiave dello stato -> valore
    steps: list = field(default_factory=list)          # cosa fare dopo aver aperto la sezione


def _common_cautions(a: dict, adv: Advice):
    rep = a.get("replicates")
    if rep == "tech":
        adv.cautions.append(L(
            "Con sole repliche tecniche di un esperimento i test non dicono nulla sulla riproducibilità: il P "
            "misura solo la precisione del pipettaggio. Servono almeno tre esperimenti indipendenti; nel frattempo "
            "riporta media e deviazione standard senza P.",
            "With only technical replicates of one experiment, tests say nothing about reproducibility: the P "
            "value only measures pipetting precision. You need at least three independent experiments; meanwhile "
            "report mean and standard deviation without P values."))
    if rep == "both":
        adv.cautions.append(L(
            "Fai prima la media dei pozzetti di ogni esperimento e inserisci un valore per esperimento: n è il "
            "numero di esperimenti, non di pozzetti.",
            "First average the wells of each experiment and enter one value per experiment: n is the number of "
            "experiments, not of wells."))
    if a.get("n") == "2":
        adv.cautions.append(L(
            "Con due repliche indipendenti un P non è interpretabile: la variabilità è stimata da due soli valori. "
            "Considera un terzo esperimento.",
            "With two independent replicates a P value cannot be interpreted: variability is estimated from two "
            "values only. Consider a third experiment."))
    if a.get("n") == "3":
        adv.cautions.append(L(
            "Con tre-cinque repliche il test di normalità non ha potenza: un P alto non dimostra che i dati siano "
            "gaussiani. Conta di più la natura del dato.",
            "With three to five replicates the normality test has no power: a high P does not prove the data are "
            "Gaussian. The nature of the data matters more."))


def _advice_compare(a: dict) -> Advice:
    if a.get("factors") == "more":
        return Advice(
            L("Tre o più fattori: fuori da ciò che StatLab analizza insieme",
              "Three or more factors: beyond what StatLab analyses together"), None,
            why=[L("StatLab analizza al massimo due fattori alla volta. Spesso il terzo fattore è un contesto "
                   "(per esempio la linea cellulare): allora si fa un'analisi a due vie per ciascun livello e si "
                   "confrontano gli effetti in modo descrittivo.",
                   "StatLab analyses at most two factors at a time. Often the third factor is a context (for "
                   "example the cell line): then run one two-way analysis for each level and compare the effects "
                   "descriptively.")],
            cautions=[L("Per un'analisi formale dei tre fattori insieme (un modello lineare misto) consulta uno "
                        "statistico.",
                        "For a formal analysis of the three factors together (a linear mixed model) consult a "
                        "statistician.")],
            steps=[L("Ripeti la guida rispondendo «Due» fattori, per ogni livello del terzo.",
                     "Run the guide again answering «Two» factors, for each level of the third.")])
    ratio, ordinal = a.get("values") == "ratio", a.get("values") == "ordinal"
    paired = a.get("paired") in ("yes", "onefactor")
    if a.get("unit") == "cells":
        adv = Advice(L("SuperPlot: un valore per esperimento", "SuperPlot: one value per experiment"), NAV["cells"],
                     why=[L("Le cellule dello stesso esperimento non sono indipendenti. La SuperPlot mostra tutte le "
                            "cellule ma fa i test sulle medie di ciascun esperimento, così n è il numero di "
                            "esperimenti.",
                            "Cells from the same experiment are not independent. The SuperPlot shows every cell but "
                            "tests the mean of each experiment, so n is the number of experiments.")],
                     alternatives=[(L("Test su tutte le cellule", "Test on all cells"),
                                    L("da evitare: con centinaia di cellule qualunque differenza minima diventa "
                                      "significativa", "avoid it: with hundreds of cells any tiny difference becomes "
                                      "significant"))],
                     steps=[L("Inserisci una riga per cellula con le colonne condizione, esperimento e valore.",
                              "Enter one row per cell with the columns condition, experiment and value.")])
        _common_cautions(a, adv)
        return adv
    if a.get("factors") == "two":
        design = {"yes": "Misure ripetute su entrambi i fattori (es. ogni esperimento ha tutte le condizioni)",
                  "onefactor": "Misure ripetute su un fattore (es. gli stessi animali nel tempo)",
                  "no": "Tutte le misure indipendenti"}[a.get("paired", "no")]
        adv = Advice(L("ANOVA a due vie", "Two-way ANOVA") + (L(" per misure ripetute", " for repeated measures")
                                                             if paired else ""), NAV["compare2"])
        adv.settings["tw_design"] = design
        adv.why.append(L("Due fattori insieme: l'ANOVA a due vie stima l'effetto di ciascuno e soprattutto "
                         "l'interazione, cioè se l'effetto di un fattore cambia con l'altro (per esempio se gene B "
                         "modifica l'effetto di gene A).",
                         "Two factors together: two-way ANOVA estimates the effect of each and, above all, the "
                         "interaction, that is whether the effect of one factor changes with the other (for "
                         "example whether gene B changes the effect of gene A)."))
        if paired:
            adv.why.append(L("Ogni esperimento contiene le condizioni: il confronto avviene dentro l'esperimento e "
                             "la variabilità tra giorni non pesa sul risultato. Aggiungi una colonna che identifica "
                             "l'esperimento.",
                             "Each experiment contains the conditions: the comparison happens within the experiment "
                             "and day-to-day variability does not weigh on the result. Add a column identifying the "
                             "experiment."))
        if ratio:
            adv.settings["tw_nmode"] = "log10 dei valori"
            adv.why.append(L("I rapporti crescono per moltiplicazione: sul logaritmo le differenze diventano "
                             "simmetriche e un raddoppio pesa quanto un dimezzamento.",
                             "Ratios grow by multiplication: on the log scale differences become symmetric and a "
                             "doubling weighs as much as a halving."))
        adv.alternatives.append((L("Analisi separate per ogni livello di un fattore", "Separate analyses for each "
                                   "level of one factor"),
                                 L("più semplici, ma non dicono se gli effetti sono diversi tra i livelli",
                                   "simpler, but they do not tell whether the effects differ between levels")))
        if ordinal:
            adv.cautions.append(L("Per punteggi ordinali non esiste un'ANOVA a due vie non parametrica semplice: "
                                  "interpreta con prudenza, o analizza un fattore alla volta con test sui ranghi.",
                                  "For ordinal scores there is no simple nonparametric two-way ANOVA: interpret with "
                                  "care, or analyse one factor at a time with rank tests."))
        adv.steps.append(L("Scegli i confronti multipli nella scheda Analisi in base alla tua domanda.",
                           "Choose the multiple comparisons in the Analysis tab according to your question."))
        _common_cautions(a, adv)
        return adv
    # un fattore
    many = a.get("levels") == "many"
    param = not ordinal
    s = {"col_design": "Dati appaiati o misure ripetute" if paired else "Gruppi indipendenti",
         "col_gauss": "Gaussiana (test parametrico)" if param else "Non gaussiana (test non parametrico)"}
    if ratio:
        s["col_nmode"] = "log10 dei valori"
    welch = param and not paired and not many
    if welch:
        s["col_var"] = "Diverse (correzione di Welch)"
    elif param and not paired:
        s["col_var"] = "Uguali"        # la chiave dei confronti multipli dipende da questa scelta
    if many:
        vs_ctrl = a.get("compare_to") == "control"
        if param and not paired:
            ph = "Dunnett (ognuno contro il controllo)" if vs_ctrl else "Tukey (tutti contro tutti)"
        elif param and paired:
            ph = "Dunnett (ognuno contro il controllo)" if vs_ctrl else "Holm-Šidák (tutti contro tutti)"
        else:
            ph = "Dunn (ognuno contro il controllo)" if vs_ctrl else "Dunn (tutti contro tutti)"
        s[f"col_ph_{paired}_{param}_{False}"] = ph
    names = {
        (False, False, True): L("t test di Welch", "Welch's t test"),
        (False, True, True): L("t test appaiato", "Paired t test"),
        (True, False, True): L("ANOVA a una via", "One-way ANOVA"),
        (True, True, True): L("ANOVA a una via per misure ripetute", "Repeated-measures one-way ANOVA"),
        (False, False, False): "Mann-Whitney",
        (False, True, False): "Wilcoxon",
        (True, False, False): "Kruskal-Wallis",
        (True, True, False): "Friedman",
    }
    title = names[(many, paired, param)]
    if many:
        title += " + " + s[f"col_ph_{paired}_{param}_{False}"].split(" (")[0]
    adv = Advice(title, NAV["compare1"], settings=s)
    if paired:
        adv.why.append(L("Ogni esperimento contiene tutte le condizioni: il test confronta le condizioni dentro "
                         "ciascun esperimento, e la variabilità tra un giorno e l'altro non copre l'effetto. "
                         "Inserisci una riga per esperimento.",
                         "Each experiment contains all conditions: the test compares conditions within each "
                         "experiment, and day-to-day variability does not hide the effect. Enter one row per "
                         "experiment."))
    else:
        adv.why.append(L("Campioni indipendenti: ogni condizione viene da campioni diversi.",
                         "Independent samples: each condition comes from different samples."))
    if ratio:
        adv.why.append(L("Rapporti e misure di questo tipo crescono per moltiplicazione: il test si fa sul "
                         "logaritmo, dove un raddoppio e un dimezzamento pesano allo stesso modo. Inserisci i "
                         "valori prima di qualunque normalizzazione: il logaritmo la rende superflua nei test "
                         "appaiati.",
                         "Ratios and similar measures grow by multiplication: the test is run on the logarithm, "
                         "where a doubling and a halving weigh the same. Enter the values before any "
                         "normalization: in paired tests the logarithm makes it unnecessary."))
    if ordinal:
        adv.why.append(L("Punteggi e classi ordinate non sono misure su una scala continua: un test sui ranghi è "
                         "più adatto.", "Scores and ordered classes are not measures on a continuous scale: a rank "
                         "test fits better."))
    if welch:
        adv.why.append(L("La correzione di Welch non presuppone varianze uguali e costa pochissimo in potenza "
                         "quando lo sono.", "Welch's correction does not assume equal variances and costs very "
                         "little power when they are equal."))
    if many:
        if a.get("compare_to") == "control":
            adv.why.append(L("Solo i confronti con il controllo: Dunnett ne fa meno di Tukey, quindi ognuno ha più "
                             "potenza.", "Only comparisons with the control: Dunnett makes fewer than Tukey, so "
                             "each one has more power."))
        else:
            adv.why.append(L("Tutti i confronti tra le condizioni, con la correzione per i confronti multipli.",
                             "All comparisons between conditions, corrected for multiple comparisons."))
    if param:
        alt = {(False, False): ("Mann-Whitney", L("se i dati sono molto asimmetrici anche dopo il logaritmo",
                                                  "if the data are very skewed even after the logarithm")),
               (False, True): ("Wilcoxon", L("se le differenze tra condizioni sono molto asimmetriche",
                                            "if the differences between conditions are very skewed")),
               (True, False): ("Kruskal-Wallis + Dunn", L("se i dati sono molto asimmetrici anche dopo il logaritmo",
                                                         "if the data are very skewed even after the logarithm")),
               (True, True): ("Friedman + Dunn", L("se i dati sono molto asimmetrici; con pochi esperimenti ha "
                                                  "poca potenza", "if the data are very skewed; with few "
                                                  "experiments it has little power"))}[(many, paired)]
        adv.alternatives.append(alt)
    if ratio:
        adv.alternatives.append((L("Analisi sui valori non trasformati", "Analysis on untransformed values"),
                                 L("solo se i valori variano poco (meno di due volte tra il più piccolo e il più "
                                   "grande)", "only if the values vary little (less than twofold between the "
                                   "smallest and the largest)")))
    if many and paired and a.get("compare_to") == "control":
        adv.steps.append(L("Nella scheda Analisi scegli il gruppo di controllo.",
                           "In the Analysis tab choose the control group."))
    _common_cautions(a, adv)
    return adv


def _advice_curve(a: dict) -> Advice:
    p = a.get("param")
    model = {"halflife": "Decadimento esponenziale a una fase", "ec50": "Dose-risposta, pendenza variabile (4 parametri)",
             "slope": "Retta (regressione lineare)", "km": "Michaelis-Menten",
             "standard": "Retta (regressione lineare)"}[p]
    adv = Advice(i18n.t(model), NAV["curve"], settings={"xy_model": model})
    if p == "halflife":
        adv.why.append(L("Il decadimento esponenziale a una fase stima la costante di decadimento e l'emivita "
                         "(ln2/K) con il suo intervallo di confidenza. Esprimi i valori come % del tempo 0, dopo "
                         "averli normalizzati sul controllo di caricamento.",
                         "The one-phase exponential decay estimates the decay constant and the half-life "
                         "(ln2/K) with its confidence interval. Express the values as % of time 0, after "
                         "normalizing them to the loading control."))
        adv.alternatives += [
            (L("Retta sul logaritmo dei valori", "Straight line on the log of the values"),
             L("più semplice e robusta con pochi tempi, se la proteina scende verso zero",
               "simpler and more robust with few time points, if the protein falls towards zero")),
        ]
        adv.cautions.append(L("Il modello stima anche un plateau: con quattro o cinque tempi può essere stimato "
                              "male e allargare l'intervallo dell'emivita. StatLab non permette ancora di fissarlo "
                              "a zero.",
                              "The model also estimates a plateau: with four or five time points it can be poorly "
                              "estimated and widen the half-life interval. StatLab cannot yet fix it at zero."))
    elif p == "ec50":
        adv.settings["xy_xlog"] = "Concentrazioni (le trasformo io in log₁₀)"
        adv.why.append(L("La curva dose-risposta a quattro parametri stima EC50 (o IC50), pendenza e i due "
                         "plateau. Le dosi si analizzano in scala logaritmica.",
                         "The four-parameter dose-response curve estimates EC50 (or IC50), slope and the two "
                         "plateaus. Doses are analysed on a log scale."))
        adv.alternatives.append((L("Pendenza fissata (Hill = 1)", "Fixed slope (Hill = 1)"),
                                 L("con poche dosi, o se la curva non raggiunge bene i plateau",
                                   "with few doses, or if the curve does not reach the plateaus well")))
    elif p == "slope":
        adv.why.append(L("La regressione lineare stima la pendenza con il suo intervallo di confidenza; usa solo "
                         "il tratto in cui la relazione è lineare.",
                         "Linear regression estimates the slope with its confidence interval; use only the part "
                         "where the relation is linear."))
        adv.alternatives.append((L("Crescita esponenziale", "Exponential growth"),
                                 L("se i valori raddoppiano a intervalli regolari (proliferazione)",
                                   "if the values double at regular intervals (proliferation)")))
    elif p == "km":
        adv.why.append(L("Il modello di Michaelis-Menten stima direttamente Km e Vmax, senza le distorsioni dei "
                         "grafici linearizzati (Lineweaver-Burk).",
                         "The Michaelis-Menten model estimates Km and Vmax directly, without the distortions of "
                         "linearized plots (Lineweaver-Burk)."))
    else:
        adv.why.append(L("Una retta sugli standard; nella scheda Analisi inserisci i valori dei campioni incogniti "
                         "e StatLab li legge sulla curva, avvisando se escono dall'intervallo degli standard.",
                         "A straight line on the standards; in the Analysis tab enter the readings of the unknown "
                         "samples and StatLab reads them on the curve, warning when they fall outside the "
                         "standards."))
        adv.alternatives.append((L("Curva a quattro parametri", "Four-parameter curve"),
                                 L("per gli ELISA, che non sono lineari su tutto l'intervallo",
                                   "for ELISAs, which are not linear over the whole range")))
    if a.get("curves") == "several":
        adv.why.append(L("Per confrontare il parametro tra condizioni StatLab adatta le curve con parametri "
                         "separati o condivisi e dice se la differenza è significativa.",
                         "To compare the parameter between conditions StatLab fits the curves with separate or "
                         "shared parameters and tells whether the difference is significant."))
    adv.steps.append(L("Inserisci X nella prima colonna e una colonna Y per ogni replica.",
                       "Enter X in the first column and one Y column for each replicate."))
    _common_cautions(a, adv)
    return adv


def advise(a: dict) -> Advice:
    g = a.get("goal")
    if g == "compare":
        return _advice_compare(a)
    if g == "curve":
        return _advice_curve(a)
    if g == "assoc":
        adv = Advice(L("Correlazione", "Correlation"), NAV["assoc"])
        shape = a.get("shape")
        adv.why.append({"linear": L("Relazione lineare senza valori estremi: guarda il coefficiente di Pearson.",
                                    "Linear relation without extreme values: look at Pearson's coefficient."),
                        "monotone": L("Relazione non lineare o con valori estremi: guarda il coefficiente di "
                                      "Spearman, basato sui ranghi.",
                                      "Non-linear relation or extreme values: look at Spearman's coefficient, "
                                      "based on ranks."),
                        "unknown": L("StatLab calcola sia Pearson sia Spearman: guarda prima il grafico a punti.",
                                     "StatLab computes both Pearson and Spearman: look at the scatter plot first.")
                        }[shape])
        adv.alternatives.append((L("Regressione lineare", "Linear regression"),
                                 L("se vuoi prevedere una misura dall'altra (sezione XY)",
                                   "if you want to predict one measure from the other (XY section)")))
        adv.cautions.append(L("Una correlazione non dimostra un rapporto di causa ed effetto.",
                              "A correlation does not show cause and effect."))
        _common_cautions(a, adv)
        return adv
    if g == "survival":
        return Advice(L("Kaplan-Meier e log-rank", "Kaplan-Meier and log-rank"), NAV["survival"],
                      why=[L("Le curve di Kaplan-Meier tengono conto dei soggetti censurati (persi o ancora senza "
                             "evento alla fine), che non sono valori mancanti.",
                             "Kaplan-Meier curves account for censored subjects (lost or still event-free at the "
                             "end), which are not missing values.")],
                      alternatives=[(L("Gehan-Breslow-Wilcoxon", "Gehan-Breslow-Wilcoxon"),
                                     L("se ti aspetti differenze soprattutto precoci", "if you expect mostly early "
                                       "differences"))],
                      steps=[L("Una riga per soggetto: tempo, evento (1 avvenuto, 0 censurato), gruppo.",
                               "One row per subject: time, event (1 occurred, 0 censored), group.")])
    return Advice(L("Conteggi in categorie: non ancora disponibile", "Counts in categories: not yet available"), None,
                  why=[L("Per confrontare proporzioni servono test come il chi quadrato o il test esatto di Fisher, "
                         "che StatLab non ha ancora.",
                         "Comparing proportions needs tests such as chi-square or Fisher's exact test, which "
                         "StatLab does not have yet.")],
                  cautions=[L("Calcolare le percentuali e usare un t test è inadatto con conteggi piccoli. Con più "
                              "esperimenti indipendenti, una via di mezzo accettabile è confrontare la percentuale "
                              "di ciascun esperimento (famiglia «Confrontare gruppi»).",
                              "Computing percentages and using a t test is unsuitable with small counts. With "
                              "several independent experiments, an acceptable middle way is to compare the "
                              "percentage of each experiment («Compare groups»).")])
