(function () {
  'use strict'
  let handler = null
  let waiting = null
  const post = self.postMessage.bind(self)
  const say = (action, payload) => post({ action, payload })
  const fail = (error) => say('error', { message: String((error && error.message) || error).slice(0, 500) })
  const same = (a, b) => String(a ?? '').trim().toLowerCase() === String(b ?? '').trim().toLowerCase()

  const prepareRecording = (raw) => {
    const { values, ...recording } = raw
    const length = recording.times.length
    recording.data = recording.channels.map((_, index) => values.subarray(index * length, (index + 1) * length))
    recording.duration = length ? recording.times[length - 1] - recording.times[0] : 0
    recording.indexAt = (time) => {
      let low = 0
      let high = length
      while (low < high) {
        const middle = (low + high) >> 1
        if (recording.times[middle] < time) low = middle + 1
        else high = middle
      }
      return low
    }
    recording.channel = (name) => recording.data[recording.channels.findIndex(channel => same(channel, name))] || null
    recording.markersOf = (name) => recording.markers.filter(marker => same(marker.label, name) || same(marker.value, name))
    recording.between = (name, from, to) => {
      const series = recording.channel(name)
      return series ? series.subarray(recording.indexAt(from), recording.indexAt(to)) : new Float32Array(0)
    }
    return recording
  }

  const run = (input) => {
    let answer
    try {
      answer = handler(input.recording ? { ...input, recording: prepareRecording(input.recording) } : input)
    } catch (error) {
      fail(error)
      return
    }
    Promise.resolve(answer).then((result) => {
      let plain
      try {
        plain = JSON.parse(JSON.stringify(result ?? {}))
      } catch (error) {
        fail(error)
        return
      }
      say('result', plain)
    }, fail)
  }

  const api = {
    analysis (fn) {
      if (typeof fn !== 'function' || handler) return
      handler = fn
      if (waiting) {
        const input = waiting
        waiting = null
        run(input)
      }
    },
    log () {}
  }
  Object.defineProperty(self, 'eeg', { value: Object.freeze(api), writable: false, configurable: false, enumerable: true })
  self.window = self
  self.addEventListener('message', (event) => {
    if (event.data?.action !== 'run') return
    if (handler) run(event.data.input || {})
    else waiting = event.data.input || {}
  })
  self.addEventListener('unhandledrejection', event => fail(event.reason))
  self.__load = (scripts) => {
    for (const script of scripts) {
      try {
        (0, eval)(script)
      } catch (error) {
        fail(error)
        return
      }
    }
    say('ready')
  }
})()
