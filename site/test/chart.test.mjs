import { test } from 'node:test'
import assert from 'node:assert/strict'
import { niceTicks, scaleLinear, chartSvg } from '../src/chart.js'
import { terrain } from '../src/curve.js'

const family = {
  label: 'Test',
  history: [[2004, 100], [2014, 150], [2024, 200]],
  outlook: [[2025, 210, 190, 230], [2030, 250, 180, 330]],
}

test('scale maps domain ends to range ends', () => {
  const s = scaleLinear([0, 10], [100, 0])
  assert.equal(s(0), 100)
  assert.equal(s(10), 0)
})

test('nice ticks are round and cover the domain', () => {
  const t = niceTicks(87, 333, 5)
  assert.ok(t[0] <= 87 && t.at(-1) >= 333)
  assert.ok(t.every((v) => v % 50 === 0))
})

test('chart contains history, band and present marker', () => {
  const svg = chartSvg(family, 600, 300)
  assert.match(svg, /class="hist"/)
  assert.match(svg, /class="band"/)
  assert.match(svg, /aujourd/)
  assert.ok(!svg.includes('NaN'))
})

test('narrow charts drop alternate year ticks', () => {
  const wide = (chartSvg(family, 800, 300).match(/class="xt"/g) || []).length
  const narrow = (chartSvg(family, 360, 300).match(/class="xt"/g) || []).length
  assert.ok(narrow < wide)
})

test('terrain has one height per column, higher ground for more jobs', () => {
  const t = terrain(family, 100, { top: 20, bottom: 80 })
  assert.equal(t.center.length, 100)
  assert.ok(t.center[0] > t.center[60])
  assert.ok(t.lower.every((y, i) => y >= t.upper[i]))
  assert.equal(t.presentX, Math.round(t.xOf(2024)))
})

import { signalSvg } from '../src/chart.js'

test('signal chart draws the series, the normal range and the ChatGPT marker', () => {
  const series = [['2021T1', -0.06], ['2022T4', 0.07], ['2023T1', 0.08], ['2025T4', 0.08]]
  const svg = signalSvg(series, { min: -0.12, max: 0.08 }, 600, 260)
  assert.match(svg, /class="sig-line"/)
  assert.match(svg, /class="sig-band"/)
  assert.match(svg, /ChatGPT/)
  assert.ok(!svg.includes('NaN'))
})

test('signal chart also draws monthly series with a custom cut', () => {
  const series = ['2022-11', '2022-12', '2023-01'].map((m, i) => [m, i * 0.01])
  const svg = signalSvg(series, { min: -0.05, max: 0.05 }, 400, 200, { cutAt: '2022-12', yearStart: '-01', label: 'Offres' })
  assert.match(svg, /aria-label="Offres"/)
  assert.match(svg, />2023</)
})

test('chart can show the AI range as its own area', () => {
  const fam = { label: 'X', history: [[2020, 100], [2024, 110]], outlook: [[2030, 120, 100, 140]] }
  const svg = chartSvg(fam, 600, 300, null, [[2030, 80, 115]])
  assert.match(svg, /class="ai-band"/)
})
