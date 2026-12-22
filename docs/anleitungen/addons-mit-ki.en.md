# Creating add-ons with AI – short guide

## What is an add-on?

An add-on is an **additional block** for the analysis builder: one single file, written by an AI. You describe in normal words what you need; you do not have to program.

Three kinds:

- **Block:** calculates with a table, e.g. a new column.
- **Reads files:** turns files of another program into a table, e.g. from LabChart.
- **Reads recordings:** calculates with the values of your EEG or heart rate recordings. There is a guide of its own for that: **Add-ons for recordings**.

**You need:**

- the EEG Framework
- an AI of your choice, e.g. ChatGPT, Gemini, Copilot, Claude or the AI of your university
- about 10 minutes

## Adding and using a finished add-on

1. Open **Analysis builder** in the menu and go down to **Add-ons**.
2. At **Examples** click an add-on, e.g. *Percent of maximum* – or add an add-on file from somebody else with **Upload an add-on file**. After that it is in the list.
3. Open an analysis and click **+ Add a block**. The add-ons are at the very bottom of the choice, with a dashed border.
4. Click the add-on and set it up, e.g. choose the column. The result appears below.

An add-on that **reads files** is chosen in the first block *Data*: kind *Read a file with an add-on*, then **Choose and read files**.

## Creating your own add-on with AI

In the analysis builder at **Add-ons**: **Create an add-on with AI**. The assistant has four steps.

**1. Describe**

- Choose what the add-on should do: *Calculate with a table* or *Read files*.
- Write into the field what you need. The examples to click show how exact it should be.
- For files: paste the first lines of such a file. Replace names and personal data first, e.g. by "P-001".

**2. Ask the AI**

- Click **Copy the order for the AI**.
- Open the AI in a new window, paste the order (Ctrl+V) and send it.
- The AI answers with a long piece of code. Copy the whole answer.

**3. Paste the answer**

- Back in the assistant paste the answer (Ctrl+V). Text of the AI before or after it does not matter.
- The app checks at once. When it says **Add-on recognised** with a green check, you can go on.

**4. Try it out and save**

- The app tries the add-on on a small example table (for files: on your file) and shows the result.
- If it fits, click **Save the add-on**. After that the add-on is in the list and in every analysis.

Practising without a real AI: **Insert an example answer (to practise)** in step 3.

## Describing well

Three details make the description exact:

1. **What goes in?** Which columns or which files?
2. **What should come out?** A new column? One row per file?
3. **An example with numbers:** "before 50, after 60 gives 20".

Also say what should happen with empty fields and what should be adjustable.

| Too vague | Better |
| --- | --- |
| "Calculate the change." | "I choose two columns with numbers: before and after. For every row calculate by how many percent the value has changed. Example: before 50, after 60 gives 20. If a value is missing, the field stays empty." |
| "Read my pulse data." | "Read CSV files. Every file has a header row and the columns time and pulse, separated by semicolons. Give one row per file: file name, number of values, mean, highest and lowest pulse." |

**Important:** Only the order and at most a few harmless example lines belong into the AI. No research data, no names of subjects.

## When something does not work

| Problem | Solution |
| --- | --- |
| The app reports a problem in step 3 | Click **Copy the problem for the AI**, paste it into the AI and send it. Paste the new answer again. |
| Trying it out in step 4 fails | The same: copy the problem, give it back to the AI, paste the new answer in step 3. |
| The add-on calculates something else than wanted | Tell the AI what is wrong, best with an example in numbers. Or describe more exactly in step 1. |
| The AI answers with explanations instead of code | Write: "Answer only with the complete HTML file." |
| Copying does not work | In the assistant click **Show the order**, mark the text (Ctrl+A) and copy it (Ctrl+C). |
| The add-on should go away again | Click **Delete** in the list of add-ons. This only works for your own add-ons. |

**Is that safe?** An add-on runs sealed off in the browser. It has no internet and only sees the table or file you give it. The app checks every file before it is saved.

In detail: manual, chapter 7a (**F1** key in the analysis builder) and `docs/addons.md` (German) on the page of the project (https://github.com/JulianVulpius/eeg-framework).
