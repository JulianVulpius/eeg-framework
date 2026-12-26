# Two ready experiments

## The two experiments

The EEG Framework comes with two whole experiments, from the appointment through the measurement to the analysis. They suit a first study of your own or teaching.

| Experiment | The question | Time per person |
| --- | --- | --- |
| **Alpha with eyes closed** | Does the alpha rhythm of the EEG grow stronger when the eyes are closed? | about 10 minutes |
| **Comparing stimuli** | Is the rating of a picture or sound related to the EEG? | depends on the number of stimuli |

You can also practise without a measurement: the templates **Practice: alpha with eyes closed** and **Practice: comparing stimuli** in the *Analysis builder* under **New analysis** analyse invented data. In the last block *Test* you choose the columns yourself, for *Comparing stimuli* for example ρ (Spearman).

## The way (the same for both)

1. **Add the experiment.** Open *Prepare → Appointments* → **From a template …** and click **Add** on the experiment. You get an appointment with a welcome, a short question about how the person feels, the device setup, the task and a page for the recording. You need the rights *Studies: Edit* and *Forms: Edit* for this.
2. **Create the study.** Go to *Prepare → Studies* → **New study**. In the tab *Design* add the appointment with the search field and choose the Unicorn at *Device*. You create the subjects as in the guide “The first study”.
3. **Measure.** Start the recording first, under *Devices & recording* or in the Unicorn Recorder. Then start the session of the subject under *Sessions* and go through the pages. The task sends its **markers by itself**. End the recording only after the task.
4. **Upload the recording.** Upload the recording (XDF, CSV, BDF or EDF) on the last page of the appointment.
5. **Analyse.** Open *Analysis builder → New analysis*, take the template with the name of the experiment and choose the study in the first block.

## Experiment 1: alpha with eyes closed

The task **Resting EEG** shows a cross and changes between *eyes open* and *eyes closed*. A tone announces the change. The default is four sections of 60 seconds each.

The template **Alpha with eyes closed** of the builder works like this:

1. **Data**: the share of alpha of every section. Only the sections *eyes open* and *eyes closed* are kept.
2. **Summarise**: one mean per person and condition.
3. **Chart**: the means with error bars.
4. **Reshape**: one row per person, one column per condition.
5. **Test**: the same people twice (paired t test).

More alpha is to be expected with eyes closed. Some people do not show the effect.

## Experiment 2: comparing stimuli

The task **Rate and rank stimuli** shows pictures or plays sounds. A rating follows each stimulus, a ranking comes at the end.

Before the first measurement:

1. Under *Prepare → Appointments* open the appointment of the experiment and click the component **Template: Rate and rank stimuli**.
2. Go down in the window to **Images and sounds for the add-on** and upload your files there. At least five make sense. Files from *Prepare → Stimuli* belong to presentations and are not offered here.
3. Check the settings: the order (random, as assigned or taking turns), the question, further questions and the length of the rest. The settings of the ready tasks are labelled in German for now. What the participant sees follows the language of the app.
4. Try everything with **Test run** and then click **Save**.

The template **Comparing stimuli** of the builder works like this:

1. **Reshape** unpacks the column **Reize: Einzelwerte** (the single values of the task). The list becomes one row per person and stimulus.
2. **Join** adds the share of alpha of the stimulus from the same session.
3. **Change from rest** subtracts the rest of the same person from the alpha.
4. **Summarise** works out for every person how well rating and alpha fit together (ρ).
5. **Test** checks whether the ρ of all people differ from 0 on average.

**Important:** Do not test the points of all people together. The values of one person belong together, so a test across all points looks more certain than it is. The practice template *Comparing stimuli* shows it with an example.

With few stimuli the ρ of a single person is very uncertain. The result only becomes meaningful with many people.

## More ready tasks

*Prepare → Appointments → Components → From a template …* offers eight tasks. **Add** turns one into a component for any page.

| Task | What it measures | Markers |
| --- | --- | --- |
| Resting EEG | rest with eyes open and closed | 21, 22, 29 |
| Breathing guide | breathing in time, e.g. 6 breaths per minute | 71, 72, 73, 79 |
| Oddball (tones) | response to rare tones (P300) | 31, 32, 33 |
| Go/No-Go | response inhibition | 41, 42, 43 |
| Stroop | colour against word | 51, 52, 53, 54 |
| n-back | working memory | 61, 62, 63 |
| Rate and rank stimuli | rating and ranking | 80 to 84, 89 |
| Paired comparison | every stimulus against every other | 85, 86 |

Every task saves the **single values** of all trials as a list. In the builder **Reshape → Unpack a list** turns them into single rows.

## When something does not work

| Problem | Solution |
| --- | --- |
| The markers are missing in the recording | Was the recording under *Devices & recording* already running before the task began? The **Test run** of the task lets you switch on “Really send markers”. |
| The template shows “No rows” or says “The column … is no longer here” | The markers are named in the language of the session (“Eyes open” or “Augen auf”). If the session ran in German, create the analysis with the German interface. Or choose the word in the block **Filter rows** and the two columns in the **Test** again. |
| No sound | Check the volume. The browser only plays after the click on **Start**. |
| The builder says “This column holds no list” | Choose the column with the single values at **Reshape**, not a column of numbers. |
| The ranking cannot be dragged | Drag the entry by its handle (three lines). Or click the arrows on the right. |

In detail: manual, chapters 3b and 7a.
