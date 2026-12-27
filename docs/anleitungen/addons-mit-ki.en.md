# Creating add-ons with AI

## What is an add-on?

An add-on is an **additional block** for the analysis builder. It is a single file, and an AI writes it for you. You describe in normal words what you need. You do not have to program.

There are three kinds:

- **Block:** calculates with a table and adds a new column, for example.
- **Reads files:** turns files of another program into a table, e.g. from LabChart.
- **Reads recordings:** calculates with the values of your EEG or heart rate recordings. There is a separate guide for that: **Add-ons for recordings**.

**You need:**

- the EEG Framework
- an AI of your choice, e.g. ChatGPT, Gemini, Copilot, Claude or the AI of your university
- about 10 minutes

## Adding a finished add-on

1. Open **Analysis builder** in the menu and go down to **Add-ons**.
2. At **Examples** click an add-on, e.g. *Prozent vom Maximum* (percent of the maximum). If somebody has given you an add-on file, use **Upload an add-on file**. After that the add-on is in the list.
3. Open an analysis and click **+ Add a block**. The add-ons are at the very bottom of the choice and have a dashed border.
4. Click the add-on and set it up, e.g. which column it should use. The result appears below.

You choose an add-on that **reads files** in the first block *Data*. Choose the kind *Read a file with an add-on* there and the add-on next to it. Then the button **Choose and read files** appears.

## Creating your own add-on with AI

In the analysis builder at **Add-ons** click **Create an add-on with AI**. The assistant leads you through four steps.

**1. Describe**

- Choose what the add-on should do: *Calculate with a table*, *Read files* or *Evaluate recordings*.
- Write into the field what you need. The examples to click show how exact it should be.
- If it should read files, paste the first lines of such a file. Replace names and personal data first, e.g. by “P-001”.

**2. Ask the AI**

- Click **Copy the prompt for the AI**.
- Open the AI in a new window, paste the prompt (Ctrl+V) and send it.
- The AI answers with a long piece of code. Copy the whole answer.

**3. Paste the answer**

- Paste the answer into the assistant (Ctrl+V). Text of the AI before or after it does not matter.
- The app checks it at once. If it says **Add-on recognised** with a green tick, you can go on.

**4. Try it out and save**

- The app tries the add-on on a small example table (with files on your own file) and shows the result.
- If it fits, click **Save the add-on**. After that it is in the list and available in every analysis.

To practise you do not need a real AI: click **Insert an example answer (to practise)** in step 3.

## How to describe it well

Three details make the description exact:

1. **What goes in?** Which columns or which files?
2. **What should come out?** A new column? One row per file?
3. **An example with numbers:** “before 50, after 60 gives 20”.

Also say what should happen with empty fields and what can be set.

| Too vague | Better |
| --- | --- |
| “Calculate the change.” | “I choose two columns with numbers: before and after. For every row calculate by how many percent the value has changed. Example: before 50, after 60 gives 20. If a value is missing, the field stays empty.” |
| “Read my pulse data.” | “Read CSV files. Every file has a header row and the columns time and pulse, separated by semicolons. Give one row per file: file name, number of values, mean, highest and lowest pulse.” |

**Important:** Give the AI only the prompt and at most a few harmless example lines. Research data and names of subjects do not belong there.

## When something does not work

| Problem | Solution |
| --- | --- |
| The app reports a problem in step 3 | Click **Copy the problem for the AI**, paste it into the AI and send it. Then paste the new answer. |
| Trying it out in step 4 fails | Do the same: copy the problem, give it to the AI, paste the new answer in step 3. |
| The add-on does not calculate what you want | Tell the AI what is wrong, ideally with an example in numbers. Or describe it more exactly in step 1. |
| The AI answers with explanations instead of code | Write: “Answer only with the complete HTML file.” |
| Copying does not work | In the assistant click **Show the prompt**, select the text (Ctrl+A) and copy it (Ctrl+C). |
| You want to remove the add-on | Click **Delete** in the list of add-ons. Add-ons of other people can only be deleted with the level *Delete* of the right *Analysis builder*. |

**Is that safe?** An add-on runs sealed off in the browser. It has no internet and only sees the table or file you give it. The app also checks every file before it is saved.

In detail: manual, chapter 7a (**F1** key in the analysis builder) and `docs/addons.md` (German) on the page of the project ([https://github.com/JulianVulpius/eeg-framework](https://github.com/JulianVulpius/eeg-framework)).
