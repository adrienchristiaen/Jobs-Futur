import { test } from 'node:test'
import assert from 'node:assert/strict'
import { dashboardHtml } from '../src/dashboard.js'

const esc = (s) => String(s)
const names = { 'ia-rythme': 'IA au rythme actuel', 'ia-chomage': 'Rupture IA' }
const d = {
  start: '2022T4', last: '2026T2', verdict: 'ia-rythme', total: { seekers_yoy: 0.021, threshold: 0.06 },
  predictions: { 'ia-rythme': -0.066, 'ia-chomage': -0.032 },
  signals: {
    offers: { slope: -0.0756, band: [-0.033, 0.035], verdict: 'ia-rythme' },
    seekers: { slope: -0.0323, band: [-0.016, 0.016], verdict: 'ia-chomage' },
  },
  crisis: { yoy: -0.143, verdict: 'pas-de-crise' },
}

test('dashboard: one line per signal, nearest scenario named, caveat present', () => {
  const html = dashboardHtml(d, names, esc)
  assert.match(html, /Offres d'emploi/)
  assert.match(html, /−7,6 % par an/)
  assert.match(html, /IA au rythme actuel/)
  assert.match(html, /Rupture IA/)
  assert.match(html, /−14 % sur un an/)
  assert.match(html, /pas la preuve/)
  assert.match(html, /Emploi total/)
  assert.match(html, /\+2,1 %/)
  assert.match(html, /<h3>[^<]*IA au rythme actuel/)
})

test('inside the noise band: reads as Tendance', () => {
  const calm = { ...d, verdict: 'tendance', signals: { offers: { slope: 0.01, band: [-0.03, 0.03], verdict: 'tendance' }, seekers: { slope: 0, band: [-0.02, 0.02], verdict: 'tendance' } } }
  assert.match(dashboardHtml(calm, names, esc), /Tendance/)
})

test('global verdict wording for each case', () => {
  for (const [v, re] of [['crise', /Crise/], ['ia-chomage', /Rupture IA/], ['crise-ou-rupture', /surveiller/]]) {
    assert.match(dashboardHtml({ ...d, verdict: v }, names, esc), re)
  }
})

test('GDP line: last quarters, official reading, levels shown for information', () => {
  const gdp = { quarters: [['2026T1', -0.2], ['2026T2', 0.0], ['2026T3', -0.2]], recession: false, since: null, levels_down: true }
  const html = dashboardHtml({ ...d, gdp }, names, esc)
  assert.match(html, /PIB/)
  assert.match(html, /−0,2 %, 0,0 %, −0,2 %/)
  assert.match(html, /pas de récession au sens officiel/)
  assert.match(html, /en niveau, le PIB recule/)
  const rec = dashboardHtml({ ...d, verdict: 'crise', gdp: { ...gdp, recession: true, since: '2026T2' } }, names, esc)
  assert.match(rec, /récession depuis/)
})

test('v12 : la ligne de robustesse dit si les deux mesures concordent', async () => {
  const { robustLine } = await import('../src/dashboard.js')
  const signals = { offers: { slope: -0.052 }, seekers: { slope: -0.0225 } }
  assert.equal(robustLine(null), '')
  assert.match(robustLine({ concordance: 'concordent', signals }), /même verdict/)
  assert.match(robustLine({ concordance: 'divergent', signals }), /verdict différent/)
  assert.match(robustLine({ concordance: 'concordent', signals }), /\+2,3 %/)
})
