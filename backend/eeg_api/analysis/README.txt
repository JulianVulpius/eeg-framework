Analysis of the LSL recordings (XDF files) of this export
===========================================================

xdf_analysis.py reads every .xdf file in the files/ folder of this export (LabRecorder: EEG, markers
and smartwatch on one time axis) and writes three CSV files to analysis/results/:

  streams.csv        every stream: type, channels, sampling rate, number of samples, duration
  markers.csv        every marker with its time (seconds from the start of the file) and - from the
                     presentation log markers.csv of this export - the text of the stimulus
  segment_means.csv  mean of every channel of every numeric stream between two markers
                     (segment 0 = before the first marker), e.g. the mean heart rate. A stimulus goes from
                     "Start: name" to "End: name". With transition markers, pauses or key presses in between
                     it has several segments. In a stream without a fixed rate (heart rate) every value counts
                     for the time until the next one, at most 3 seconds

The three files use ; between the columns and a decimal comma, so a German Excel opens them directly
(pandas: read_csv(name, sep=";", decimal=",")).

Everything used is free (open source):

  1. Install Python 3.10 or newer (python.org).
  2. In a command prompt in this export folder:
         pip install pyxdf numpy
         python analysis\xdf_analysis.py
     Optional, EEG as MNE-Python file with the markers as annotations:
         pip install mne
         python analysis\xdf_analysis.py --fif

Single files or folders:   python analysis\xdf_analysis.py files\S001
Other result folder:       python analysis\xdf_analysis.py --out D:\results

The XDF files can also be opened directly with pyxdf (Python), MNELAB (graphical, free) or EEGLAB
(MATLAB, plugin "xdfimport"). For MNE-BIDS / EEGLAB pipelines the app can also export the same recordings
as a BIDS dataset (Export -> "BIDS (EEG standard)": BrainVision EEG, events.tsv, channels.tsv). The
session report of the app shows a quick overview of the same numbers ("View content" next to an XDF
file).
