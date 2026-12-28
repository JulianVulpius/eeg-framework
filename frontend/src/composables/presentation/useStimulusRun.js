import { computed, nextTick, onUnmounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'

const MEDIA_START_MS = 3000
const PHOTODIODE_MS = 100
const PROGRESS_DELAY_MS = 60
const LATE_FRAME_MS = 50
const LENGTH_TOLERANCE_S = 0.05

const isTimedMedia = (item) => ['VIDEO', 'AUDIO'].includes(item?.type)
const isUntimed = (item) => !item.duration || item.duration <= 0

export function useStimulusRun ({ items, flow, roles, hasTransitions, isRunning, isPaused, stage, screen, clock, log, send, onCompleted }) {
  const { t } = useI18n()
  const say = (key, params, isWarning = false) => log.add(t(`views.session_control.${key}`, params), isWarning)

  const index = ref(0)
  const isCompleted = ref(false)
  const wasStopped = ref(false)
  const isBlack = ref(false)
  const isLeaving = ref(false)
  const needsClick = ref(false)
  const showsPhotodiode = ref(false)
  const progress = ref(null)
  const mediaProblem = ref('')

  const item = computed(() => items.value[index.value] || null)
  const isLast = () => index.value === items.value.length - 1

  let shown = { number: 0 }
  let frame = null
  let lastFrameAt = 0
  let startedAt = 0
  let leavingSince = 0

  const isStill = (own) => own === shown && isRunning.value
  const newShowing = () => ({ number: shown.number + 1, hasStarted: false, hasEnded: false, hasEnteredFully: false, hasAnnouncedNext: false })
  const sendRole = (role, description) => send(roles.charOf(roles.roles[role]), description)

  const begin = () => {
    isRunning.value = true
    isPaused.value = false
    isCompleted.value = false
    wasStopped.value = false
    isBlack.value = false
    index.value = 0
  }

  const show = async () => {
    if (!item.value) { complete(); return }
    const current = item.value
    const own = shown = newShowing()
    isLeaving.value = false
    isBlack.value = false
    mediaProblem.value = ''
    needsClick.value = isUntimed(current)
    if (isTimedMedia(current)) { expectMedia(own); return }

    await nextTick()
    if (current.type === 'IMAGE') await decodeImage(current)
    if (!isStill(own)) return
    if (flow.value.photodiode) showsPhotodiode.value = true
    const paintedAt = await afterNextPaint()
    if (!isStill(own)) return
    if (flow.value.photodiode) hidePhotodiodeSoon()
    onScreen(current, paintedAt)
  }

  const decodeImage = async (current) => {
    const image = stage.image()
    try { await image?.decode() } catch {}
    if (image && !image.naturalWidth && isRunning.value) say('log_image_failed', { name: current.name }, true)
  }
  const afterNextPaint = () => new Promise(resolve => screen.frame(() => screen.frame(resolve)))
  const hidePhotodiodeSoon = () => screen.later(() => { showsPhotodiode.value = false }, PHOTODIODE_MS)

  const onScreen = (current, since = performance.now()) => {
    send(roles.startCodeOf(current), `Start: ${current.name}`)
    if (isTimedMedia(current) && flow.value.photodiode) {
      showsPhotodiode.value = true
      hidePhotodiodeSoon()
    }
    followTime(current, since)
    const own = shown
    screen.later(() => {
      if (isStill(own)) progress.value = { index: index.value, key: own.number, seconds: Number(current.duration) || 0 }
    }, PROGRESS_DELAY_MS)
  }

  const expectMedia = (own) => screen.later(() => {
    if (!isStill(own) || own.hasStarted) return
    if (isPaused.value) expectMedia(own)
    else mediaFailed()
  }, MEDIA_START_MS)

  const mediaPlaying = () => {
    if (shown.hasStarted || !isRunning.value) return
    shown.hasStarted = true
    mediaProblem.value = ''
    needsClick.value = isUntimed(item.value)
    onScreen(item.value)
  }
  const mediaFailed = () => {
    if (!isRunning.value || mediaProblem.value || shown.hasEnded) return
    mediaProblem.value = item.value.name
    needsClick.value = true
    say(shown.hasStarted ? 'log_media_broke' : 'log_media_failed', { name: item.value.name }, true)
  }
  const mediaEnded = () => {
    const current = item.value
    if (!isRunning.value || !current || shown.hasEnded || needsClick.value) return
    const played = stage.media()?.currentTime ?? null
    if (played !== null && current.duration && Math.abs(played - current.duration) > LENGTH_TOLERANCE_S) {
      say('log_media_ended', { played: played.toFixed(3), planned: Number(current.duration).toFixed(3) }, true)
    }
    end()
  }

  const timesOf = (current) => {
    const duration = (Number(current.duration) || 0) * 1000
    const transition = hasTransitions.value ? Number(flow.value.transitionTimeS) * 1000 : 0
    return { duration, transition: needsClick.value ? transition : Math.min(transition, duration / 2), waitsForClick: needsClick.value }
  }

  const followTime = (current, since) => {
    const own = shown
    const times = timesOf(current)
    lastFrameAt = startedAt = since

    const tick = (now) => {
      if (!isStill(own)) return
      const passed = now - lastFrameAt
      if (passed > LATE_FRAME_MS && !isPaused.value) say('log_frame_drop', { lag: Math.round(passed) }, true)
      if (isPaused.value || isBlack.value) {
        waitLonger(passed)
      } else {
        const elapsed = elapsedOf(current, now) + halfFrameOf(current, passed)
        sendDueTransitions(current, times, elapsed)
        if (isOver(times, elapsed, now)) { end(); return }
      }
      lastFrameAt = now
      frame = screen.frame(tick)
    }
    frame = screen.frame(tick)
  }

  const waitLonger = (passed) => {
    startedAt += passed
    if (isLeaving.value) leavingSince += passed
  }

  const elapsedOf = (current, now) => {
    const media = isTimedMedia(current) ? stage.media() : null
    return media ? media.currentTime * 1000 : now - startedAt
  }
  const halfFrameOf = (current, frameLength) => (isTimedMedia(current) ? 0 : Math.min(frameLength, LATE_FRAME_MS) / 2)
  const sendDueTransitions = (current, { duration, transition, waitsForClick }, elapsed) => {
    if (transition <= 0) return
    if (elapsed >= transition) enterFully(`Trans End: ${current.name}`)
    if (!waitsForClick && !flow.value.blackscreen && elapsed >= duration - transition) announceNext('Trans Start Next')
  }
  const isOver = ({ duration, transition, waitsForClick }, elapsed, now) => {
    if (!waitsForClick) return elapsed >= duration
    return isLeaving.value && !flow.value.blackscreen && now - leavingSince >= transition
  }
  const enterFully = (description) => {
    if (shown.hasEnteredFully) return
    sendRole('transition_end', description)
    shown.hasEnteredFully = true
  }
  const announceNext = (description) => {
    if (shown.hasAnnouncedNext || isLast()) return
    sendRole('transition_start', description)
    shown.hasAnnouncedNext = true
  }

  const goOn = () => {
    if (isPaused.value) return
    if (isBlack.value || (isTimedMedia(item.value) && !shown.hasStarted)) {
      isBlack.value = false
      showNext()
      return
    }
    if (isLeaving.value) return
    if (mediaProblem.value || !hasTransitions.value) { end(); return }

    const hasDuration = Number(flow.value.transitionTimeS) > 0
    if (hasDuration) enterFully('Trans End (Forced)')
    if (!hasDuration || isLast()) { end(); return }
    sendRole('transition_start', 'Trans Start Next (Manual)')
    isLeaving.value = true
    leavingSince = performance.now()
  }

  const end = () => {
    if (shown.hasEnded) return
    shown.hasEnded = true
    if (frame) screen.cancel(frame)
    needsClick.value = false
    sendRole('end', `End: ${item.value.name}${isLast() ? ' (Playlist End)' : ''}`)
    if (flow.value.blackscreen && !isLast()) isBlack.value = true
    else showNext()
  }
  const showNext = () => {
    index.value++
    show()
  }

  const complete = () => {
    isRunning.value = false
    isCompleted.value = true
    progress.value = null
    mediaProblem.value = ''
    clock.hold()
    onCompleted()
  }

  const pause = () => {
    if (flow.value.pauseEnabled) sendRole('pause_start', 'Pause Start')
    stage.media()?.pause()
    isPaused.value = true
    clock.hold()
    say('log_paused')
  }
  const resume = () => {
    if (flow.value.pauseEnabled) sendRole('pause_end', 'Pause End')
    stage.media()?.play()?.catch(() => {})
    isPaused.value = false
    lastFrameAt = performance.now()
    clock.go()
    say('log_resumed')
  }
  const togglePause = () => (isPaused.value ? resume() : pause())

  const stop = () => {
    shown = newShowing()
    showsPhotodiode.value = false
    isRunning.value = false
    isPaused.value = false
    isCompleted.value = false
    wasStopped.value = true
    isBlack.value = false
    needsClick.value = false
    isLeaving.value = false
    clock.hold()
    if (frame) screen.cancel(frame)
    const media = stage.media()
    if (media) {
      media.pause()
      media.currentTime = 0
    }
    progress.value = null
    mediaProblem.value = ''
  }

  const reset = () => {
    isCompleted.value = false
    index.value = 0
  }
  onUnmounted(() => { if (frame) screen.cancel(frame) })

  return {
    item, index, isCompleted, wasStopped, isBlack, isLeaving, needsClick, showsPhotodiode, progress, mediaProblem,
    begin, show, goOn, togglePause, stop, reset, mediaPlaying, mediaFailed, mediaEnded
  }
}
