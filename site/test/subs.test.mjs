import { test } from 'node:test'
import assert from 'node:assert/strict'
import { pastChange, subsHtml, sparkSvg } from '../src/subs.js'

const esc = (s) => String(s)
const sub = (code, label, fragile = []) => ({
  code,
  label,
  history: [[2004, 100000], [2024, 200000]],
  outlook: [[2030, 210000, 180000, 250000], [2035, 215000, 170000, 270000]],
  fragile,
})

test('past change compares first and last published years', () => {
  assert.deepEqual(pastChange(sub('A', 'a')), { from: 2004, to: 2024, text: '+100\u202f%' })
})

test('the searched sub-family is highlighted', () => {
  const html = subsHtml([sub('L5X91', 'Juristes'), sub('L5X92', 'RH')], { target: 2035, highlight: 'L5X91', esc })
  assert.match(html, /is-you[^>]*aria-current="true"[\s\S]*Juristes[\s\S]*ton métier/)
  assert.equal(html.match(/ton métier/g).length, 1)
  assert.match(html, /215\s000<\/b> en 2035/)
})

test('fragile sub-families get no projection', () => {
  const html = subsHtml([sub('X', 'Petit', ['moins de 50 000 personnes'])], { target: 2035, esc })
  assert.match(html, /pas de projection fiable/)
  assert.doesNotMatch(html, /zone probable/)
})

test('sparkline draws past and projection', () => {
  const svg = sparkSvg(sub('A', 'a'), 2035)
  assert.match(svg, /sp-past/)
  assert.match(svg, /sp-proj/)
})
