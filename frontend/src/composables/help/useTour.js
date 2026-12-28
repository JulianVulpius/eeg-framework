import { computed, reactive, ref } from 'vue'
import api from '@/services/api'
import { menuFor } from '@/config/menuConfig.js'
import { useAuth } from '@/composables/useAuth'
import {
  ADMIN_PATH, TOURS, availableTours, nextInPath, pageStep, pageTour, pathProgress, recommendedTour, routeMatches,
  shouldAdvance, stepRoute, targetSelector,
  waitDone
} from '@/utils/help/tours'
import { scrollBlock } from '@/utils/ui/layout'
import { wait } from '@/utils/values'

let saveChain = Promise.resolve()
const state = reactive({
  tour: null,
  index: 0,
  status: 'idle',
  target: null,
  missing: false,
  practice: null,
  practiceLoaded: false,
  satisfied: false,
  busy: false,
  refresh: 0
})
const menuOpen = ref(false)
const welcomeOpen = ref(false)
const hintNow = ref(false)
let router = null
let watcher = null
let runId = 0

const FIND_TIMEOUT_MS = 5000
const POLL_MS = 250

function stopWatching () {
  if (watcher) {
    clearInterval(watcher)
    watcher = null
  }
}

function visibleTarget (step) {
  const selector = targetSelector(step?.target)
  const element = selector ? document.querySelector(selector) : null
  return element && element.getClientRects().length ? element : null
}

async function findTarget (step, id) {
  if (!step.target) return null
  const until = Date.now() + FIND_TIMEOUT_MS
  while (Date.now() < until) {
    if (id !== runId) return null
    const element = visibleTarget(step)
    if (element) return element
    await wait(POLL_MS)
  }
  return null
}

export function useTour () {
  const auth = useAuth()
  const tours = computed(() => availableTours(auth, TOURS))
  const done = computed(() => auth.user.value?.tutorial?.done || [])
  const step = computed(() => (state.tour ? state.tour.steps[state.index] : null))
  const active = computed(() => Boolean(state.tour))
  const ctx = () => ({ practice: state.practice })

  const setRouter = (value) => { router = value }
  const noteTutorial = (changes) => {
    if (auth.user.value) auth.user.value.tutorial = { ...auth.user.value.tutorial, ...changes }
  }

  const saveState = (payload) => {
    saveChain = saveChain.then(async () => {
      try {
        const response = await api.patch('tutorial/', payload, { hideToast: true })
        noteTutorial(response.data.tutorial)
        state.practice = response.data.practice
        state.practiceLoaded = true
      } catch {
      }
    })
    return saveChain
  }

  const loadState = async () => {
    try {
      const response = await api.get('tutorial/', { hideToast: true })
      state.practice = response.data.practice
      return response.data
    } catch {
      return null
    } finally {
      state.practiceLoaded = true
    }
  }

  const createPractice = async () => {
    state.busy = true
    try {
      const response = await api.post('tutorial/practice/')
      state.practice = response.data.practice
      state.practiceLoaded = true
      noteTutorial({ has_practice: true })
      return state.practice
    } finally {
      state.busy = false
    }
  }

  const deletePractice = async () => {
    state.busy = true
    try {
      const response = await api.delete('tutorial/practice/')
      state.practice = null
      state.practiceLoaded = true
      noteTutorial({ has_practice: false })
      return response.data.kept || []
    } finally {
      state.busy = false
    }
  }

  const showStep = async () => {
    stopWatching()
    const id = ++runId
    const current = step.value
    if (!current) return
    state.status = 'moving'
    state.target = null
    state.missing = false
    state.satisfied = false
    const wanted = stepRoute(current, ctx())
    if (wanted && router && !routeMatches(router.currentRoute.value.path, router.currentRoute.value.query, wanted)) {
      try { await router.push(wanted) } catch {}
    }
    const element = current.target ? await findTarget(current, id) : null
    if (id !== runId) return
    if (current.target && !element && current.optional) {
      next()
      return
    }
    state.target = element
    state.missing = Boolean(current.target && !element)
    if (element) element.scrollIntoView({ block: scrollBlock(element.offsetHeight, window.innerHeight), inline: 'nearest', behavior: 'smooth' })
    state.status = 'showing'
    if (current.waitFor) goOnWhenDone(current.waitFor, id)
  }

  const goOnWhenDone = (waitFor, id) => {
    const check = () => waitDone(waitFor, document, router ? router.currentRoute.value.path : '')
    state.satisfied = check()
    watcher = setInterval(() => {
      if (id !== runId) return stopWatching()
      const now = check()
      if (shouldAdvance(state.satisfied, now)) {
        stopWatching()
        next()
        return
      }
      state.satisfied = now
    }, POLL_MS)
  }

  const findTargetAgain = () => {
    const element = visibleTarget(step.value)
    if (element) state.target = element
  }

  const start = async (tourId, path = '') => {
    const tour = TOURS.find(entry => entry.id === tourId)
    if (!tour) return
    menuOpen.value = false
    welcomeOpen.value = false
    if (tour.practice && !state.practice) {
      await loadState()
      try {
        if (!state.practice) {
          await createPractice()
          state.refresh++
        }
      } catch {
        return
      }
    }
    state.tour = tour
    state.index = pageStep(tour, path)
    await showStep()
  }

  const finish = async (completed = true) => {
    const tour = state.tour
    stopWatching()
    runId++
    state.tour = null
    state.index = 0
    state.status = 'idle'
    state.target = null
    hintNow.value = true
    if (tour && completed) await saveState({ done: [tour.id] })
  }

  function next () {
    if (!state.tour) return
    if (state.index >= state.tour.steps.length - 1) {
      finish(true)
      return
    }
    state.index++
    showStep()
  }

  const back = () => {
    if (!state.tour || state.index === 0) return
    state.index--
    showStep()
  }

  const dismissWelcome = () => {
    welcomeOpen.value = false
    hintNow.value = true
    noteTutorial({ welcome_seen: true })
    saveState({ welcome_seen: true })
  }

  const nextAfter = (id) => nextInPath(tours.value, done.value, id)
  const progress = computed(() => pathProgress(tours.value, done.value))
  const adminProgress = computed(() => pathProgress(tours.value, done.value, ADMIN_PATH))
  const forPage = (path) => pageTour(tours.value, path)
  const finishAndStart = async (id) => {
    await finish(true)
    await start(id)
  }
  const isQuiet = () => Boolean(auth.isSubjectOnly.value || auth.kioskSession.value || state.tour)
  const showHelpCallout = computed(() => hintNow.value && showHelpHint.value)
  const hideHelpCallout = () => { hintNow.value = false }
  const showHelpHint = computed(() => {
    const tutorial = auth.user.value?.tutorial
    if (!tutorial || tutorial.help_hint_seen || isQuiet() || welcomeOpen.value) return false
    return Boolean(tutorial.welcome_seen || tutorial.dismissed || (tutorial.done || []).length)
  })
  const helpHintSeen = () => {
    if (auth.user.value?.tutorial?.help_hint_seen) return
    noteTutorial({ help_hint_seen: true })
    saveState({ help_hint_seen: true })
  }

  const maybeWelcome = () => {
    const tutorial = auth.user.value?.tutorial
    if (!tutorial || tutorial.welcome_seen || tutorial.dismissed || isQuiet()) return
    if (!tours.value.length || !menuFor(auth.offers).length) return
    welcomeOpen.value = true
  }

  const resetProgress = () => saveState({ reset: true, done: [], welcome_seen: false, dismissed: false })

  return {
    state, menuOpen, welcomeOpen, tours, done, step, active,
    setRouter, start, next, back, finish, findTargetAgain, loadState, createPractice, deletePractice, dismissWelcome,
    maybeWelcome, resetProgress,
    suggested: computed(() => recommendedTour(tours.value, done.value)),
    suggestedAdmin: computed(() => recommendedTour(tours.value, done.value, ADMIN_PATH)),
    nextAfter, progress, adminProgress, forPage, finishAndStart, showHelpHint, showHelpCallout, hideHelpCallout,
    helpHintSeen,
    practice: computed(() => state.practice),
    practiceLoaded: computed(() => state.practiceLoaded)
  }
}
