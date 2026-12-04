# Changelog

All notable changes to StatLab are documented in this file.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and version numbers
follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- "Choose the analysis", the new start page: a few multiple-choice questions about the experiment lead to a
  suggested analysis, with the reasons, the alternatives and the caveats (technical replicates, small n), and
  open the right section with the settings already chosen. The path is deterministic and every path is tested
  (`tests/test_guida_scelta.py`). Counts in categories and designs with three or more factors are reported as
  not yet covered. Each suggestion shows what the data table must look like, with an example built on the
  answers and an empty Excel template to download. With three factors the guide asks whether the third is a
  context (such as the cell line) or a treatment, and can continue with one two-factor analysis per level.
- Choice of font for graphs and multi-panel figures (Arial, Helvetica, Calibri, Verdana, Times New Roman,
  Georgia or any installed font), applied also to subscripts and superscripts and kept in SVG and PDF files.
  If the font is not installed, an equivalent font is used and the user is told.
- Linux launchers: `Crea icona StatLab (Linux).sh` adds StatLab to the applications menu (start with a click,
  quit from the icon's menu); `Avvia StatLab (Linux).sh` runs it from a terminal. Tested automatically on Linux.

- Checks on the data typed or pasted by the user: cells that do not contain a number ("n.d.", "<0.1",
  "#DIV/0!", "12%", text) are listed by column and row below the table instead of being silently dropped,
  and a reminder appears above the results while any warning is open. Numbers such as "1,234" that could
  be decimals or thousands are reported when the rest of the column makes thousands plausible.
  New tests in `tests/test_dati_inseriti.py`.

- Grouped: planned comparisons chosen by the user (paired t when each experiment contains both conditions,
  Welch t otherwise; Holm or Bonferroni correction over the chosen comparisons only; ratios on log data; a
  rank-based check) and a test of whether the effect of one condition differs between two levels of the other
  factor. The guided choice asks whether the comparisons were decided before the experiment. New tests in
  `tests/test_confronti_pianificati.py`.
- Grouped: a warning when the same comparison is significant at one level of the other factor and not at
  another, with the direct test of the difference between the two effects; a graph of the ratio between two
  conditions in each experiment (one symbol per experiment, geometric mean with 95% CI, count above 1).
- Grouped: a forest plot of the planned comparisons (one row per comparison, the difference or the ratio with
  its confidence interval, the line of no effect, significant rows in colour), with intervals corrected like
  the P values (Bonferroni α/m; with Holm, the threshold Holm applies to each comparison) or 95% per
  comparison, and an optional row for the difference between the two effects. The planned comparisons table
  now also reports the corrected intervals.
- Analysis plan (Columns and Grouped): StatLab can hide P values, result tables, means and graphs until the
  user has described the experiment, chosen design, test and comparisons, and accepted the plan. The plan is
  downloadable in Excel (description, answers of the guided choice, settings, the data table and its SHA-256
  fingerprint); changes after acceptance are listed and can be recorded as a new version, with earlier versions
  kept. Arriving from "Choose the analysis" turns the plan on and carries over the answers and an optional
  description. New tests in `tests/test_piano.py`.

### Changed

- The data table always keeps cells as text and converts them in one place: before, pasting "12,5" into a
  numeric cell of the table gave 125, because the table read the comma as a thousands separator.
- Thousands separators are read when unambiguous ("1.234,5", "1,234.5", "1 234"); before, these cells were
  dropped.
- Project files and analysis plans record the StatLab version read from `CITATION.cff`; before, project
  files always declared version 0.4.
- Windows launcher: the message shown when Python is missing now asks for Python 3.11 or later.
- The macOS test job runs weekly and on demand instead of at every push, because of long queues for
  GitHub-hosted macOS runners; Linux jobs still run at every push and pull request.
- DOI badge and citation with the Zenodo concept DOI (10.5281/zenodo.24747160).

## [0.9.0] - 2026-12-02

First public release.

### Analyses

- Columns: descriptive statistics and Shapiro-Wilk normality test; Student, Welch and paired t tests;
  Mann-Whitney; Wilcoxon; one-way ANOVA with Tukey, Dunnett, Šidák, Holm-Šidák and Bonferroni;
  Welch ANOVA with Games-Howell; Kruskal-Wallis with Dunn; repeated-measures ANOVA with
  Geisser-Greenhouse correction; Friedman with Dunn; one-sample tests against a theoretical value.
- Repeated-measures ANOVA: paired Dunnett comparisons against a control (multivariate t distribution,
  as in Prism), in addition to Šidák, Holm-Šidák and Bonferroni.
- Exact P values, also with ties, for Mann-Whitney (smaller group up to 100 values), Friedman
  (small and medium tables) and Spearman (up to 9 pairs). The results table states whether each
  P value is exact or approximate.
- XY: linear regression; four-parameter and standard-slope dose-response; exponential decay,
  one-phase association and exponential growth; Michaelis-Menten; extra sum-of-squares F test to
  compare curves; interpolation from a standard curve.
- Grouped: two-way ANOVA (type III), with or without interaction; two-way repeated-measures ANOVA,
  mixed design or both factors repeated.
- SuperPlot analysis of nested data, nested ANOVA and variance decomposition.
- Correlation (Pearson, Spearman), volcano plot with Benjamini-Hochberg FDR, Kaplan-Meier survival
  with log-rank and Gehan-Breslow-Wilcoxon tests and hazard ratio.

### Interpretation and checks

- Plain-language interpretation of results with 95% confidence intervals and effect sizes
  (Hedges g, d_z, rank-biserial r, η²), including the correct reading of non-significant results.
- Effect sizes for each cell comparison in two-way ANOVA; hazard ratios also expressed as percent
  change in risk.
- Design checks for common mistakes (n = 2, underpowered nonparametric tests, row-normalized
  controls used as groups, technical replicates counted as biological ones).

### Figures and interface

- Bar, scatter, box, violin and grouped graphs, XY fits and Kaplan-Meier curves with significance
  annotations; export to PNG, TIFF (600 dpi), SVG and PDF with editable text.
- Multi-panel figures with panel letters, journal column widths and uniform font size.
- Interface in English and Italian; projects independent of the interface language.
- Tables start empty; every section has a "Load the example" button with invented data.
- Projects saved as JSON files and automatic backup of recent sessions.
- Interpolation from a standard curve flags values outside the range of the standards (extrapolation).

### Documentation

- Step-by-step user guide inside the app (❓ Guide section), with one chapter per section, example
  data to copy and paste, how to read the results, common mistakes and a glossary, in English and Italian.

### Validation

- 142 automated tests: NIST Statistical Reference Datasets, published analyses of public R datasets,
  GraphPad Prism results on the Babraham Institute course exercises, and comparison with scipy,
  statsmodels, scikit-posthocs and pingouin. Tests never modify the user's saved sessions or preferences.
- Continuous integration on Linux and macOS with Python 3.11, 3.12 and 3.13, and with pandas 2 and 3.
- Archived on Zenodo: https://doi.org/10.5281/zenodo.24747161

[0.9.0]: https://github.com/dariobenelli-svg/StatLab/releases/tag/v0.9.0
