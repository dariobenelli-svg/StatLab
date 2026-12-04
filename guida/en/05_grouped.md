# 🧩 Grouped: two factors together

Use this section when the groups are defined by **two factors** at the same time. Examples:

- genotype (WT, KO) and time (0 h, 24 h, 48 h);
- treatment (vehicle, drug) and cell line (A, B, C);
- diet (standard, high-fat) and sex (males, females).

The analysis is the **two-way ANOVA**. It answers three questions: does the first factor have an effect? Does the second factor have an effect? And above all: **does the effect of one factor change with the other** (interaction)? For example: does the KO respond to time differently from the WT?

### How to arrange the data

In **📋 Data** first choose the **Table format**.

**Prism style** (the most convenient): the first column contains the levels of the first factor, one per row; the following columns contain the groups of the second factor, each with its replicates in adjacent columns.

| Time | WT 1 | WT 2 | WT 3 | WT 4 | KO 1 | KO 2 | KO 3 | KO 4 |
|---|---|---|---|---|---|---|---|---|
| 0 h | 1.032 | 0.955 | 0.778 | 1.057 | 0.972 | 0.849 | 0.893 | 1.053 |
| 24 h | 2.031 | 1.898 | 1.682 | 2.063 | 1.542 | 1.379 | 1.254 | 1.655 |
| 48 h | 2.923 | 3.016 | 2.833 | 3.048 | 1.894 | 1.936 | 1.842 | 1.958 |

Below the table set:

- **Replicates per group**: how many adjacent columns belong to the same group (here 4);
- **Name of the second factor (the columns)**: the default name is "Group"; you can type for example "Genotype";
- **Name of the measured variable**: the default is "Value"; you can type for example "Relative expression".

The name of the first factor is the title of the first column (here "Time"). StatLab confirms what it understood: "Groups recognized (Group): WT, KO, with 4 replicates each; levels of Time: 0 h, 24 h, 48 h". Always check this line. In the examples below the second factor keeps its default name, "Group".

**Long format**: one row for each single measurement, with one column for each factor and one for the value. It is the format produced by many instruments and databases. For repeated measures add a column that identifies the subject or the experiment.

| Experiment | Time | Genotype | Value |
|---|---|---|---|
| Exp 1 | 0 h | WT | 1.032 |
| Exp 1 | 0 h | KO | 0.972 |
| Exp 1 | 24 h | WT | 2.031 |
| … | … | … | … |

In this format, in **🧮 Analysis**, you indicate which column is **Factor A (X axis)**, which is **Factor B (colors)**, which is the **Measured value** and, with repeated measures, which is the **Subject / experiment**.

### The experimental design

In **🧮 Analysis** the first menu is the **Experimental design**. There are three options, and choosing the right one matters:

1. **All measurements independent**: each value comes from a different subject or sample. Example: 24 different mice, 4 for each combination of genotype and time, sacrificed at the indicated time.
2. **Repeated measures on one factor (e.g. the same animals over time)**: each subject is measured at all the levels of one factor, but belongs to only one level of the other. Example: 4 WT and 4 KO mice, each weighed at 0, 24 and 48 hours. Time is repeated, genotype is not. StatLab asks which of the two factors is repeated.
3. **Repeated measures on both factors (e.g. each experiment has all conditions)**: each experiment contains all the combinations. Example: in each experiment you grew WT and KO cells in parallel and collected them at 0, 24 and 48 hours.

In the Prism format StatLab infers the subjects from the position of the replicates, as Prism does. With repeated measures on both factors, replicate 1 of every group and every row is the same experiment, replicate 2 another experiment, and so on. So the "WT 1" column and the "KO 1" column must come from the same experiment.

### Example: genotype and time

1. Press **📋 Load the example**: it is the table shown above.
2. In **🧮 Analysis** keep **All measurements independent**.
3. The box at the top reports the **Interaction P**: P < 0.0001.

The **ANOVA table** has one row for each effect:

- **Time**: the value changes over time (P < 0.0001);
- **Group**: WT and KO differ on average (P < 0.0001);
- **Interaction**: the effect of time is different in the two genotypes (P < 0.0001).

**How to read the interaction.** When the interaction is significant, the main effects alone can be misleading: saying "the KO is lower than the WT" is true at 24 and 48 hours, but not at 0 hours. StatLab reminds you of this with a yellow warning and points to the level-by-level comparisons.

**The multiple comparisons.** The **Multiple comparisons** menu offers "Levels of Group within each Time" (WT against KO at each time) or "Levels of Time within each Group" (the times compared with each other, separately in the WT and in the KO). Choose the one that matches your biological question. In the example:

| Comparison | Difference | Adjusted P |
|---|---|---|
| 0 h: WT vs KO | 0.014 | 0.998 (ns) |
| 24 h: WT vs KO | 0.461 | 0.0002 |
| 48 h: WT vs KO | 1.048 | < 0.0001 |

The KO starts equal to the WT and grows less over time: exactly what the interaction had signaled. The **Cell means** table reports N, mean, SD and SEM of each combination.

The **Correction** menu chooses the method for multiple comparisons (Šidák, Holm-Šidák, Bonferroni or Tukey). **Include the A × B interaction** should be turned off only if you have a specific reason to believe that there is no interaction.

**Try repeated measures.** Now choose **Repeated measures on both factors**: StatLab treats replicate 1 as experiment 1, replicate 2 as experiment 2, and so on. The test becomes "Two-way ANOVA, repeated measures on both factors", and the comparisons become paired tests within each experiment. The correct design depends on how you did the experiment, not on which P is smaller.

### Normalization

The **⚖️ Normalization (percent or fold change relative to a reference level)** box expresses the data as a percentage or fold change relative to a level of one of the two factors. For example, choosing level "0 h" of the Time factor as the reference, each value becomes a fold change relative to the 0 h of the same genotype. With repeated measures, the **For each subject/experiment** box normalizes each experiment to its own reference, as is usually done with western blots and qPCR.

### The graph

- **Graph type**: **Bars + points**, **Bars**, **Points (mean ± error)** or **Lines (mean ± error)**. Lines are best for time courses.
- **Put Group on the X axis and Time in the colors**: swaps the two factors in the graph.
- The other options (error bars, colors, significance, size) work as in the Columns section.

### Common mistakes

- **Analyzing with many one-way ANOVAs or many separate t tests.** You lose the information on the interaction and multiply the comparisons: use the two-way ANOVA.
- **Ignoring repeated measures.** If the same animals or the same experiments appear in several cells, the independent design is not correct.
- **Misaligned replicates in the Prism format.** With repeated measures, column 1 of each group must correspond to the same subject or experiment.
- **Reading only the main effects when there is an interaction.** Look at the level-by-level comparisons.

### Planned comparisons

If **before the experiment** you had decided a few specific comparisons (for example gene A against the empty vector and A+B against gene A, in each treatment), in the **🧮 Analysis** tab open **«🎯 Planned comparisons and difference between two effects»** and choose only those. Each comparison uses its own test (paired t if each experiment contains both conditions) and Holm's correction covers only the chosen comparisons: power is higher than comparing everything with everything.

Below, the test **«Does the effect of a condition change between two levels of the other factor?»** answers questions such as «is the effect of gene B different with and without drug?». One significant comparison and one non-significant are not enough to say so: this test is needed.

If the same comparison is significant at one level and not at the other, StatLab says so in a yellow warning and gives at once the direct test of the difference between the two effects. Below is the **graph of the ratio in each experiment**: one symbol per experiment (the same at every level), the geometric mean with its confidence interval and how many experiments lie above 1. It shows how consistent the effect is, better than a single P value.

Finally the **forest plot** summarises the chosen comparisons: one row per comparison, with the difference (or the ratio, if the data are logarithms) and its confidence interval, and the vertical line of no effect (0, or 1 for ratios). Significant rows are coloured. You can choose intervals **corrected like the P values** (with Bonferroni the interval uses α/m; with Holm it uses the threshold Holm applies to that comparison, so an interval that does not touch the line corresponds to a corrected P below 0.05) or **95% per comparison**, narrower but to be read without correction. A note: intervals built on Holm's thresholds agree with the corrected P values, but they are not simultaneous intervals in the strict sense; if you need simultaneous intervals, use Bonferroni. You can add at the bottom the row of the **difference between the two effects**, grey when not significant: it is the most direct way to see whether two effects that look different really are.

The rule that makes planned comparisons valid: they are chosen **before seeing the results**, from the hypothesis, and it is best to write them in the lab notebook. Choosing the comparisons after seeing which ones come out significant inflates false positives: in that case use the ANOVA's multiple comparisons.
