# 🧭 Choosing the test

In StatLab you do not choose the test by name: you answer a few questions about your experiment and the program runs the appropriate test. These are the questions, in the order in which it is useful to ask them.

The same questions, as multiple choice, are on the start page **🧭 Choose the analysis**. The questions change according to the previous answers: for example the one about comparisons appears only with more than two groups. At the end StatLab suggests the analysis, explains why, lists the alternatives and the caveats (technical replicates, few experiments), shows what the data table must look like, with an example built on your answers and an empty Excel template to download, and opens the right section with the settings already chosen. With three factors it asks whether the third is a context (for example the cell line) or a treatment: in the first case it suggests one two-factor analysis per level. Counts in categories and true three-factor designs are not yet covered, and the page says so.

### 1. What kind of data do I have?

| My data are… | Section |
|---|---|
| One measurement per sample, in two or more groups (control, treatment A, treatment B) | 🔢 Columns |
| A response measured at several doses, concentrations or times, to be described by a curve | 📉 XY and curves |
| Groups defined by two factors together (for example genotype and time) | 🧩 Grouped |
| Many cells, fields or wells measured in each experiment | 🧫 SuperPlot |
| Two different measurements made on the same samples, and I want to know whether they go together | 🔗 Correlation |
| Hundreds or thousands of genes or proteins compared between two conditions | 🌋 Volcano plot |
| The time until an event (death, relapse, onset of a symptom) | ⏳ Survival |

### 2. Are the measurements independent or paired?

This is the most important question, and the most often overlooked.

- **Independent groups**: each value comes from a different subject or sample, and there is no link between a value of the control and a value of the treated group. Example: 6 control mice and 6 treated mice.
- **Paired data or repeated measures**: the values are linked in pairs (or sets). Examples: the same patient before and after therapy; the same experiment in which you treated a control well and a treated well in parallel; the same animal measured at 0, 24 and 48 hours.

Why does it matter so much? If each experiment has a different baseline (which happens almost always with western blots, qPCR and cell cultures), the paired test compares each treated sample with **its own** control and removes the variability between experiments. The "Columns" chapter shows an example in which the same data give P = 0.063 with the test for independent groups and P = 0.001 with the paired test.

The choice must be based on **how you did the experiment**, not on the P value it produces.

### 3. Do the data follow a Gaussian distribution?

- **Gaussian (parametric test)**: the values are distributed in a bell shape around the mean. This is the case for many continuous measurements: weights, concentrations within a narrow range, reaction times. Parametric tests (t, ANOVA) are more powerful.
- **Non-Gaussian (nonparametric test)**: skewed distributions, outliers, ordinal scores (for example a scale from 1 to 5). Nonparametric tests (Mann-Whitney, Kruskal-Wallis, Wilcoxon, Friedman) use ranks instead of values.

How to decide? In the **🧮 Analysis** tab open **📊 Descriptive statistics and normality check**: a "Shapiro-Wilk P" below 0.05 suggests that a group is not Gaussian. With few values (fewer than 8 per group), however, this test can hardly ever tell you anything: what you know about the measurement also matters. Densitometry, fold changes and concentrations spanning several orders of magnitude are often skewed; the logarithm often makes them Gaussian (see "Normalization" in the "Columns" chapter).

A practical warning: with few values, nonparametric tests may be unable to give P < 0.05, whatever the data. For example, a Mann-Whitney test with 3 values per group never goes below P = 0.1, and a one-sample Wilcoxon test with fewer than 6 values cannot reach 0.05. StatLab flags this in the design checks.

### The summary table

| Situation | Gaussian data | Non-Gaussian data |
|---|---|---|
| 2 independent groups | t test (Welch if the variances differ) | Mann-Whitney |
| 2 paired groups | Paired t test | Wilcoxon |
| 3 or more independent groups | One-way ANOVA with Tukey, Dunnett, Šidák… (Welch and Games-Howell if the variances differ) | Kruskal-Wallis with Dunn |
| 3 or more conditions on the same subjects | Repeated-measures ANOVA (Geisser-Greenhouse) | Friedman with Dunn |
| Each group against a fixed value (for example 100%) | One-sample t test | Wilcoxon signed-rank test |
| 2 factors (for example time and genotype) | Two-way ANOVA | Not available |
| 2 factors, with repeated measures | Two-way repeated-measures ANOVA | Not available |
| 2 factors, a few comparisons decided before the experiment | Planned comparisons (paired or Welch t, Holm correction over the chosen comparisons only) | Rank-based check (Wilcoxon or Mann-Whitney) |
| Does the effect of one condition change between two levels of the other factor? | Test of the difference between the two effects | |
| Dose-response, kinetics, calibration | Linear or nonlinear regression | |
| Relationship between two measurements | Pearson correlation | Spearman correlation |
| Many cells per experiment | Test on the means of the experiments (SuperPlot) | Test on the medians of the experiments |
| Thousands of genes or proteins | Volcano plot: t test per row and FDR | |
| Time to event | Kaplan-Meier and log-rank | |

### Which multiple comparison (post hoc)?

With three or more groups, the overall test (ANOVA or Kruskal-Wallis) only tells you whether **at least one** group differs. To find out **which ones**, you need multiple comparisons. StatLab offers them in the **Multiple comparisons (post hoc)** menu:

- **Tukey (all pairs)**: if you are interested in every pair of groups.
- **Dunnett (each vs control)**: if you are only interested in comparing each treatment with one control. It makes fewer comparisons, so it is more powerful. Then choose the group in the **Control group** menu.
- **Šidák** or **Holm-Šidák**: for a set of comparisons; Holm-Šidák is slightly more powerful.
- **Bonferroni**: the most conservative.
- **Games-Howell**: when the variances of the groups differ (Welch ANOVA).
- **Dunn**: after nonparametric tests.

Decide which comparisons you are interested in **before** looking at the results: this is what reviewers and journals ask for.

### Planned comparisons: when instead of all comparisons

If the hypothesis concerns a few precise comparisons, decided before the experiment (for example gene A against the empty vector and A+B against gene A), there is no need to compare everything with everything. In the 🧩 Grouped section you can choose only those comparisons: the correction for multiple comparisons covers only them and the power is greater. The condition is that the choice really comes before the results; choosing after seeing which comparisons turn out significant inflates false positives.

A frequent mistake: a comparison that is significant at one level (for example without drug) and not significant at the other (with the drug) does **not** show that the effect changes between the two levels. To say so you need the direct test of the difference between the two effects, which StatLab runs in the same panel and points to with a warning when it finds this situation. The details, with the graph of the ratio in each experiment and the forest plot, are in the «Grouped» chapter.

### The analysis plan: deciding before seeing the results

In the 🔢 Columns and 🧩 Grouped sections, at the top of the **🧮 Analysis** tab, there is the **«📋 Analysis plan»** panel. If you turn it on (or if you arrive from the 🧭 Choose the analysis page, which turns it on by itself), StatLab hides P values, result tables, means and graphs until you have done three things:

1. described in a few lines what you measured and what you want to find out (optional, but useful to whoever reads the plan);
2. chosen design, test, correction and any planned comparisons: the panel lists them as you go;
3. checked the plan, also by downloading it in Excel, and pressed **«✅ I accept the plan, compute the results»**.

The Excel file of the plan has four sheets: **Plan** (description, answers on the «Choose the analysis» page, settings, data fingerprint), **Data** (the table exactly as it was analysed), **Versions** and **Notes**. The fingerprint (SHA-256) is a code computed on the table: if even a single cell changes, the code changes too, so anyone can check that the analysed data are those of the plan.

If after acceptance you change the data or a setting, StatLab shows what changed and warns that the results no longer match the plan. You can record the changes as a new version: earlier ones are not deleted and remain in the «Versions» sheet. Changing your mind is allowed, but it stays on record. The accepted plan is also saved in the project (.statlab) and added as a sheet to the results Excel file.
