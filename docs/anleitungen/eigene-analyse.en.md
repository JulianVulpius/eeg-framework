# Building your own analysis – short guide

## What is the analysis builder?

In the analysis builder you put an evaluation together from **blocks**, from top to bottom. Under every block a small table shows what the step made of the data.

![An analysis in the builder: blocks from top to bottom, the result under each](../bilder/en/analyse-baukasten.png)

The builder **describes** the data (number, mean, spread), draws charts and runs the common **tests** (t tests, rank tests, ANOVA, chi-squared, Cronbach's alpha). Everything beyond that is done with the CSV file, e.g. in JASP.

## The first analysis in five steps

1. Open **Analysis builder** in the menu, then **New analysis**.
2. Choose a **template**, e.g. *Questionnaire per group and appointment*, give it a name and create it.
3. In the first block **Data** choose the study. The table appears below: one row per session, one column per question.
4. In the block **Summarise** choose which value is summarised. Below appear number, mean and spread per group.
5. The block **Chart** shows the result as a picture. **Result as CSV** saves the last table, **Save as report** the whole analysis in one file to pass on and to print.

Every change is saved by itself.

For practice: the tour **Build your own analysis** (**?** at the top right → *Tours*). Without a measurement of your own: the practice templates under **New analysis** – *Join a questionnaire and a measurement*, *Alpha with eyes closed* and *Comparing stimuli* calculate with invented data.

## The blocks

| Block | What it does |
| --- | --- |
| **Data** | Where the numbers come from: questionnaire, heart rate, EEG band power (one band or all), recordings an add-on calculates with, a file read by an add-on, or invented practice data |
| **Filter rows** | Keep only rows that meet a condition, e.g. only one group – or *without outliers* |
| **Choose columns** | Keep only the columns you need, and rename them if you like |
| **Calculate a new column** | Mean or sum of several columns (e.g. a scale score), difference, ratio, reversing, z-score, rank, change from rest, making classes, recoding, marking outliers |
| **Reshape** | *Wide*: one row per person, one column per condition. *Long*: several columns stacked. *Unpack a list*: the single values of an add-on as rows |
| **Summarise** | Per group: number, mean, standard deviation, median, minimum, maximum – or the relationship of two columns per group |
| **Join** | Add the columns of a second table, e.g. the answers of the questionnaire to every measurement – also the result of another analysis |
| **Sort** | Order the rows by a column |
| **Chart** | Bars, line, box plot, means with error bars, histogram or scatter plot (with correlation); below it **Save as picture** |
| **Test** | Check whether groups differ, whether something changed from before to after, or whether two features are related – see “Which test fits?” |
| **Add-on** | An additional block from a file, e.g. written by an AI |

**+ Add a block** adds a block, ↑ and ↓ change the order, the cross removes it.

## Frequent tasks

**Calculating a scale score.** Block *Calculate a new column*, calculation *Mean of several columns*, tick the questions of the scale. If an answer is missing, the value stays empty. If it should be calculated anyway, enter how many answers must be there at least.

**Bringing questionnaire and measurement together.** Choose the heart rate or the EEG as *Data*, then the questionnaire as the second table in the block *Join*. The app joins by the session.

**Comparing distributions.** Block *Chart*, kind *Box plot*. It needs the single rows, so use it before summarising.

**Showing a relationship.** Block *Chart*, kind *Scatter plot*, choose two columns with numbers. Below it is the correlation r: near 0 = no straight-line relationship, near 1 or −1 = a strong one. It does not say what the cause is.

**Comparing two groups.** Block *Test*, choose the value and the column with the groups. The test needs one row per person – with several rows per person use *Summarise* first. The result is written as a sentence, with p and the effect size d.

**Comparing the same people in two conditions.** First *Summarise* per person and condition, then *Reshape → Wide* (one column per condition), then *Test → The same people twice*. This is how the template *Alpha with eyes closed* calculates.

**Leaving out disturbances.** In the block *Data* (EEG) enter the word of the markers at *Leave out disturbances*, e.g. “Disturbance”. The time from such a marker to the next one that says “end” does not count. The template *Markers with disturbances* brings the matching keys.

## Which test fits?

| The question | Test |
| --- | --- |
| Two groups of different people, measured values | Welch t test |
| Two groups, but ranks, short scales or skewed values | Mann-Whitney U test |
| The same people twice, measured values | paired t test |
| The same people twice, ranks or skewed values | Wilcoxon test |
| More than two groups | one-way ANOVA – it says *that* groups differ, not which ones |
| One group against a fixed value, e.g. against 0 | one-sample t test |
| Two features with categories, e.g. group and yes/no | chi-squared test |
| Do the questions of a scale fit together? | Cronbach's alpha |

Every test needs **one row per person**. Several tests in one analysis raise the risk of a chance finding – the builder points it out.

## When something does not work

| Problem | Solution |
| --- | --- |
| There is a red message under a block | It says what is missing, mostly a choice. The blocks below wait that long. |
| "The column does not exist here (any more)" | A block above has removed it. Choose the column again or change the block above. |
| The table is empty | Does the study have sessions yet? Does a block filter too strictly? |
| "The second table has several rows" when joining | Choose an appointment for the second table or swap the tables: the measurement as *Data*, the questionnaire added. |
| You want to change a colleague's analysis | Only the person who created it can. **Save as my own copy** gives you your own. |

In detail: manual, chapter 7a (**F1** key in the analysis builder).
