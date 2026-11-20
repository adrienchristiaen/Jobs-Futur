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
