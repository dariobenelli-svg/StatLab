# ⏳ Survival: time to an event

Use this section when you measure **how much time passes before something happens**: the death of an animal, the relapse of a tumor, the onset of a symptom, the formation of a colony. The result is the **Kaplan-Meier curves**, which show the percentage of subjects still free of the event over time.

### The key concept: censored data

The event is not always observed in every subject. An animal may still be alive at the end of the study, a patient may be lost to follow-up. For these subjects you only know that the event **had not yet happened** up to a certain time: they are called **censored**. They must not be removed, nor treated as if they had the event: the Kaplan-Meier method uses them correctly, for as long as they were observed.

### How to arrange the data

One row per subject, with three columns:

| Days | Event (1=yes, 0=censored) | Group |
|---|---|---|
| 34 | 1 | Control |
| 2 | 0 | Control |
| 64 | 1 | Treatment |
| … | … | … |

- **Time**: the observation time of each subject (days, weeks, months).
- **Event**: 1 if the event happened at that time, 0 if the subject is censored (last check without the event).
- **Group**: optional; needed to compare two or more groups.

### Example

1. Press **📋 Load the example**: 18 control animals and 18 treated animals.
2. In **🧮 Analysis** check the **Time**, **Event (1/0)** and **Group** columns.

The **Summary by group** table reports for each group the number of subjects, the events, the censored subjects and the **median survival**: the time at which half of the subjects had the event. Here 22 days in the control and 64 in the treated group.

The results table reports:

- **Log-rank test (Mantel-Cox)**: P = 0.0338. It is the standard test for comparing survival curves.
- **Gehan-Breslow-Wilcoxon test**: P = 0.0554. It gives more weight to differences at early times, when many subjects are still under observation. Decide beforehand which test to use: usually the log-rank.
- **Hazard ratio**: 2.152 (95% CI from 0.967 to 4.790). It says how many times higher the risk of the event is in the control than in the treated group, at any time. A hazard ratio of 2 means double the risk.
- **Ratio of medians**: the ratio between the median survival times of the two groups.

A detail that may surprise you: here the log-rank test is significant (P = 0.034), but the confidence interval of the hazard ratio includes 1 by a narrow margin. The two numbers are computed with different approximations, and in borderline cases they may disagree. The correct message is that there probably is an effect, but its size is estimated imprecisely. The **💡 Interpreting the data** box explains this in words.

### The graph

- **Survival as percentage**: Y axis from 0 to 100%; untick it to show the probability from 0 to 1.
- **Mark censored data**: small vertical ticks on the curves at the times of the censored subjects. Journals almost always require them.
- **Write the log-rank P on the graph**.

### Common mistakes

- **Removing censored subjects**, or counting them as events: in both cases the curve is wrong.
- **Swapping 1 and 0.** 1 is the event, 0 is censored.
- **The time must be that of each subject**, not the calendar date: for each subject, count the time from the start of their observation.
- **Crossing curves.** The log-rank test weights the whole observation period equally: if the curves cross, it may miss real differences in part of the time. Always look at the graph.
