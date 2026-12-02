# 🔗 Correlation: two measurements on the same samples

Use this section when you have measured **two different variables on the same samples** and want to know whether they go together. Examples: the level of an mRNA and of the corresponding protein in the same samples; body weight and blood glucose in the same animals; the expression of two genes in the same biopsies.

### How to arrange the data

Two columns, one row per sample:

| mRNA (a.u.) | Protein (a.u.) |
|---|---|
| 3.90 | 3.41 |
| 1.66 | 1.66 |
| 1.89 | 1.47 |
| … | … |

### Example

1. Press **📋 Load the example**: 16 samples, two measurements each, called "Measurement X" and "Measurement Y" (these are the numbers of the table above).
2. In **🧮 Analysis** check **X variable** and **Y variable**.

The table reports two coefficients:

- **Pearson r = 0.9378** (95% CI from 0.8260 to 0.9786): measures how closely the points lie along a **straight line**. It assumes roughly Gaussian data.
- **Spearman ρ = 0.9367**: uses ranks instead of values and measures whether the two variables rise (or fall) together, even if not along a straight line. It is better suited if the relationship is curved or if there are outliers. With few samples (up to 9) StatLab computes the exact P; the **P computation (Spearman)** row tells you which method was used.

The value ranges from minus 1 (one rises when the other falls) to plus 1 (they rise together); 0 means no relationship. **R² = 0.8794** says that the line explains about 88% of the variability of Y. The **Line: slope** and **Line: intercept** rows describe the regression line.

The **confidence interval of r** is as important as the P value: with few samples even a high r can have a very wide interval. Here it goes from 0.83 to 0.98, so the relationship is at least moderate.

### The graph

In the **📈 Graph** tab:

- **Regression line with 95% confidence band**: the band shows where the true line plausibly lies.
- **Text on the graph**: **Pearson r and P**, **Spearman ρ and P** or **None**.
- **Point color**, axis titles and size as in the other sections.

### Correlation or regression?

Correlation asks **whether** two measurements go together, and treats them in the same way: swapping X and Y does not change r. If instead one variable is the one **you control** (the dose, the time, the concentration of a standard) and you want to predict the other, use the **📉 XY and curves** section.

### Common mistakes

- **Correlation is not causation.** Two measurements can go together because both depend on a third variable.
- **Mixing measurements from different subjects.** Each row must contain two measurements of the **same** sample.
- **A single outlier** can create or destroy a Pearson correlation: always look at the graph, and when in doubt compare with Spearman.
- **Repeated measurements of the same subject.** If the same animal appears in several rows, the rows are not independent and the P value is not reliable.
