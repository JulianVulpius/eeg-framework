const ECC_PER_BLOCK_M = [-1, 10, 16, 26, 18, 24, 16, 18, 22, 22, 26, 30, 22, 22, 24, 24, 28, 28, 26, 26, 26]
const BLOCKS_M = [-1, 1, 1, 1, 2, 2, 4, 4, 4, 5, 5, 5, 8, 9, 9, 10, 10, 11, 13, 14, 16]
const MAX_VERSION = 20
const FORMAT_BITS_M = 0

function gfMultiply(x, y) {
  let z = 0
  for (let i = 7; i >= 0; i--) {
    z = (z << 1) ^ ((z >>> 7) * 0x11d)
    z ^= ((y >>> i) & 1) * x
  }
  return z & 0xff
}

function rsDivisor(degree) {
  const result = new Array(degree).fill(0)
  result[degree - 1] = 1
  let root = 1
  for (let i = 0; i < degree; i++) {
    for (let j = 0; j < degree; j++) {
      result[j] = gfMultiply(result[j], root)
      if (j + 1 < degree) result[j] ^= result[j + 1]
    }
    root = gfMultiply(root, 0x02)
  }
  return result
}

function rsRemainder(data, divisor) {
  const result = new Array(divisor.length).fill(0)
  for (const b of data) {
    const factor = b ^ result.shift()
    result.push(0)
    divisor.forEach((coef, i) => { result[i] ^= gfMultiply(coef, factor) })
  }
  return result
}

function rawDataModules(ver) {
  let result = (16 * ver + 128) * ver + 64
  if (ver >= 2) {
    const numAlign = Math.floor(ver / 7) + 2
    result -= (25 * numAlign - 10) * numAlign - 55
    if (ver >= 7) result -= 36
  }
  return result
}

const dataCodewords = (ver) => Math.floor(rawDataModules(ver) / 8) - ECC_PER_BLOCK_M[ver] * BLOCKS_M[ver]

function alignmentPositions(ver, size) {
  if (ver === 1) return []
  const numAlign = Math.floor(ver / 7) + 2
  const step = Math.floor((ver * 8 + numAlign * 3 + 5) / (numAlign * 4 - 4)) * 2
  const result = [6]
  for (let pos = size - 7; result.length < numAlign; pos -= step) result.splice(1, 0, pos)
  return result
}

function utf8Bytes(text) {
  return Array.from(new TextEncoder().encode(String(text)))
}

function chooseVersion(byteCount) {
  for (let ver = 1; ver <= MAX_VERSION; ver++) {
    const countBits = ver < 10 ? 8 : 16
    if (4 + countBits + byteCount * 8 <= dataCodewords(ver) * 8) return ver
  }
  throw new Error('Text too long for a QR code')
}

function encodeData(bytes, ver) {
  const bits = []
  const push = (value, length) => { for (let i = length - 1; i >= 0; i--) bits.push((value >>> i) & 1) }
  push(0b0100, 4)
  push(bytes.length, ver < 10 ? 8 : 16)
  bytes.forEach(b => push(b, 8))
  const capacity = dataCodewords(ver) * 8
  push(0, Math.min(4, capacity - bits.length))
  push(0, (8 - (bits.length % 8)) % 8)
  const codewords = []
  for (let i = 0; i < bits.length; i += 8) codewords.push(parseInt(bits.slice(i, i + 8).join(''), 2))
  for (let pad = 0xec; codewords.length < dataCodewords(ver); pad ^= 0xec ^ 0x11) codewords.push(pad)
  return codewords
}

function addEccAndInterleave(data, ver) {
  const numBlocks = BLOCKS_M[ver]
  const eccLen = ECC_PER_BLOCK_M[ver]
  const rawCodewords = Math.floor(rawDataModules(ver) / 8)
  const numShortBlocks = numBlocks - (rawCodewords % numBlocks)
  const shortBlockLen = Math.floor(rawCodewords / numBlocks)
  const divisor = rsDivisor(eccLen)
  const blocks = []
  for (let i = 0, k = 0; i < numBlocks; i++) {
    const dat = data.slice(k, k + shortBlockLen - eccLen + (i < numShortBlocks ? 0 : 1))
    k += dat.length
    const ecc = rsRemainder(dat, divisor)
    if (i < numShortBlocks) dat.push(0)
    blocks.push(dat.concat(ecc))
  }
  const result = []
  for (let i = 0; i < blocks[0].length; i++) {
    blocks.forEach((block, j) => {
      if (i !== shortBlockLen - eccLen || j >= numShortBlocks) result.push(block[i])
    })
  }
  return result
}

function buildBase(ver) {
  const size = ver * 4 + 17
  const modules = Array.from({ length: size }, () => new Array(size).fill(false))
  const isFunction = Array.from({ length: size }, () => new Array(size).fill(false))
  const set = (x, y, dark) => { modules[y][x] = dark; isFunction[y][x] = true }

  for (let i = 0; i < size; i++) { set(6, i, i % 2 === 0); set(i, 6, i % 2 === 0) }

  const finder = (cx, cy) => {
    for (let dy = -4; dy <= 4; dy++) {
      for (let dx = -4; dx <= 4; dx++) {
        const dist = Math.max(Math.abs(dx), Math.abs(dy))
        const x = cx + dx
        const y = cy + dy
        if (x >= 0 && x < size && y >= 0 && y < size) set(x, y, dist !== 2 && dist !== 4)
      }
    }
  }
  finder(3, 3); finder(size - 4, 3); finder(3, size - 4)

  const align = alignmentPositions(ver, size)
  align.forEach((ay, i) => align.forEach((ax, j) => {
    const last = align.length - 1
    if ((i === 0 && j === 0) || (i === 0 && j === last) || (i === last && j === 0)) return
    for (let dy = -2; dy <= 2; dy++) {
      for (let dx = -2; dx <= 2; dx++) set(ax + dx, ay + dy, Math.max(Math.abs(dx), Math.abs(dy)) !== 1)
    }
  }))

  drawFormat(set, size, 0)
  if (ver >= 7) {
    let rem = ver
    for (let i = 0; i < 12; i++) rem = (rem << 1) ^ ((rem >>> 11) * 0x1f25)
    const bits = (ver << 12) | rem
    for (let i = 0; i < 18; i++) {
      const dark = ((bits >>> i) & 1) === 1
      const a = size - 11 + (i % 3)
      const b = Math.floor(i / 3)
      set(a, b, dark); set(b, a, dark)
    }
  }
  return { size, modules, isFunction, set }
}

function drawFormat(set, size, mask) {
  const data = (FORMAT_BITS_M << 3) | mask
  let rem = data
  for (let i = 0; i < 10; i++) rem = (rem << 1) ^ ((rem >>> 9) * 0x537)
  const bits = ((data << 10) | rem) ^ 0x5412
  const bit = (i) => ((bits >>> i) & 1) === 1
  for (let i = 0; i <= 5; i++) set(8, i, bit(i))
  set(8, 7, bit(6)); set(8, 8, bit(7)); set(7, 8, bit(8))
  for (let i = 9; i < 15; i++) set(14 - i, 8, bit(i))
  for (let i = 0; i < 8; i++) set(size - 1 - i, 8, bit(i))
  for (let i = 8; i < 15; i++) set(8, size - 15 + i, bit(i))
  set(8, size - 8, true)
}

function drawCodewords(base, codewords) {
  const { size, modules, isFunction } = base
  let i = 0
  for (let right = size - 1; right >= 1; right -= 2) {
    if (right === 6) right = 5
    for (let vert = 0; vert < size; vert++) {
      for (let j = 0; j < 2; j++) {
        const x = right - j
        const upward = ((right + 1) & 2) === 0
        const y = upward ? size - 1 - vert : vert
        if (!isFunction[y][x] && i < codewords.length * 8) {
          modules[y][x] = ((codewords[i >>> 3] >>> (7 - (i & 7))) & 1) === 1
          i++
        }
      }
    }
  }
}

const MASKS = [
  (x, y) => (x + y) % 2 === 0,
  (x, y) => y % 2 === 0,
  (x) => x % 3 === 0,
  (x, y) => (x + y) % 3 === 0,
  (x, y) => (Math.floor(x / 3) + Math.floor(y / 2)) % 2 === 0,
  (x, y) => ((x * y) % 2) + ((x * y) % 3) === 0,
  (x, y) => (((x * y) % 2) + ((x * y) % 3)) % 2 === 0,
  (x, y) => (((x + y) % 2) + ((x * y) % 3)) % 2 === 0
]

function applyMask(modules, isFunction, mask) {
  return modules.map((row, y) => row.map((dark, x) => (isFunction[y][x] ? dark : dark !== MASKS[mask](x, y))))
}

const FINDER_LIKE = [true, false, true, true, true, false, true]

function longRuns(line) {
  let score = 0
  let run = 1
  for (let i = 1; i <= line.length; i++) {
    if (i < line.length && line[i] === line[i - 1]) { run++; continue }
    if (run >= 5) score += 3 + (run - 5)
    run = 1
  }
  return score
}

function finderLikeParts(line) {
  const isLight = (at) => !line[at]
  let score = 0
  for (let start = 0; start + 7 <= line.length; start++) {
    if (!FINDER_LIKE.every((dark, at) => line[start + at] === dark)) continue
    const lightBefore = [1, 2, 3, 4].every(distance => isLight(start - distance))
    const lightAfter = [7, 8, 9, 10].every(distance => isLight(start + distance))
    if (lightBefore || lightAfter) score += 40
  }
  return score
}

function sameSquares(modules) {
  let score = 0
  for (let y = 0; y + 1 < modules.length; y++) {
    for (let x = 0; x + 1 < modules.length; x++) {
      const square = [modules[y][x], modules[y][x + 1], modules[y + 1][x], modules[y + 1][x + 1]]
      if (square.every(dark => dark === square[0])) score += 3
    }
  }
  return score
}

function darkShare(modules) {
  const dark = modules.flat().filter(Boolean).length
  return Math.floor(Math.abs((dark * 100) / modules.length ** 2 - 50) / 5) * 10
}

function penalty(modules) {
  const lines = modules.flatMap((row, index) => [row, modules.map(other => other[index])])
  const ofLines = lines.reduce((sum, line) => sum + longRuns(line) + finderLikeParts(line), 0)
  return ofLines + sameSquares(modules) + darkShare(modules)
}

export function qrMatrix(text) {
  const bytes = utf8Bytes(text)
  const ver = chooseVersion(bytes.length)
  const codewords = addEccAndInterleave(encodeData(bytes, ver), ver)
  let best = null
  for (let mask = 0; mask < 8; mask++) {
    const base = buildBase(ver)
    drawCodewords(base, codewords)
    const masked = applyMask(base.modules, base.isFunction, mask)
    const setOnMasked = (x, y, dark) => { masked[y][x] = dark }
    drawFormat(setOnMasked, base.size, mask)
    const score = penalty(masked)
    if (!best || score < best.score) best = { score, matrix: masked }
  }
  return best.matrix
}

export function qrSvg(text, { scale = 4, margin = 4 } = {}) {
  const matrix = qrMatrix(text)
  const size = matrix.length + margin * 2
  let path = ''
  matrix.forEach((row, y) => row.forEach((dark, x) => {
    if (dark) path += `M${x + margin} ${y + margin}h1v1h-1z`
  }))
  const px = size * scale
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${px}" height="${px}" viewBox="0 0 ${size} ${size}" shape-rendering="crispEdges" role="img">` +
    `<rect width="${size}" height="${size}" fill="#fff"/><path d="${path}" fill="#000"/></svg>`
}

export const QR_INTERNALS = { dataCodewords, alignmentPositions, chooseVersion, rsRemainder, rsDivisor }
