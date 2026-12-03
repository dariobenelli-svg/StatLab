# 🚀 Getting started

StatLab runs the most common statistical analyses of a biology lab and prepares graphs for a paper. You do not need to know how to program: you paste your data, answer two or three questions about the design of the experiment, and the program chooses the test, runs it, explains the result in plain words and draws the graph.

Your data stay on your computer. StatLab opens in your web browser, but it works only locally: nothing is sent over the network.

### The screen

**At the top** are the buttons of the sections. Each section corresponds to one type of data:

| Section | When to use it |
|---|---|
| 🧭 Choose the analysis | You are not sure which test to use: a few questions about the experiment, and StatLab suggests the analysis, explains why and opens the right section already set up |
| 🔢 Columns | Comparing groups: a control against one or more treatments |
| 📉 XY and curves | Dose-response, kinetics, standard curves |
| 🧩 Grouped | Two factors together, for example time and genotype |
| 🧫 SuperPlot | Many cells or wells in each experiment |
| 🔗 Correlation | Two measurements made on the same samples |
| 🌋 Volcano plot | Hundreds or thousands of genes or proteins |
| ⏳ Survival | Time until an event (Kaplan-Meier curves) |
| 🖼️ Figure | Combining several graphs into one figure with panels A, B, C |
| ❓ Guide | This guide |

**Inside each section** there are always three tabs, to be used in order:

1. **📋 Data**: enter the values.
2. **🧮 Analysis**: choose the experimental design and read the results.
3. **📈 Graph**: customize the graph and download it.

**On the left**, in the sidebar, are the interface language and the commands to save and reopen your work (chapter "Projects and saving").

### Your first example in two minutes

The quickest way to understand StatLab is to try it with the example data.

1. Open the **🔢 Columns** section.
2. In the **📋 Data** tab the table is empty. Press **📋 Load the example**: four columns appear, Control, Treatment A, Treatment B and Treatment C, with five or six values each.
3. Open the **🧮 Analysis** tab. StatLab has already chosen a test: the blue box reads "Test performed: Ordinary one-way ANOVA". Right below is the P value, followed by a green box with the conclusion.
4. Scroll down: the **💡 Interpreting the data** box explains each comparison in words, for example "Treatment B is higher by 1.172".
5. Open the **📈 Graph** tab: there is already a bar graph with the individual points and the significance asterisks. Below the graph are the buttons to download it.

Every section has its own **📋 Load the example** button. Trying them all is the best way to see what the program can do.

### Entering your own data

There are three ways, all in the **📋 Data** tab.

**1. Paste a block copied from Excel (recommended).**

1. In Excel select the data **including the header row** (the names of the groups) and copy with Cmd+C (Mac) or Ctrl+C (Windows).
2. In StatLab open the **📥 Import from Excel/CSV, paste or change the columns** box (with an empty table it is already open).
3. Paste into the box on the right, **"Or paste here a block copied from Excel, including the header row"**.
4. Click outside the box, then press **Use the pasted data**.

Try it with this block: move the mouse over it, press the copy icon at the top right and paste it into the 🔢 Columns section.

```text
Control	Treated
12.1	15.3
10.8	14.1
13.5	16.8
11.2	13.9
12.9	15.7
11.7	16.2
```

**2. Upload a file.** In the same box, on the left, you can choose an Excel (.xlsx) or CSV file and press **Use the uploaded file**. StatLab reads the first sheet: the first row must contain the column names.

**3. Type or paste directly into the table.** You can type into the cells as in a spreadsheet and add rows at the bottom. Note: if you paste with Cmd+V directly into the table, only the values come in, not the headers. For the column names use method 1, or the field described below.

**A few useful rules:**

- A **decimal comma** is fine: 1,25 and 1.25 are read the same way.
- **Empty cells** are simply ignored: groups can have different sizes.
- To **rename, add or remove columns** use the "Column names, separated by semicolons" field and then **Apply the column names**.
- **Clear the table** deletes the values but keeps the column names.

### Reading the results: what you always find

In every **🧮 Analysis** tab the results follow the same order:

1. **The test performed**, in the blue box. StatLab chooses it from the answers you gave.
2. **The P value**, in large type, with the asterisks. Next to it, a green box if the result is significant, a blue one if it is not.
3. **🛡️ Experimental design checks**: warnings about the most common problems, such as groups that are too small or technical replicates counted as biological ones. They do not block the analysis; they are a second pair of eyes.
4. **💡 Interpreting the data**: the result explained in words, with the differences in the units of your data and their confidence interval.
5. **The tables** with all the numbers, to report in the methods or in the figure legends.
6. The **⬇️ Download results in Excel** button, which saves all the tables in a single file.

If a term is unclear (P, confidence interval, effect size), you will find it explained in the "Glossary" chapter.
