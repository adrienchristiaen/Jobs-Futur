import { test } from 'node:test'
import assert from 'node:assert/strict'
import { jobPaths, jobCurveHtml, marketSvg } from '../src/job-curve.js'

const esc = (s) => String(s)
const family = {
  history: [[2023, 800], [2024, 1000]],
  outlook: [[2025, 1050, 1000, 1100], [2026, 1100, 1000, 1200], [2035, 1650, 1200, 2000]],
  scenarios: { 'ia-rythme': { path: [[2025, 1000], [2026, 1000], [2035, 500]] }, 'crise-2008': { path: [[2026, 1100], [2035, 1650]] }, 'ia-chomage': { path: [[2026, 1000], [2035, 100]] } },
}
const fiche = { label: 'Data engineer', history: { years: [2021, 2024], mid: [7400, 13000] }, estimate: { low: 10000, mid: 20000, high: 40000, date: '2026T2' } }

test('job paths start from today\'s estimate and follow the family in each scenario', () => {
  const p = jobPaths({ fiche, family })
  assert.deepEqual(p.anchor, [2026, 20000])
  assert.deepEqual(p.past, [[2021, 7400], [2024, 13000]])
  const at = (key, y) => p.scenarios.find((s) => s.key === key).points.find((q) => q[0] === y)[1]
  assert.equal(at('tendance', 2035), 30000)
  assert.equal(at('ia-rythme', 2035), 10000)
  assert.equal(at('ia-chomage', 2035), 2000)
  assert.equal(p.scenarios.length, 4)
  assert.deepEqual(p.band.at(-1), [2035, 15000, 60000])
})

test('a registry profession starts from its last official count, without a margin', () => {
  const p = jobPaths({ fiche, family, prof: { history: [[2023, 4000], [2024, 5000]] } })
  assert.deepEqual(p.anchor, [2024, 5000])
  assert.equal(p.band, null)
  assert.equal(p.scenarios[0].points[0][0], 2024)
})

test('job curve html: chart, legend with 2035 values, honest method note', () => {
  const html = jobCurveHtml({ fiche, family }, esc)
  assert.match(html, /<svg/)
  assert.match(html, /Tendance/)
  assert.match(html, /Rupture IA/)
  assert.match(html, /ordre de grandeur/)
  assert.match(html, /suit sa famille/)
  assert.equal(jobCurveHtml({ fiche: { label: 'x' }, family }, esc), '')
})

test('market chart draws offers and seekers quarter by quarter up to the last one', () => {
  const svg = marketSvg({ periods: ['2025T1', '2025T2', '2026T2'], offers: [100, 120, 90], seekers: [50, null, 60] })
  assert.match(svg, /<svg/)
  assert.match(svg, /2026/)
  assert.equal((svg.match(/<polyline/g) || []).length, 2)
  assert.equal(marketSvg({ periods: ['2026T2'], offers: [1], seekers: [1] }), '')
})

test('chart maximum is rounded for readable ticks', async () => {
  const { niceMax } = await import('../src/job-curve.js')
  assert.equal(niceMax(44600), 50000)
  assert.equal(niceMax(11100), 20000)
  assert.equal(niceMax(2100), 2500)
})
