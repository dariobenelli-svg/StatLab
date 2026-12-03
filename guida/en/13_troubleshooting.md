# 🛠️ Troubleshooting

**I pasted the data into the table but the columns are still called "Group A", "Group B".**
Pasting directly into the table brings in only the values. To get the headers too, paste into the **"Or paste here a block copied from Excel…"** box, click outside the box and press **Use the pasted data**. Alternatively, rename the columns with the **Column names, separated by semicolons** field and **Apply the column names**.

**In the Analysis tab I read "First enter the data in the 📋 Data tab".**
The table is empty. Enter the data, or press **📋 Load the example** to try.

**A number is not read, or a column does not appear among the groups.**
Check that the cells contain only numbers: no units ("12 mg"), symbols ("12%") or values such as "<0.1". A decimal point is fine, and so is a decimal comma. Empty cells are ignored.

**A yellow warning appears below the table: "Column …: cells excluded from the analysis…".**
StatLab found cells that do not contain a number and lists them with their row number: for example "n.d.", "<0.1", an Excel error such as "#DIV/0!" or some text. Those cells are excluded from the analysis, so the test is computed on fewer values than you see. Fix the cells in the table (or in the original spreadsheet) and the warning disappears. While there are warnings, the same reminder also appears above the results in the 🧮 Analysis tab. Entries that mark a missing value ("n.d.", "NA", "-") are treated as empty cells and reported in a blue note.

**The warning says that a value "can be read in two ways".**
A number such as "1,234" can be a decimal (one point two three four, written with a decimal comma) or one thousand two hundred thirty-four. StatLab reads it as a decimal, and reports it when the same column also contains whole numbers or decimals written with the other separator, that is, when thousands are plausible. If you meant thousands, write the number without a separator (1234).

**"At least two columns with values are needed."**
To compare groups you need at least two columns with numbers. Also check the **Groups to analyze** menu: groups you remove there are neither analyzed nor drawn.

**The paired test excluded some rows.**
Paired data need complete values in each row: a row with an empty cell has no partner and is excluded. StatLab tells you how many rows it excluded.

**"The fit does not converge".**
The chosen curve cannot fit the data. The most common causes are the wrong model (for example dose-response for linear data), too few points, X on the wrong scale (concentrations already in log₁₀ declared as concentrations, or vice versa), or data that do not reach the plateaus.

**The EC50 has a huge confidence interval.**
The concentrations do not cover the curve well enough: points are missing on the upper or lower plateau. Add concentrations, or consider the standard-slope model (Hill = ±1), which estimates one parameter fewer.

**The volcano plot is empty or the fold changes look odd.**
Check the **Values are already on a log₂ scale** box and the assignment of the replicates to the two groups.

**I changed the data but the panel in the Figure is still the old one.**
This is intended: each panel is a copy of the graph at the moment you added it. Add it again and remove the old panel with 🗑️.

**I closed the browser without saving.**
Reopen StatLab and look at the **↩️ Recent sessions (saved automatically)** box in the sidebar.

**The result differs from that of another program.**
Check that the test is the same (paired or not, Welch or Student, which post hoc test, one or two tails). Some differences are legitimate: for example, with small samples StatLab computes exact P values for Mann-Whitney, Spearman and Friedman, as Prism does, whereas other programs use approximations. If the difference remains, please report it: comparisons with other programs are valuable for improving StatLab.

**A final piece of advice.** For work to be published, it is wise to check at least the key analysis with a second program. StatLab has been verified on reference data (NIST, public datasets, Prism results), but it is always good practice.
