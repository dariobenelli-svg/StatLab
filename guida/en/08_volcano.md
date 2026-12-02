# 🌋 Volcano plot: many genes or proteins

Use this section when you compare **two conditions** across **hundreds or thousands of variables** at once: genes in a transcriptomics experiment, proteins in proteomics, metabolites. The volcano plot shows in a single graph the size of the change (X axis, log₂ fold change) and its statistical evidence (Y axis, minus log₁₀ of P). The variables that change a lot and reliably sit at the top right and top left.

### Two ways to use it

In **🧮 Analysis**, under **What does the table contain?**, choose:

- **Replicate values of the two groups**: you paste the raw data (one column per replicate) and StatLab computes fold change, P and adjusted P for each row.
- **Fold change and P already computed**: you paste the output of another program (DESeq2, limma, Perseus…) that already contains log₂ fold change and P, and StatLab draws the graph.

### How to arrange the data (replicates)

One row per gene or protein; the first column contains the names, then the replicates of the control and those of the treated group:

| Gene | Control 1 | Control 2 | Control 3 | Treated 1 | Treated 2 | Treated 3 |
|---|---|---|---|---|---|---|
| G0001 | 808553 | 1039838 | 710666 | 2816384 | 2640697 | 2639110 |
| G0002 | 1138295 | 1129797 | 1042687 | 2527360 | 3277113 | 2965821 |
| … | … | … | … | … | … | … |

### Example

1. Press **📋 Load the example**: 1500 genes, three replicates per group, raw intensities.
2. In **🧮 Analysis** keep **Replicate values of the two groups**. Check:
   - **Column with the names**: Gene;
   - **Replicates of the reference group (control)** and **Replicates of the compared group (treated)**: StatLab splits the columns in half, but check that they are right;
   - **Values are already on a log₂ scale**: leave it off for raw intensities; turn it on if your data are already log₂ (for example many proteomics outputs);
   - **Test for each row**: **Welch's t** (default), **Student's t**, or **Paired t** if each treated replicate corresponds to a control replicate (same culture, same animal).
3. Set the thresholds: **|log₂FC| threshold** = 1 (that is, a doubling or a halving) and **P threshold** = 0.05.
4. Keep **Use the adjusted P (FDR, recommended)** on.

StatLab reports how many genes are **Up** (38), **Down** (28) and **Analyzed** (1500). The **Significant** table lists the genes beyond the thresholds, with log2FC, P, adjusted P (BH) and outcome. **⬇️ Download results in Excel** saves the significant genes and the full table.

### Why the adjusted P

With 1500 tests, even if no gene really changed, about 75 would have P < 0.05 by pure chance (5% of 1500). The **P adjusted with the Benjamini-Hochberg method** controls the **FDR** (false discovery rate): with a threshold of 0.05, about 5% false positives are expected among the genes declared significant. If you turn off the adjusted P, StatLab warns you about exactly this.

### The graph

- **Label the most significant**: writes the names of the top N genes (by P). All the requested labels are shown; if they get crowded, increase the size of the graph.
- **Also label these names (comma-separated)**: to highlight your genes of interest even if they are not among the most significant.
- The colors of **Up**, **Down** and **Not signif.** can be changed.

### Common mistakes

- **Only two replicates per group.** The per-row t test estimates the variability from two values: the list of significant genes is unreliable. You need at least 3 biological replicates, better 4 or more. StatLab flags this.
- **Data already in log₂ treated as raw** (or vice versa): the fold changes come out absurd. Check the "Values are already on a log₂ scale" box.
- **Zero or negative values**: they cannot be log-transformed and are excluded.
- **Using the unadjusted P** to declare a list of genes significant.
- For RNA-seq raw counts, dedicated tools (DESeq2, edgeR) model the data better: in that case paste their output with the **Fold change and P already computed** option.
