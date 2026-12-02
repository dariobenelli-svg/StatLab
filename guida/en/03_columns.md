# 🔢 Columns: comparing groups

This is the section you will use most often: it compares two or more groups, for example a control and one or more treatments, measured with a single variable (western blot densitometry, gene expression by qPCR, weight, cell count, enzyme activity).

### How to arrange the data

One column per group, with the group name at the top and the values one below the other.

| Control | Treatment A | Treatment B |
|---|---|---|
| 1.02 | 1.45 | 2.10 |
| 0.95 | 1.62 | 1.95 |
| 1.10 | 1.38 | 2.32 |

- Groups can have different sizes: leave the missing cells empty.
- For **paired data** (each row is the same experiment, animal or patient) the order of the rows matters: the first row of each column must belong to the same experiment, the second row to another one, and so on.

### Example 1: three treatments and a control (ANOVA)

1. In the **📋 Data** tab press **📋 Load the example**.
2. Go to **🧮 Analysis**. The default choices are **Independent groups**, **Gaussian (parametric test)** and **Equal** variances. With four groups, StatLab runs the **Ordinary one-way ANOVA**.
3. Read the result: P < 0.0001 (\*\*\*\*), so at least one group differs from the others.
4. In the **Multiple comparisons (post hoc)** menu, **Tukey (all pairs)** is selected: the "Multiple comparisons" table lists all six pairs of groups.

Now try changing the post hoc test to **Dunnett (each vs control)** and choose **Control** in the **Control group** menu. There are now three comparisons, each treatment against the control. Look at Treatment C versus Control: with Tukey P = 0.114, with Dunnett P = 0.070. Dunnett makes fewer comparisons and is therefore more powerful; choose it when you are only interested in the comparisons with the control, and make the choice before seeing the data.

**How to read the interpretation.** For each comparison you will find a sentence like this:

> **Treatment A vs Control**: Treatment A is higher by 0.5470 (95% CI from 0.3328 to 0.7612; P < 0.0001 adjusted for multiple comparisons). Effect size: Hedges' g = 4.753 (large).

- **0.5470** is the difference between the means, in the units of your data.
- **95% CI from 0.3328 to 0.7612** is the confidence interval: the true difference plausibly lies within it. If the interval does not include zero, the difference is significant.
- **Hedges' g** measures how large the difference is relative to the variability of the data (chapter "Glossary").

**The tables.** The "ANOVA table" reports the sums of squares, the degrees of freedom, F and P: these are the numbers to cite in the methods, for example "F (3, 19) = 101.9, P < 0.0001". "Descriptive statistics" (also in the expandable box **📊 Descriptive statistics and normality check**) reports N, mean, standard deviation, standard error, median and the normality test for each group.

### Example 2: two groups (t test)

Copy this block and paste it as explained in "Getting started" (paste box, then **Use the pasted data**):

```text
Control	Treated
12.1	15.3
10.8	14.1
13.5	16.8
11.2	13.9
12.9	15.7
11.7	16.2
```

With two independent groups and Gaussian data, StatLab runs the **Unpaired Student's t test**. Result: P = 0.0004. The interpretation says that Treated is higher by 3.300, with a confidence interval from 1.900 to 4.700.

If the two groups have very different variability, choose **Variances: Different (Welch correction)**. Many statisticians recommend always using Welch: it loses very little when the variances are equal.

### Example 3: paired data (why the design matters)

You performed four experiments on different days. In each one you measured a control sample and a treated sample in parallel:

```text
Control	Treated
100	130
85	108
120	150
95	118
```

1. Paste the data and go to **🧮 Analysis**.
2. With **Independent groups** the t test gives P = 0.063: not significant.
3. Now choose **Paired data or repeated measures**: the paired t test gives P = 0.0010.

What happened? The baseline changes a lot from one experiment to another (from 85 to 120), but in every experiment the treated sample is higher than its control by about 25 units. The test for independent groups mostly sees the large variability between experiments; the paired test looks at the differences within each experiment, which are very consistent.

In the graph, under **More options**, the **Connect paired points** box joins the values of the same experiment with a line. This way the reader sees the effect at once.

Remember: choose paired if **that is how the experiment was done**, not because it gives a smaller P.

### Example 4: percent of control and theoretical value

Data are often presented as a percentage of the control (or as a fold change). With the same data as in example 3:

1. In the **📋 Data** tab, below the table, you will find **Normalization**. In **Transform the data** choose **Percent of control**.
2. In **Control group** choose Control.
3. In **Reference** choose **Row by row (each experiment to its own control)**.
4. Open **See the normalized data**: the control is 100 in every row; the treated values are 130, 127.1, 125 and 124.2.

Now the control is always 100: it has no variability and cannot be compared like any other group. StatLab points this out. The correct question becomes: is the treated group different from 100?

5. In **🧮 Analysis** choose **Comparison with a theoretical value**. The **Theoretical value** is already set to 100.
6. Result: "One-sample t test against 100.0". Treated is higher by 26.57 percentage points (95% CI from 22.46 to 30.68; P = 0.0003). The control, being constant, is excluded automatically.

The other available normalizations:

- **Fold change relative to control**: the control is 1; the theoretical value becomes 1.
- **log2 fold change relative to control**: the control is 0; a doubling is 1, a halving is minus 1. It often makes fold changes, which are skewed, Gaussian.
- **log10 of the values**: for measurements spanning many orders of magnitude.
- **Relative to the mean of the control group** (instead of row by row): divides everything by the mean of the control; in this case the control keeps its variability and the groups are compared normally.

### The graph

In the **📈 Graph** tab:

- **Graph type**: **Bars + points** (the most common), **Individual points (scatter dot plot)**, **Box plot**, **Violin**, **Bars**. Many journals now ask to show the individual points: prefer Bars + points or Individual points.
- **Error bars**: **SD** (standard deviation, describes the spread of the data), **SEM** (standard error, describes the precision of the mean), **95% CI**. Always state in the figure legend which one you used.
- **Show significance on the graph**: adds the lines with the asterisks of the multiple comparisons. **Significant comparisons only** avoids cluttering the graph with "ns".
- **Color palette**: the default, Okabe-Ito, is readable also by people with color vision deficiency. In **🎨 Colors of individual groups** you can change the color of each group.
- **Width (cm)**, **Height (cm)**, **Text size**: the actual size of the figure.
- **Font**: Arial, Helvetica, Calibri, Verdana, Times New Roman or Georgia; with **Other installed font…** you can type the name of any font installed on the computer. Choose the font of the text of the paper or the one required by the journal: it applies to all the text in the graph, including subscripts and superscripts. If the font is not installed, StatLab says so and uses an equivalent font. The font is written into the SVG and PDF files, so the text stays editable in the same font.
- Under **More options**: logarithmic Y axis, label rotation, point size, Y axis limits.

Below the graph choose the format to download:

- **PNG 300 dpi**: for presentations and documents.
- **TIFF 600 dpi**: the format most often required by journals at submission.
- **SVG (editable)** and **PDF (vector)**: the text stays editable in Illustrator or Inkscape.

**➕ Add to figure** copies the graph into the 🖼️ Figure section (chapter "Figure").

### Common mistakes

- **Counting wells as replicates.** Three wells from the same experiment are technical replicates: they must be averaged and count as a single value. n is the number of independent experiments. If you have many cells per experiment, use the 🧫 SuperPlot section.
- **n = 2 per group.** With two values the variability cannot be estimated reliably; StatLab flags it.
- **Comparing a control normalized row by row as if it were a group.** Use the comparison with the theoretical value (example 4).
- **Choosing the test after seeing the P value.** The design (paired or not, which comparisons) is decided beforehand.
