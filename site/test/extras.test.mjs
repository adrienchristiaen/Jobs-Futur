import { test } from 'node:test'
import assert from 'node:assert/strict'
import { measuresHtml, outlook2030Html, wagesHtml, regionMapSvg, regionPanelHtml, euros, agreementWord } from '../src/extras.js'

const esc = (s) => String(s)

test('euros rounds to tens with a French thousands separator', () => {
  assert.equal(euros(2364), '2 360 €')
})

test('agreement words follow the correlation', () => {
  assert.equal(agreementWord(0.9), 'très proches')
  assert.equal(agreementWord(0.6), 'assez proches')
  assert.equal(agreementWord(0.2), 'différents')
})

test('measures show each source with its rank among families', () => {
  const html = measuresHtml({ oit: 0.95, aioe: 0.9, gpt: 0.1, usage: 0.5 }, esc)
  assert.match(html, /OIT/)
  assert.match(html, /style="width:95%"/)
  assert.match(html, /ne sont pas d'accord/)
})

test('measures agreeing say so', () => {
  assert.match(measuresHtml({ oit: 0.9, aioe: 0.85, gpt: 0.95, usage: 0.8 }, esc), /concordent/)
})

test('2030 outlook speaks in plain words and flags the date', () => {
  const html = outlook2030Html({ employment_2019: 100000, net_creation: 10000, retirements: 30000, needs: 40000, young: 25000, gap: 15000 }, esc)
  assert.match(html, /40 000/)
  assert.match(html, /40 % des emplois de 2019/)
  assert.match(html, /avant ChatGPT/)
  assert.match(html, /15 000 postes/)
})

test('2030 outlook says when young entrants exceed needs', () => {
  const html = outlook2030Html({ employment_2019: 100000, net_creation: 0, retirements: 10000, needs: 10000, young: 20000, gap: -10000 }, esc)
  assert.match(html, /plus de jeunes débutants que de postes/)
})

test('wages handle an unknown top quartile', () => {
  const html = wagesHtml({ p25: 2800, median: 3600, p75: null }, { median: 2360 }, esc)
  assert.match(html, /3 600/)
  assert.match(html, /plus de 4 170/)
  assert.match(html, /au-dessus/)
})

const GEO = { width: 100, height: 100, regions: [{ code: '11', name: 'Île-de-France', d: 'M0,0L1,1Z' }, { code: '53', name: 'Bretagne', d: 'M2,2L3,3Z' }] }

test('region map colours regions and marks the selected one', () => {
  const svg = regionMapSvg(GEO, { 11: { spec: 2 }, 53: { spec: 0.5 } }, '53')
  assert.match(svg, /data-region="11"/)
  assert.match(svg, /aria-pressed="true"[^>]*data-region="53"|data-region="53"[^>]*aria-pressed="true"/)
  assert.match(svg, /<title>Île-de-France/)
})

test('region panel gives jobs, wage and 2030 needs', () => {
  const html = regionPanelHtml('Bretagne', { emp: 31490, spec: 0.86, wage: 3200, needs: 11700 }, esc)
  assert.match(html, /31 490/)
  assert.match(html, /un peu moins présent/)
  assert.match(html, /3 200/)
  assert.match(html, /11 700/)
})

import { essentialsHtml, fmtApprox } from '../src/extras.js'

test('approximate numbers drop false precision', () => {
  assert.equal(fmtApprox(1037722), '1,04 million')
  assert.equal(fmtApprox(857957), '858 000')
  assert.equal(fmtApprox(8100), '8 100')
})

test('essentials speak plainly about jobs, AI, retirements and pay', () => {
  const html = essentialsHtml({
    v: { kind: 'uncertain', year: 2030, lean: 'plutôt en hausse' },
    level: { kind: 'high', label: 'Forte' },
    senior: 0.23,
    retireBy: 2035,
    wages: { median: 2000 },
    allMedian: 2360,
  }, esc)
  assert.match(html, /peut aussi bien monter que baisser/)
  assert.match(html, /plutôt en hausse/)
  assert.match(html, /Très exposé à l'IA/)
  assert.match(html, /23 %/)
  assert.match(html, /2035/)
  assert.match(html, /2 000 €/)
  assert.match(html, /en dessous de la moyenne/)
})

test('essentials skip what is unknown', () => {
  const html = essentialsHtml({ v: { kind: 'up', year: 2040 }, level: null, senior: null, wages: null }, esc)
  assert.match(html, /plus d'emplois en 2040/)
  assert.doesNotMatch(html, /retraite|Salaire|IA/)
})

import { aiRange } from '../src/extras.js'

const FAM = {
  history: [[2024, 100]],
  scenarios: {
    'ia-passe': { path: [[2030, 106], [2035, 108]] },
    'ia-rupture': { path: [[2030, 80], [2035, 76]] },
    'crise-2008': { path: [[2035, 50]] },
  },
}

test('AI range spans the AI scenarios only', () => {
  assert.deepEqual(aiRange(FAM, 2035), { lo: -0.24, hi: 0.08 })
  assert.equal(aiRange({ history: [[2024, 1]], scenarios: {} }, 2035), null)
})

test('essentials show the AI range next to the trend', () => {
  const html = essentialsHtml({ v: { kind: 'up', year: 2035 }, ai: { lo: -0.24, hi: 0.08 }, trend: 0.18 }, esc)
  assert.match(html, /Avec l'IA/)
  assert.match(html, /entre −24\u202f% et \+8\u202f%/)
  assert.match(html, /\+18\u202f%/)
})

test('fragile families say why', () => {
  const html = essentialsHtml({ v: { kind: 'fragile', year: 2030, reasons: ['petite famille'] } }, esc)
  assert.match(html, /trop fragiles/)
})
