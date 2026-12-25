export const LIBRARY_IMPORTS = Object.freeze({
  numpy: 'numpy', scipy: 'scipy', pandas: 'pandas', matplotlib: 'matplotlib', sklearn: 'scikit-learn', statsmodels: 'statsmodels',
  pywt: 'pywavelets', mne: 'mne', neurokit2: 'neurokit2'
})

const ALWAYS = { recording: ['numpy'], step: ['numpy', 'pandas'], source: ['numpy'] }

export function neededLibraries (manifest) {
  const always = ALWAYS[manifest?.kind] || ['numpy']
  return [...new Set([...always, ...(manifest?.libraries || [])])]
}
