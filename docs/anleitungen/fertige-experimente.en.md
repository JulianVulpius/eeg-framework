# Two ready experiments – short guide

## The two experiments

Two whole experiments, from the appointment through the measurement to the analysis – as a first study of your own or for teaching.

| Experiment | The question | Time per person |
| --- | --- | --- |
| **Alpha with eyes closed** | Does the alpha rhythm of the EEG grow stronger when the eyes are closed? | about 10 minutes |
| **Comparing stimuli** | Does a better rating of a picture or sound go with a different EEG? | depends on the number of stimuli |

Practising without a measurement: the practice templates **Alpha with eyes closed** and **Comparing stimuli** in the *analysis builder* under **New analysis** analyse invented data.

## The way (the same for both)

1. **Take over the experiment.** *Prepare → Appointments* → **From a template …** and **Add** on the experiment. You get an appointment with a welcome, a short question about how the person feels, the device setup, the task and the page for the recording.
2. **Finish the study.** *Prepare → Studies* → **New study**. In the tab *Design* add the appointment with the search field and choose the Unicorn at *Device*, then the subjects as in the guide “The first study”.
3. **Measure.** *Sessions*, choose the subject and go through the pages. The recording runs through *Devices & recording*. The task sends its **markers by itself**.
4. **Upload the recording.** Upload the recording (XDF file) on the last page of the appointment.
5. **Analyse.** *Analysis builder → New analysis*, choose the template with the name of the experiment and choose the study in the first block.

## Experiment 1: alpha with eyes closed

The task **Resting EEG** shows a cross and changes between *eyes open* and *eyes closed*. A tone announces the change. The default is four sections of 60 seconds each.

The template **Alpha with eyes closed** of the builder works like this:

1. The share of alpha of every section, only the sections with *eyes*.
2. **Summarise**: one mean per person and condition.
3. **Chart**: the means with error bars.
4. **Reshape**: one row per person, one column per condition.
5. **Test**: the same people twice (paired t test).

More alpha is to be expected with eyes closed; some people do not show the effect.

## Experiment 2: comparing stimuli

The task **Rate and rank stimuli** shows pictures or plays sounds. A rating follows each stimulus, a ranking to drag comes at the end.

Before the first measurement:

1. *Prepare → Appointments*, open the appointment of the experiment and click the component **Template – Rate and rank stimuli**.
2. Assign the stimuli from the media library under **Images and sounds for the add-on**. At least five make sense.
3. Check the settings: the order (random, as assigned or taking turns), the question, further questions, the length of the rest. The settings of the ready tasks are labelled in German for now; what the participant sees follows the language of the app.
4. Try it with **Test run**.

The template **Comparing stimuli** of the builder works like this:

1. Choose the column **Reize: Einzelwerte** (the single values of the task) in the block **Reshape**. The list becomes one row per person and stimulus.
2. **Join** adds the share of alpha of the stimulus from the same session.
3. **Change from rest**: alpha minus the rest of the same person.
4. **Summarise** works out for every person how well rating and alpha fit together (ρ).
5. **Test**: do the ρ of all people differ from 0 on average?

**Important:** do not test the points of all people together. The values of one person belong together; a test across all points looks more certain than it is. The practice template *Comparing stimuli* shows it with an example.

With few stimuli the ρ of a single person is very uncertain. The result only becomes meaningful with many people.

## More ready tasks

*Prepare → Appointments → Components → From a template …* offers eight tasks. **Add** turns one into a component for any page.

| Task | What it measures | Markers |
| --- | --- | --- |
| Resting EEG | rest with eyes open and closed | 21, 22, 29 |
| Breathing guide | breathing in time, e.g. 6 per minute | 71, 72, 73, 79 |
| Oddball (tones) | response to rare tones (P300) | 31, 32, 33 |
| Go/No-Go | response inhibition | 41, 42, 43 |
| Stroop | colour against word | 51, 52, 53, 54 |
| n-back | working memory | 61, 62, 63 |
| Rate and rank stimuli | rating and ranking | 80 to 84, 89 |
| Paired comparison | every stimulus against every other | 85, 86 |

Every task saves its **single values** (every trial) as a list. The builder unpacks them into rows with **Reshape → Unpack a list**.

## When something does not work

| Problem | Solution |
| --- | --- |
| The markers are missing in the recording | Did the recording run through *Devices & recording* before the task began? The **Test run** of the task lets you switch on "really send the markers". |
| The template says "The column … is not here (any more)" | The markers are named in the language of the session ("Eyes open" or "Augen auf"). If the session ran in German, create the analysis with the German interface – or choose the word in the block **Filter** and the two columns in the **Test** again. |
| No sound | Check the volume. The browser only plays after the click on **Start**. |
| The builder says "This column holds no list" | Choose the column with the single values at **Reshape**, not a column of numbers. |
| The ranking cannot be dragged | Take it by the handle (three lines). With the keyboard use the up and down arrows. |

In detail: manual, chapters 3b and 7a.
