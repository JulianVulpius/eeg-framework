import { computed, onUnmounted, ref, shallowRef } from 'vue'
import { useScreenOn } from '@/composables/useScreenOn'

const WINDOW_NAME = 'eeg-participant'

async function moveToSecondScreen (popup) {
  if (!window.screen?.isExtended || typeof window.getScreenDetails !== 'function') return
  try {
    const details = await window.getScreenDetails()
    const other = details.screens.find(screen => screen !== details.currentScreen)
    if (!other || popup.closed) return
    popup.moveTo(other.availLeft, other.availTop)
    popup.resizeTo(other.availWidth, other.availHeight)
  } catch {}
}

export function useStageWindow ({
  home, host, title, beforeMove = () => null, afterMove = () => {}, onLost = () => {}, onHidden = () => {},
  onKeydown = () => {}
}) {
  const popup = shallowRef(null)
  const hidden = ref(false)
  const blocked = ref(false)
  const isOpen = computed(() => popup.value !== null)
  useScreenOn(() => popup.value)
  const jobs = new Map()
  let lastId = 0
  let offset = 0

  const clock = () => (popup.value && !hidden.value ? popup.value : window)

  const arm = (id) => {
    const job = jobs.get(id)
    const win = clock()
    const shift = win === window ? 0 : offset
    job.win = win
    job.handle = job.due === undefined
      ? win.requestAnimationFrame((time) => { jobs.delete(id); job.run(time + shift) })
      : win.setTimeout(() => { jobs.delete(id); job.run() }, Math.max(0, job.due - performance.now()))
  }
  const disarm = (job) => {
    try {
      if (job.due === undefined) job.win.cancelAnimationFrame(job.handle)
      else job.win.clearTimeout(job.handle)
    } catch {}
  }
  const add = (job) => {
    const id = ++lastId
    jobs.set(id, job)
    arm(id)
    return id
  }
  const rearm = () => {
    for (const [id, job] of [...jobs]) {
      disarm(job)
      arm(id)
    }
  }

  const frame = (run) => add({ run })
  const later = (run, ms) => add({ run, due: performance.now() + ms })
  const cancel = (id) => {
    const job = jobs.get(id)
    if (!job) return
    jobs.delete(id)
    disarm(job)
  }

  const move = (target) => {
    if (!host.value || !target) return
    const state = beforeMove()
    target.append(host.value)
    afterMove(state)
  }

  const comeHome = () => {
    if (!popup.value) return false
    move(home.value)
    popup.value = null
    hidden.value = false
    rearm()
    return true
  }

  const open = () => {
    if (popup.value) { popup.value.focus(); return true }
    const win = window.open('', WINDOW_NAME, 'popup,width=1000,height=700')
    blocked.value = !win
    if (!win) return false
    const doc = win.document
    doc.title = title()
    doc.documentElement.lang = document.documentElement.lang
    doc.head.replaceChildren(doc.head.querySelector('title'))
    for (const node of document.querySelectorAll('style, link[rel="stylesheet"]')) {
      const copy = doc.importNode(node, true)
      if (node.href) copy.href = node.href
      doc.head.append(copy)
    }
    doc.body.className = 'participant-window'
    offset = performance.now() - win.performance.now()
    popup.value = win
    move(doc.body)
    win.addEventListener('pagehide', () => { if (popup.value === win && comeHome()) onLost() })
    win.addEventListener('keydown', onKeydown)
    doc.addEventListener('visibilitychange', () => {
      if (popup.value !== win) return
      hidden.value = doc.visibilityState === 'hidden'
      rearm()
      onHidden(hidden.value)
    })
    doc.addEventListener('click', () => {
      if (!doc.fullscreenElement) doc.documentElement.requestFullscreen?.().catch(() => {})
    })
    moveToSecondScreen(win)
    return true
  }

  const close = () => {
    const win = popup.value
    if (win && comeHome()) win.close()
  }

  onUnmounted(() => {
    for (const id of [...jobs.keys()]) cancel(id)
    const win = popup.value
    popup.value = null
    if (win) win.close()
  })

  return { isOpen, hidden, blocked, open, close, frame, later, cancel }
}
