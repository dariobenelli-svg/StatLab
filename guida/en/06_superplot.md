# 🧫 SuperPlot: many cells per experiment

Use this section when you measure **many units** in each experiment: cells under the microscope, fields, nuclei, wells, flow cytometry events. It is a very frequent situation, and also the one in which the analysis most often goes wrong.

### The problem: cells are not independent replicates

Imagine performing three experiments, and in each one measuring 40 control cells and 40 treated cells. You have 120 cells per condition, but **only 3 independent experiments**. Cells from the same experiment resemble each other: same plate, same day, same reagents, same microscope settings.

If you analyze the 120 cells as if they were 120 independent replicates, the test believes it has much more information than you really have, and the P value comes out much smaller than it should. This is called **pseudoreplication**: it is one of the most common mistakes in cell biology papers, and reviewers look for it.

The **SuperPlot** solution (Lord et al., J Cell Biol 2020) is simple: the test is run on **a single measurement per experiment**, the mean (or median) of its cells. This way n is the number of experiments. The graph, however, shows all the cells, colored by experiment, together with the means of the experiments.

### How to arrange the data

One row for each single measurement (cell, field, well), with three columns:

| Condition | Experiment | Intensity per cell |
|---|---|---|
| Control | Exp 1 | 1.872 |
| Control | Exp 1 | 2.057 |
| … | … | … |
| Treatment A | Exp 3 | 4.512 |

This is the format in which data usually come out of ImageJ/Fiji or the flow cytometer: you only need to add the columns with the condition and the experiment.

### Example

1. Press **📋 Load the example**: three conditions (Control, Treatment A, Treatment B), three experiments, 40 cells per condition in each experiment, 360 rows in total.
2. In **🧮 Analysis** check that the three columns are assigned correctly: **Condition**, **Biological replicate** (here "Experiment") and **Measured value**.
3. **Summary of each replicate**: **Mean** (default) or **Median**. The median is more robust if some experiments contain abnormal cells.
4. **Each replicate contains all conditions (paired test)**: it is on, because each experiment contains all three conditions. In this case the paired test is the correct one: the conditions of the same experiment were handled in parallel and are not independent.

The test performed is "Repeated-measures one-way ANOVA, on the means of the biological replicates": P = 0.0323. The design checks remind you that n = 3 experiments per condition, not 120 cells.

In the multiple comparisons, Treatment B versus Control is significant (P = 0.029). Treatment A versus Control is not (P = 0.072), even though its mean difference is larger: the effect of A changes a lot from one experiment to another, and with three experiments this variability weighs heavily. This is important information, which the per-cell analysis would have hidden.

### What would happen if cells were treated as independent

Open the **⚠️ What would happen if each cell were treated as independent** box. With all 360 cells, the same ANOVA would give P < 0.0001. StatLab shows it in red precisely to say that **this P is wrong**.

The **Partition of variability** table explains why. The **intra-replicate correlation (ICC)** measures how much cells from the same experiment resemble each other. Here it is 0.06: it looks small, but with 40 cells per experiment it is enough to make the 360 cells worth about 106 independent measurements, not 360. And to compare the conditions, what counts is the number of experiments, not the number of cells.

### The graph

The SuperPlot shows:

- **small dots**: the individual cells, colored by experiment;
- **large symbols**: the mean (or median) of each experiment, in the same color as its cells;
- **line and bars**: the mean and variability of the experiments, that is, of the data used in the test.

With the paired test, the large symbols of the same experiment are joined by a line. Under **More options** you can adjust the size and transparency of the cells: with thousands of cells it is best to make them small and more transparent.

### Common mistakes

- **Using the Columns section with all the cells.** This is exactly the pseudoreplication to avoid.
- **Confusing technical and biological replicates.** A biological replicate is an independent experiment (different days, different cultures), an animal or a patient. Two slides from the same experiment are technical replicates.
- **Only two experiments.** With n = 2 the test on the replicates has very little power. Three experiments are the minimum; more is better.
