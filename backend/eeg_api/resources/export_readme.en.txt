EEG Framework - session export
Created: {created}

Sessions: {sessions}   Subjects: {subjects}   Answers: {answers}
Device setups: {device_setups}   Files: {files}   Biosignal samples: {biosignal_samples}

Look here first: codebook.{ending} explains every column with its question, possible values and the meaning of empty cells.

sessions_wide.{ending}   one row per session, one column per question. For comparing groups.
subjects_wide.{ending}   one row per subject, the answers of all appointments side by side. For comparing the same
                     people in SPSS and JASP.
answers_long.{ending}    one row per answer. For further work in R or Python.
devices.{ending}         device setups with channel quality and settings.
files.{ending}           all recordings. path_in_zip names the place in the folder files.
biosignals.csv       every value measured by the app (e.g. heart rate), one row per value.
markers.csv          log of the presentations with all markers. lsl_time is the time of the same marker in the XDF
                     file. timestamp and client_time follow the clock of the lab computer and can be compared
                     directly, to about 10 to 100 ms depending on the device.
files/               the recordings, by subject and appointment.
analysis/            only with LSL recordings (XDF): script for means between the markers, see
                     analysis/README.txt.

CSV files: delimiter “{delimiter}”, decimal “{decimal}”, UTF-8.
If a text in a table begins like a formula (=, +, -, @), CSV files have an apostrophe in front of it.
Names and dates of birth are not in the tables. Recordings and notes can contain names, so check them before you pass
them on.
