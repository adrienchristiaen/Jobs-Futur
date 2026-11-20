import { test } from 'node:test'
import assert from 'node:assert/strict'
import { scenarioSummary, exposureLevel } from '../src/scenario.js'
import { chartSvg } from '../src/chart.js'

const family = {
  label: 'Test',
  history: [[2004, 100], [2024, 200]],
  outlook: [[2025, 202, 190, 215], [2030, 210, 170, 260]],
  scenarios: {
    'ia-passe': { path: [[2025, 201], [2030, 189]] },
    'crise-2008': { path: [[2025, 202], [2030, 205]], net: false },
    'crise-covid': { path: [[2025, 202], [2030, 190]], net: null },
  },
}

test('summary compares the scenario with the central path in 2030', () => {
  const s = scenarioSummary(family, 'ia-passe')
  assert.equal(s.year, 2030)
  assert.equal(s.value, 189)
  assert.equal(Math.round(s.vsCentral * 100), -10)
  assert.equal(s.caveat, null)
})

test('crisis without a net effect says so', () => {
  assert.match(scenarioSummary(family, 'crise-2008').caveat, /bruit/)
})

test('raw covid measure carries its own caveat', () => {
  assert.match(scenarioSummary(family, 'crise-covid').caveat, /brut/)
})

test('missing scenario returns null', () => {
  assert.equal(scenarioSummary(family, 'budget-gel'), null)
})

test('exposure levels follow the share of highly exposed jobs', () => {
  assert.equal(exposureLevel({ index: 0.02, share_high: 0 }).label, 'Faible')
  assert.equal(exposureLevel({ index: 0.3, share_high: 0.5 }).label, 'Forte')
})

test('chart draws the scenario line and keeps it in range', () => {
  const svg = chartSvg(family, 600, 300, family.scenarios['ia-passe'].path)
  assert.match(svg, /class="scen"/)
  assert.ok(!svg.includes('NaN'))
})
