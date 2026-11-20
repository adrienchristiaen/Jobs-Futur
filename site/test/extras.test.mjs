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
