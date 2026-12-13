import labchartText from './labchart-text.html?raw'
import percentOfMax from './percent-of-max.html?raw'
import practiceDouble from './practice-double.html?raw'
import labchartSample from './labchart-example.txt?raw'

export const ANALYSIS_ADDON_EXAMPLES = [
  { key: 'labchart_text', file: 'labchart-text.html', code: labchartText },
  { key: 'percent_of_max', file: 'percent-of-max.html', code: percentOfMax }
]

export const PERCENT_OF_MAX_EXAMPLE = percentOfMax

export const PRACTICE_ANSWER = practiceDouble

export const LABCHART_SAMPLE = { name: 'labchart-beispiel.txt', text: labchartSample }
