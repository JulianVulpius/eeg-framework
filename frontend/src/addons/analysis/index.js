import labchartText from './labchart-text.html?raw'
import percentOfMax from './percent-of-max.html?raw'
import practiceDouble from './practice-double.html?raw'
import recordingHeart from './recording-heart.html?raw'
import recordingQuality from './recording-quality.html?raw'
import recordingResponse from './recording-response.html?raw'
import recordingResponseMne from './recording-response-mne.html?raw'
import labchartSample from './labchart-example.txt?raw'

export const ANALYSIS_ADDON_EXAMPLES = [
  { key: 'labchart_text', file: 'labchart-text.html', code: labchartText },
  { key: 'percent_of_max', file: 'percent-of-max.html', code: percentOfMax },
  { key: 'recording_response', file: 'recording-response.html', code: recordingResponse, recording: true },
  { key: 'recording_heart', file: 'recording-heart.html', code: recordingHeart, recording: true },
  { key: 'recording_quality', file: 'recording-quality.html', code: recordingQuality, recording: true },
  { key: 'recording_response_mne', file: 'recording-response-mne.html', code: recordingResponseMne, recording: true }
]

export const PERCENT_OF_MAX_EXAMPLE = percentOfMax

export const RECORDING_EXAMPLE = recordingResponse

export const RECORDING_EXAMPLE_PYTHON = recordingResponseMne

export const PRACTICE_ANSWER = practiceDouble

export const LABCHART_SAMPLE = { name: 'labchart-beispiel.txt', text: labchartSample }
