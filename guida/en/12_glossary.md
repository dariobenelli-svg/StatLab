# 📖 Glossary

The words that appear in the results, explained without formulas.

**P (P value).** The probability of observing a difference at least as large as the one found, **if in reality there were no difference at all**. A small P says that the data are hardly compatible with the absence of an effect. It does not say how large the effect is, nor that the effect is important.

**Significance and asterisks.** By convention, P < 0.05 is called "statistically significant". StatLab uses the same asterisks as Prism: ns P ≥ 0.05; \* P < 0.05; \*\* P < 0.01; \*\*\* P < 0.001; \*\*\*\* P < 0.0001.

**Not significant does not mean "no difference".** It often means that the data are not enough to tell. StatLab reminds you of this in the interpretation and reports the confidence interval, which says which differences are still compatible with the data.

**95% confidence interval (95% CI).** The range of values within which the true value (of a difference, of an EC50, of a correlation) plausibly lies. It is often more informative than P: a narrow interval means a precise estimate; an interval that includes zero (or 1, for ratios) means that the result is not significant.

**Effect size.** How large a difference is, regardless of the number of samples. StatLab uses several:

- **Hedges' g**: the difference between two means divided by the standard deviation. Indicative values: 0.2 small, 0.5 medium, 0.8 large.
- **d_z**: the same idea for paired data, computed on the differences.
- **η² (eta squared)**: the proportion of the total variability explained by the groups.
- **rank-biserial r**: for nonparametric tests; it ranges from minus 1 to plus 1.

The small, medium and large thresholds are conventional: what the difference means biologically matters more.

**SD, SEM and 95% CI in error bars.**

- **SD (standard deviation)**: how much the individual values vary. It describes the data.
- **SEM (standard error of the mean)**: how precise the estimate of the mean is. It decreases as n increases.
- **95% CI**: the confidence interval of the mean.

Always state in the figure legend which one you used. Many journals prefer SD or 95% CI to the SEM.

**n, biological and technical replicates.** n is the number of **independent biological replicates**: experiments performed on different days with different cultures, animals, patients. **Technical replicates** (wells of the same sample, repeated readings, cells from the same experiment) must be averaged before the analysis or handled as in the 🧫 SuperPlot section.

**Parametric and nonparametric tests.** Parametric tests (t, ANOVA) use the values and assume a roughly Gaussian distribution. Nonparametric tests (Mann-Whitney, Wilcoxon, Kruskal-Wallis, Friedman) use ranks, that is, the order of the values, and do not make that assumption; with few data they are less powerful.

**Gaussian (normal) distribution.** The bell-shaped distribution, symmetric around the mean. The **Shapiro-Wilk** test checks whether the data depart from it; with few values it has little power.

**Paired data.** Values linked in pairs or sets: same subject, same experiment, before and after. See the "Choosing the test" chapter.

**Multiple comparisons (post hoc) and adjusted P.** When making many comparisons, the probability of finding at least one significant by chance increases. Correction methods (Tukey, Dunnett, Šidák, Holm-Šidák, Bonferroni, Dunn) take this into account: the **adjusted P** is already corrected for the number of comparisons.

**Equal or different variances.** The classic t test and ANOVA assume that the groups have similar variability. If this is not the case, the **Welch correction** (and the **Games-Howell** post hoc test) is more reliable.

**Sphericity and the Geisser-Greenhouse correction.** In repeated measures, ANOVA assumes that the differences between all pairs of conditions have the same variability. The Geisser-Greenhouse correction adjusts the test when this assumption does not hold: keep it on.

**Planned comparisons.** A few comparisons chosen from the hypothesis **before** seeing the results. The correction for multiple comparisons (for example **Holm**'s, which orders the P values from the smallest and applies a progressively less strict threshold) covers only these comparisons, so the power is greater than comparing everything with everything.

**Difference between two effects.** The test that asks whether the effect of one condition changes between two levels of the other factor (for example whether the effect of a gene differs with and without a drug). One significant and one non-significant comparison are not enough to say so.

**Geometric mean.** The mean computed on the logarithms and reported on the original scale. It is the right mean for ratios and fold changes: a doubling and a halving cancel out.

**Forest plot.** A graph with one row per comparison: the estimate (difference or ratio) with its confidence interval and a vertical line of no effect (0, or 1 for ratios). An interval that does not touch the line indicates a significant comparison.

**Interaction.** In a design with two factors, there is an interaction when the effect of one factor depends on the level of the other (for example, the treatment works in the WT but not in the KO).

**Fold change and log₂ fold change.** The fold change is the treated/control ratio: 2 means double, 0.5 means half. The log₂ fold change makes increases and decreases symmetric: a doubling is 1, a halving is minus 1, no change is 0.

**FDR (false discovery rate).** In analyses of many variables at once (volcano plot), the expected proportion of false positives among the results declared significant. The **Benjamini-Hochberg adjusted P** controls it.

**EC50 / IC50.** The concentration that produces half of the maximum effect (EC50) or half of the inhibition (IC50).

**Half-life and doubling time.** The time in which a decaying quantity halves, or a growing quantity doubles.

**Censored.** In survival analysis, a subject for whom the event was not observed until the end of their observation period.

**Hazard ratio.** The ratio between the instantaneous risks of the event in two groups: 2 means double the risk, 0.5 half the risk.

**Pseudoreplication.** Treating as independent measurements that are not (for example the cells of a single experiment). It artificially inflates significance.
