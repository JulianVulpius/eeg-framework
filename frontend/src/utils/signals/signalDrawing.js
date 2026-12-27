import { fixedNumber } from '@/utils/numberText'
import { channelRange } from '@/utils/signals/lsl'

const LABEL_WIDTH = 64
const VALUE_WIDTH = 72
const isMissing = (value) => value === null || value === undefined

function drawFrame (ctx, lane, { grid }) {
  const bottom = lane.top + lane.height - 0.5
  ctx.strokeStyle = grid
  ctx.lineWidth = 1
  ctx.beginPath()
  ctx.moveTo(lane.left, bottom)
  ctx.lineTo(lane.left + lane.width, bottom)
  ctx.stroke()
}

function drawTexts (ctx, lane, { text }, name, last, unit) {
  const middle = lane.top + lane.height / 2
  ctx.fillStyle = text
  ctx.fillText(name.slice(0, 10), 4, middle)
  if (last === null) return
  const value = Math.abs(last) >= 100 ? Math.round(last) : fixedNumber(last, 1)
  ctx.fillText(`${value}${unit}`, lane.left + lane.width + 8, middle)
}

function drawCurve (ctx, points, isReduced) {
  let isOpen = false
  const goTo = (x, y) => {
    if (isOpen) ctx.lineTo(x, y)
    else ctx.moveTo(x, y)
    isOpen = true
  }
  ctx.beginPath()
  for (const { x, low, high } of points) {
    if (isMissing(low) || isMissing(high)) {
      isOpen = false
      continue
    }
    if (isReduced) goTo(x, low)
    goTo(x, high)
  }
  ctx.stroke()
}

function drawDots (ctx, points) {
  for (const { x, high } of points) {
    if (isMissing(high)) continue
    ctx.beginPath()
    ctx.arc(x, high, 2.5, 0, Math.PI * 2)
    ctx.fill()
  }
}

export function drawSignals (ctx, { width, laneHeight, channels, unit = '', buffer, windowS, isReduced, colours }) {
  const plot = { left: LABEL_WIDTH, width: Math.max(10, width - LABEL_WIDTH - VALUE_WIDTH), height: laneHeight }
  const start = buffer.latest === null ? 0 : buffer.latest - windowS
  const xOf = (time) => plot.left + ((time - start) / windowS) * plot.width
  const isSingle = channels.length === 1
  ctx.font = '11px system-ui, sans-serif'
  ctx.textBaseline = 'middle'

  channels.forEach((name, channel) => {
    const lane = { ...plot, top: channel * laneHeight }
    drawFrame(ctx, lane, colours)
    drawTexts(ctx, lane, colours, String(name || `ch${channel + 1}`), buffer.last(channel), unit)
    if (!buffer.size) return

    const [low, high] = channelRange(buffer, channel)
    const yOf = (value) => (isMissing(value) ? value : lane.top + 3 + (1 - (value - low) / (high - low)) * (lane.height - 6))
    const points = Array.from({ length: buffer.size }, (_, index) => ({
      x: xOf(buffer.t[index]), low: yOf(buffer.min[index]?.[channel]), high: yOf(buffer.max[index]?.[channel])
    }))
    ctx.strokeStyle = colours.line
    ctx.lineWidth = isSingle ? 2 : 1
    drawCurve(ctx, points, isReduced)
    if (isReduced || !isSingle) return
    ctx.fillStyle = colours.line
    drawDots(ctx, points)
  })
}
