# StatLab

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24747160.svg)](https://doi.org/10.5281/zenodo.24747160)
[![tests](https://github.com/dariobenelli-svg/StatLab/actions/workflows/tests.yml/badge.svg)](https://github.com/dariobenelli-svg/StatLab/actions/workflows/tests.yml)
[![License: AGPL v3](https://img.shields.io/badge/License-AGPL_v3-blue.svg)](LICENSE)

**Free, open-source statistics and graphing for the biology lab.**

StatLab is a point-and-click application for the analyses that wet-lab biologists run every day:
t tests, ANOVA with post hoc tests, nonparametric tests, dose-response curves, survival analysis,
SuperPlots and publication-ready multi-panel figures. Its workflow is inspired by GraphPad Prism:
you paste a table copied from Excel, choose the experimental design, and get results, a
plain-language interpretation and a figure.

StatLab runs locally on your own computer and opens in your web browser. Your data never leave
your machine: the app only accepts connections from `localhost`, and Streamlit usage statistics
are disabled.

> **Status:** pre-release (0.9). The statistical engine is validated (see [Validation](#validation)),
> but the interface may still change. Feedback is welcome through the
> [issue tracker](../../issues).

## Features

| Section | Analyses |
|---|---|
| **Choose the analysis** | A guided start for users who are not sure which test to run: a few multiple-choice questions about the experiment (what is compared, how replicates are linked, what kind of values) lead to a suggested analysis with the reasons, the alternatives and the caveats, and open the right section with the settings already chosen |
| **Columns** | Descriptive statistics and normality (Shapiro-Wilk); Student, Welch and paired t tests; Mann-Whitney; Wilcoxon; one-way ANOVA with Tukey, Dunnett, Šidák, Holm-Šidák or Bonferroni; Welch ANOVA with Games-Howell; Kruskal-Wallis with Dunn; repeated-measures ANOVA with Geisser-Greenhouse correction and Šidák, Holm-Šidák, Bonferroni or paired Dunnett comparisons; Friedman with Dunn; one-sample tests against a theoretical value |
| **XY and curves** | Linear regression; four-parameter and standard-slope dose-response (EC50/IC50 with 95% CI); exponential decay (half-life); one-phase association; exponential growth (doubling time); Michaelis-Menten; curve comparison (extra sum-of-squares F test); interpolation of unknowns from a standard curve |
| **Grouped** | Two-way ANOVA (type III sums of squares, unbalanced designs allowed), with or without interaction, and comparisons within each level; repeated measures on one or both factors; planned comparisons (paired or Welch t with Holm or Bonferroni correction, with ratios on log data) and a test of whether an effect differs between two levels of the other factor; a warning when the same comparison is significant at one level and not at another; a per-experiment ratio graph |
| **Grouped, repeated measures** | Two-way repeated-measures ANOVA: mixed design (e.g. genotype between subjects, time within subjects) or both factors repeated, with Geisser-Greenhouse correction |
| **SuperPlot (nested data)** | Many cells or wells per experiment: tests on the means (or medians) of biological replicates, nested ANOVA, variance decomposition and effective n, SuperPlot graph |
| **Correlation** | Pearson with 95% CI, Spearman, regression line with confidence band |
| **Volcano plot** | From replicates (per-row t test, log₂FC, Benjamini-Hochberg FDR) or from precomputed fold changes and P values |
| **Survival** | Kaplan-Meier curves, median survival, log-rank and Gehan-Breslow-Wilcoxon tests, hazard ratio |
| **Figure** | Multi-panel figures with panel letters, journal column widths (8.5, 11.4, 17.4 cm), uniform font size and font across panels; export to TIFF (600 dpi), PNG, and SVG/PDF with editable text |

Other features:

- **Exact P values** for Mann-Whitney (smaller group up to 100 values), Friedman (small and medium tables)
  and Spearman (up to 9 pairs), also in the presence of ties, as in Prism. The results table always states
  whether a P value is exact or approximate.
- **Plain-language interpretation** of every result: differences with 95% confidence intervals in the units
  of the data, effect sizes (Hedges g, d_z, rank-biserial r, η²), and a correct reading of non-significant
  results ("not significant" does not mean "no effect").
- **Design checks** that flag common mistakes: n = 2 groups, nonparametric tests that cannot reach
  significance with the given sample sizes, a row-normalized control used as a group, technical replicates
  counted as biological ones.
- **Normalizations**: percent of control, fold change, log₂ fold change, by control mean or row by row.
- **Projects** saved as readable JSON files (`.statlab`); results are recomputed from the data when a
  project is reopened. Automatic backup of the last five sessions.
- **Interface in English and Italian**, switchable from the sidebar. Saved projects do not depend on the
  interface language.
- Excel and CSV import, pasting directly from Excel (including comma decimal separators), Excel export
  of all results.

## User guide

StatLab includes a step-by-step guide for first-time users, in the **❓ Guide** section of the app: one
chapter for each section, with example data to copy and paste, how to read every line of the results,
common mistakes, and a glossary. It is available in English and Italian, following the interface language.
The chapters are Markdown files in the [`guida`](guida) folder ([English](guida/en), [Italian](guida/it))
and can also be read here on GitHub.

## Installation

1. Install **Python 3.11 or later** from <https://www.python.org/downloads/>.
   On Windows, tick **"Add python.exe to PATH"** in the first screen of the installer.
2. Download this repository (green **Code** button, then **Download ZIP**) and extract it wherever you like.

### macOS: create a StatLab app (recommended)

1. Double-click `Crea app StatLab (Mac).command` (once only). The first time, macOS asks for confirmation
   in System Settings > Privacy & Security > "Open Anyway".
2. `StatLab.app` appears in the folder: drag it to the Dock or to Applications.
3. Click the icon: StatLab opens in your browser, without a Terminal window.

If you move the StatLab folder, repeat step 1.

### Windows

Double-click `Avvia StatLab (Windows).bat`.

### Linux: add StatLab to the applications menu (recommended)

1. Make sure Python 3.11 or later is installed, with the `venv` module. On Debian and Ubuntu:
   `sudo apt install python3 python3-venv`.
2. Once only, open a terminal in the StatLab folder and run:

   ```bash
   bash "Crea icona StatLab (Linux).sh"
   ```

   It installs the required libraries and adds StatLab, with its icon, to the applications menu
   (freedesktop standard: GNOME, KDE, Xfce, Cinnamon and others).
3. Click the StatLab icon: StatLab opens in your browser, without a terminal window.
   To quit it, right-click the icon and choose **Quit StatLab**.

If you move the StatLab folder, repeat step 2. To run StatLab from a terminal window instead, use
`bash "Avvia StatLab (Linux).sh"` and close the window to quit.

### From the command line (any system)

```bash
pip install -r requirements.txt
streamlit run app.py
```

The first launch downloads the required libraries and takes a few minutes; later launches take a few
seconds. StatLab opens at <http://localhost:8501>.

## Quick start

1. Open the **Columns** section and paste a block copied from Excel, header row included, into the paste box.
2. Choose the **experimental design** (independent groups, paired data or repeated measures, or comparison
   with a theoretical value) and the **data distribution** (Gaussian or not).
3. Read the results table, the interpretation box and the graph; download the figure or add it to a
   multi-panel figure.

Every section has a **Load the example** button with a small invented dataset.

## Validation

The `tests` folder contains 220 automated tests (`.github/workflows/tests.yml`). They run automatically on
Linux at every change to the code, and on macOS once a week.

- **NIST Statistical Reference Datasets** (`tests/test_nist.py`): 34 datasets with certified values for
  ANOVA, univariate statistics, linear and nonlinear regression. StatLab reproduces 12-15 significant digits
  on low-difficulty datasets, 8-10 on average-difficulty ones, and 6-10 on the parameters of all 13
  nonlinear regression problems, including the high-difficulty ones. Per-dataset details are in
  `tests/NIST_rapporto.txt`. Two documented limitations: SmLs07-09 (3-4 correct digits, because the data
  have 13 significant digits and are rounded when read in double precision) and BoxBOD, which does not
  converge from the first NIST starting point but does from StatLab's automatic starting values.
- **Published analyses of public datasets** (`tests/test_dati_pubblici.py`): seven analyses on classic R
  datasets (sleep, PlantGrowth, ToothGrowth, InsectSprays, RoundingTimes, aml, Puromycin) compared with
  the published R output.
- **GraphPad Prism** (`tests/test_prism.py`): results of the exercises of the Babraham Institute course
  "Introduction to Statistics with GraphPad Prism", including Mann-Whitney with ties, Spearman, Friedman
  with Dunn and repeated-measures ANOVA with Dunnett. The course data are not included in this repository
  (see [Third-party data](#third-party-data-used-in-the-tests)): the test downloads them from the Babraham
  website and is skipped if they cannot be obtained.
- **Reference libraries** (`tests/test_validazione.py`): comparison with scipy, statsmodels,
  scikit-posthocs and pingouin.
- **Data entered by the user** (`tests/test_dati_inseriti.py`): cells that are not numbers ("n.d.", "<0.1",
  Excel errors, percentages, text) are reported by column and row instead of being silently dropped, and
  ambiguous values such as "1,234" are flagged. These tests cover how the program reads what a user types or
  pastes; usability with real, untidy datasets still has to be assessed by people using the program.

To run the tests:

```bash
pip install -r requirements-test.txt
python -m pytest tests -q
```

Note: for the Friedman test on 22 subjects (RoundingTimes), StatLab reports the exact permutation P value
(0.00315), whereas R's `friedman.test` reports the χ² approximation (0.0038). The test statistic is identical.

As with any software, for work intended for publication it is prudent to check the key analysis with a
second program.

## Current limitations

Three-way ANOVA, multiple regression, confidence bands on nonlinear curves, global fits with shared
parameters and import of Prism `.pzfx` files are not yet available.

## Getting help and contributing

- **Bugs and questions:** open an [issue](../../issues). For a numerical discrepancy, please include the
  data and the result obtained with another program.
- **Contributions:** see [CONTRIBUTING.md](CONTRIBUTING.md).
- **Support:** StatLab is maintained by a single developer on a best-effort basis. Issues are usually
  answered within two weeks.

## Third-party data used in the tests

- `tests/nist/`: NIST Statistical Reference Datasets, National Institute of Standards and Technology
  (<https://www.itl.nist.gov/div898/strd/>), a work of the U.S. Government.
- `tests/dati_pubblici/`: datasets distributed with R (packages `datasets` and `survival`), from their
  original publications as cited in the R documentation.
- `tests/test_prism.py`: Prism results from the Babraham Bioinformatics course
  "Introduction to Statistics with GraphPad Prism" by Anne Segonds-Pichon
  (<https://www.bioinformatics.babraham.ac.uk/training.html>). The course data are distributed under a
  Creative Commons non-commercial licence and are therefore **not** redistributed here: the test downloads
  them at run time into `tests/.dati_babraham/` (excluded from the repository), or reads a local copy
  indicated by the environment variable `STATLAB_BABRAHAM_ZIP`.

## How to cite

If you use StatLab in your research, please cite it:

> Benelli, D. StatLab: free, open-source statistics and graphing for the biology lab. Zenodo.
> https://doi.org/10.5281/zenodo.24747160

This DOI always points to the latest version; each version also has its own DOI, listed on the
[Zenodo record](https://doi.org/10.5281/zenodo.24747160). The **Cite this repository** button on the right
of the GitHub page gives the reference in APA and BibTeX format, from the [CITATION.cff](CITATION.cff) file.

## Development and AI assistance

StatLab was designed by Dario Benelli and developed with the assistance of Claude Opus 5.5 (Anthropic) for
writing code, documentation and translations. All design decisions, including the choice of statistical
methods, were made or approved by the author, and every result is checked against independent references
(see [Validation](#validation)).

## License

Copyright (C) 2026 Dario Benelli

StatLab is free software: you can redistribute it and/or modify it under the terms of the
GNU Affero General Public License as published by the Free Software Foundation, version 3.

StatLab is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the
implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the [LICENSE](LICENSE) file
for details.
