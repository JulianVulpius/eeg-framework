import restEeg from './rest-eeg.html?raw'
import oddball from './oddball.html?raw'
import goNogo from './go-nogo.html?raw'
import stroop from './stroop.html?raw'
import nBack from './n-back.html?raw'
import breathing from './breathing.html?raw'
import stimulusBlock from './stimulus-block.html?raw'
import pairedComparison from './paired-comparison.html?raw'

export const ADDON_TASKS = [
  { key: 'rest_eeg', file: 'rest-eeg.html', icon: 'eye', kind: 'rest', media: false, code: restEeg },
  { key: 'breathing', file: 'breathing.html', icon: 'wind', kind: 'body', media: false, code: breathing },
  { key: 'oddball', file: 'oddball.html', icon: 'bell', kind: 'attention', media: false, code: oddball },
  { key: 'go_nogo', file: 'go-nogo.html', icon: 'target', kind: 'attention', media: false, code: goNogo },
  { key: 'stroop', file: 'stroop.html', icon: 'palette', kind: 'attention', media: false, code: stroop },
  { key: 'n_back', file: 'n-back.html', icon: 'letters', kind: 'memory', media: false, code: nBack },
  { key: 'stimulus_block', file: 'stimulus-block.html', icon: 'image', kind: 'stimuli', media: true, code: stimulusBlock },
  { key: 'paired_comparison', file: 'paired-comparison.html', icon: 'scale', kind: 'stimuli', media: true, code: pairedComparison }
]
