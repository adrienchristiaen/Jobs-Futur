import { test } from 'node:test'
import assert from 'node:assert/strict'
import { pastChange, subsHtml, sparkSvg, professionHtml, professionFor } from '../src/subs.js'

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


const prof = {
  slug: 'avocats', label: 'Avocats', titles: ['avocat'],
  history: [[2004, 42609], [2024, 75681]], basis: 'jan1',
  outlook: [[2030, 80700, 70600, 96000], [2035, 82000, 69000, 101000]],
  sources: [{ label: 'Justice', url: 'https://x', accessed: '2026-11-21' }],
  exercise: { year: 2024, parts: [['libéral', 0.975], ['salariés', 0.025]], summary: 'Presque tous libéraux.' },
  drivers: 'Le marché.', official_projection: null,
  studies: [{ who: 'CNB', when: '2026', url: 'https://y', what: '4 132 élèves-avocats.' }],
}

test('a profession shows registry count, exercise, projection and studies', () => {
  const html = professionHtml(prof, { target: 2035, esc, highlight: 'avocats', testNote: 'Pas assez d’essais.' })
  assert.match(html, /75\s681<\/b> au 1<sup>er<\/sup> janv. 2024 · \+78\u202f% depuis 2004/)
  assert.match(html, /<details class="prof is-you" aria-current="true" open>/)
  assert.match(html, /82\s000<\/b> en 2035/)
  assert.match(html, /salariés 2,5\u202f%/)
  assert.match(html, /Ce que disent les études[\s\S]*4 132 élèves-avocats/)
  assert.match(html, /ton métier/)
})

test('job titles are matched to professions by their start', () => {
  assert.equal(professionFor('Avocat / Avocate fiscaliste', [prof]), 'avocats')
  assert.equal(professionFor('Juriste', [prof]), null)
})

test('a series with gaps says why there is no projection', () => {
  const html = professionHtml({ ...prof, outlook: [], no_projection: 'gaps' }, { target: 2035, esc })
  assert.match(html, /années manquantes/)
})
