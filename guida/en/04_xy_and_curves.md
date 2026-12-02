# 📉 XY and curves: dose-response, kinetics, calibration

Use this section when you measure a response (Y) at several values of another variable (X), for example the concentration of a drug, the dose, the time or the concentration of a standard, and you want to describe the relationship with a curve. From the curve you obtain the numbers that matter: EC50 or IC50, half-life, doubling time, Km and Vmax, or the concentration of an unknown sample.

### How to arrange the data

- **First column**: the X values.
- **Following columns**: the Y values. Replicates of the same series go in **adjacent** columns, with the same name followed by a number.

| Concentration (nM) | Control 1 | Control 2 | Control 3 | Treated 1 | Treated 2 | Treated 3 |
|---|---|---|---|---|---|---|
| 0.1 | 5.3 | 2.8 | −2.3 | 2.9 | 4.9 | −1.2 |
| 1 | 7.1 | 9.6 | 0.8 | 5.9 | 3.1 | 5.9 |
| … | … | … | … | … | … | … |

In the **🧮 Analysis** tab, the **Replicates per series** menu tells StatLab how many adjacent columns belong to the same series. Here there are 3: the first three Y columns form the "Control" series, the other three the "Treated" series. StatLab tries to guess this by itself, but always check it.

### Example 1: two dose-response curves

1. Press **📋 Load the example**: concentrations from 0.1 to 1000 nM, two series with three replicates each.
2. In **🧮 Analysis**, the default **Model** is **Dose-response, variable slope (4 parameters)**. The equation appears below the menu.
3. In **The X values are** keep **Concentrations (I convert them to log₁₀)**: dose-response curves are fitted on the logarithm of the concentration, and StatLab does the conversion. If X is already log₁₀ in your table, choose **Already on a log₁₀ scale**.

Two tables appear for each series. The first contains the **parameters** of the curve:

| Parameter | Meaning |
|---|---|
| Bottom | The minimum level of the curve (the lower plateau) |
| Top | The maximum level (the upper plateau) |
| LogEC50 | The logarithm of the concentration that gives half the effect |
| HillSlope | The steepness of the curve; 1 is the "standard" slope |
| EC50 / IC50 | The concentration that gives half the effect: the number to report |

For Control the EC50 is 19.26 nM (95% CI from 16.49 to 22.50), for Treated 141.4 nM (from 104.6 to 191.1). It is called EC50 for a stimulation and IC50 for an inhibition: the calculation is the same.

The second table reports the **goodness of fit**: R² (close to 1 if the curve passes close to the points), the sum of squares, Sy.x (the scatter of the points around the curve, in Y units), the degrees of freedom and the points analyzed.

**Are the curves different?** With two or more series StatLab compares the curves with the **extra sum-of-squares F test**: it checks whether a single curve can describe all the data. Here P < 0.0001: the curves differ. The **💡 Interpreting the data** box also comments on the precision of the EC50: if its confidence interval spans many orders of magnitude, the estimate is unreliable, and usually points are missing on the upper or lower plateau.

In the **📈 Graph** tab, **Points** lets you show **Mean ± error** or **All replicates**. **Logarithmic X axis** is already on for dose-response curves.

### Example 2: standard curve (Bradford) and unknown samples

You measured the absorbance of six albumin standards, in duplicate, and you want the concentration of three samples. Copy and paste this block:

```text
BSA (µg/mL)	Absorbance 1	Absorbance 2
0	0.002	0.004
125	0.118	0.124
250	0.231	0.239
500	0.452	0.461
750	0.668	0.659
1000	0.881	0.893
```

1. In **🧮 Analysis**, **Replicates per series** is 2: the two absorbance columns are the same series, measured in duplicate.
2. Change the **Model** to **Straight line (linear regression)**. The dose-response model is the default: for a linear standard curve it must be changed.
3. The parameter table gives the slope and the intercept; R² = 0.99954.
4. Open **🔎 Interpolate unknown values (standard curve)** and type the absorbances of the samples, one per line:

```text
0.350
0.512
0.950
```

StatLab computes the concentrations: 387.0 and 571.5 µg/mL for the first two samples. The third gives 1070 µg/mL, but the **Within the standards?** column says "no: extrapolated": an absorbance of 0.950 is higher than that of the most concentrated standard. Outside the range of the standards the estimate can be very inaccurate, because nobody has checked that the relationship stays linear. The solution is to dilute the sample and measure it again.

For assays that are not linear over the whole range (ELISA, for example) use the 4-parameter dose-response model as the standard curve: interpolation works the same way.

### Which model to choose

| Model | When to use it | Main parameters |
|---|---|---|
| Straight line (linear regression) | Standard curves, linear relationships | Slope, intercept |
| Dose-response, variable slope (4 parameters) | Sigmoidal dose-response curves, ELISA | EC50/IC50, HillSlope, Top, Bottom |
| Dose-response, standard slope (Hill = ±1) | As above, when you have few points and expect a standard slope | EC50/IC50, Top, Bottom |
| One-phase exponential decay | Degradation of a protein or an mRNA, decay of a signal | K, half-life (ln2/K), plateau |
| Exponential association (from zero to plateau) | Binding that rises to saturation over time | Plateau, K, half-time |
| Exponential growth | Cell or bacterial growth in the exponential phase | Y0, K, doubling time |
| Michaelis-Menten | Enzyme kinetics: rate as a function of substrate | Vmax, Km |

A typical example: to measure the half-life of a protein after cycloheximide, X is the time after addition and Y the amount of protein left (often as a percentage of time zero); the model is **One-phase exponential decay** and the number to report is the **half-life**.

### Common mistakes

- **Using the wrong model.** The default model is dose-response: for a linear calibration change it to Straight line.
- **The untreated control (X = 0) in dose-response curves.** The logarithm of zero does not exist: StatLab excludes those rows from the curve fit and says so. The control is still useful, for example to express the responses as a percentage of control before pasting them.
- **Few points on the plateaus.** If the concentrations do not show the minimum and the maximum well, EC50 and HillSlope are uncertain: look at the width of their confidence intervals.
- **Interpolating outside the standards.** Look at the "Within the standards?" column.
