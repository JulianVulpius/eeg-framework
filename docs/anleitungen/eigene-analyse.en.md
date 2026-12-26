# Building your own analysis

## What is the analysis builder?

In the analysis builder you put an evaluation together from **blocks**, from top to bottom. Under every block a small table shows what the step made of the data.

![An analysis in the builder: blocks from top to bottom, the result under each](../bilder/en/analyse-baukasten.png)

The builder **describes** the data (number, mean, spread), draws charts and runs the common **tests** (t tests, rank tests, ANOVA, chi-squared, Cronbach's alpha). Everything beyond that you calculate with the CSV file, e.g. in JASP.

## The first analysis in five steps

1. Open **Analysis builder** in the menu and click **New analysis**.
2. Choose a **template**, e.g. *Questionnaire per group and appointment*, and click **Create**. You can change the name afterwards at the very top of the analysis.
3. In the first block **Data** choose the study. The table appears below: one row per session, one column per question.
4. In the block **Summarise** choose which value is summarised. Below appear number, mean and spread per group.
5. The block **Chart** shows the result as a picture. **Result as CSV** saves the last table. **Save as report** puts the whole analysis into one file that you can pass on or print.

Every change is saved by itself.

For practice there is the tour **Build your own analysis** (**?** at the top right → *Tours*). Without a measurement of your own, three practice templates under **New analysis** help, which calculate with invented data: *Practice: join a questionnaire and a measurement*, *Practice: alpha with eyes closed* and *Practice: comparing stimuli*. In the last block *Test* you choose the columns yourself.

## The blocks

| Block | What it does |
| --- | --- |
| **Data** | Sets where the numbers come from: questionnaire, heart rate, EEG band power (one band or all), recordings for an add-on, a file for an add-on or invented practice data |
| **Filter rows** | Keeps only rows that meet a condition, e.g. only one group or *without outliers* |
| **Choose columns** | Keeps only the columns you need and renames them if you like |
| **Calculate a new column** | Calculates mean or sum of several columns (e.g. a scale score), difference, ratio, reversing, z-score, rank, change from rest, classes, recoding, or marks outliers |
| **Reshape** | *Wide*: one row per person, one column per condition. *Long*: several columns stacked. *Unpack a list*: the single values of an add-on as rows |
| **Summarise** | Calculates number, mean, standard deviation, median, minimum and maximum per group or the relationship of two columns |
| **Join** | Adds the columns of a second table, e.g. the answers of the questionnaire to every measurement. The result of another analysis works too |
| **Sort** | Orders the rows by a column |
| **Chart** | Draws bars, a line, a box plot, means with error bars, a histogram or a scatter plot (with correlation). Below it is **Save as picture** |
| **Test** | Checks whether groups differ, whether something changed or whether two features are related (see “Which test fits?”) |
| **Add-on** | An additional block from a file, e.g. written by an AI |

**+ Add a block** adds a block, ↑ and ↓ change the order, the cross removes it.

## Frequent tasks

**Calculating a scale score.** Take the block *Calculate a new column* with the calculation *Mean of several columns* and tick the questions of the scale. If an answer is missing, the value stays empty. If it should be calculated anyway, enter how many answers must be there at least.

**Bringing questionnaire and measurement together.** Choose the heart rate or the EEG as *Data*. Then add the questionnaire as the second table in the block *Join*. The app joins both by the session.

**Comparing distributions.** Take the block *Chart* with the kind *Box plot*. It needs the single rows and therefore belongs before summarising.

**Showing a relationship.** Take the block *Chart* with the kind *Scatter plot* and choose two columns with numbers. Below it is the correlation r. Near 0 there is no straight-line relationship, near 1 or −1 a strong one. It does not say what the cause is.

**Comparing two groups.** In the block *Test* choose the value and the column with the groups. The test needs one row per person. With several rows per person use *Summarise* first. The result is written as a whole sentence, with p and the effect size d.

**Comparing the same people in two conditions.** First *Summarise* per person and condition, then *Reshape → Wide* (one column per condition), then *Test → The same people twice*. The template *Alpha with eyes closed* calculates this way too.

**Leaving out disturbances.** In the block *Data* (EEG) enter the word of the markers at *Leave out disturbances*, e.g. “Disturbance”. The time from such a marker to the next one that says “end” then does not count. The template *Markers with disturbances* brings the matching keys.

## Which test fits?

| The question | Test |
| --- | --- |
| Two groups of different people, measured values | Welch t test |
| Two groups, but ranks, short scales or skewed values | Mann-Whitney U test |
| The same people twice, measured values | paired t test |
| The same people twice, ranks or skewed values | Wilcoxon test |
| More than two groups | one-way ANOVA. It says *that* groups differ, not which ones |
| One group against a fixed value, e.g. against 0 | one-sample t test |
| Two features with categories, e.g. group and yes/no | chi-squared test |
| Do the questions of a scale fit together? | Cronbach's alpha |

Every test needs **one row per person**. Several tests in one analysis raise the risk of a chance finding. The builder points it out to you.

## When something does not work

| Problem | Solution |
| --- | --- |
| There is a red message under a block | It says what is missing, mostly a choice. The blocks below wait that long. |
| “The column … is no longer here” | A block above has removed or renamed it. Choose the column again or change the block above. |
| The table is empty | Does the study have sessions yet? Does a block filter too strictly? |
| “The second table has several rows …” when joining | Choose an appointment for the second table. Or swap the tables: the measurement as *Data*, the questionnaire is added. |
| You want to change somebody else's analysis | Only the person who created it can. **Save as my own copy** gives you your own. |

In detail: manual, chapter 7a (**F1** key in the analysis builder).
