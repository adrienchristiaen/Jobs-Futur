import { test } from 'node:test'
import assert from 'node:assert/strict'
import { metierHtml, groupFiguresHtml } from '../src/metier.js'

const esc = (s) => String(s)
const fiche = {
  label: 'Data engineer', cadre: true, reglemente: false, numerique: true,
  definition: ['Collecte des données.'], acces: ['Bac + 5.'],
  savoir_faire: ['Modéliser une base', 'Rédiger'], coeur: ['Modéliser une base'],
  savoirs: ['Python'], contextes: ['Télétravail'],
}
const group = {
  history: [[2004, 100000], [2024, 200000]],
  outlook: [[2030, 220000, 180000, 260000], [2035, 230000, 170000, 300000]],
  fragile: [],
}

test('the sheet is about the searched job, not the family', () => {
  const html = metierHtml(fiche, { code: 'M1811', title: 'Big data engineer', figures: '', esc })
  assert.match(html, /<h2 id="sheet-title">Data engineer<\/h2>/)
  assert.match(html, /Tu cherchais <b>Big data engineer<\/b>/)
  assert.match(html, /<li class="core">Modéliser une base <small>cœur de métier<\/small><\/li>/)
  assert.match(html, /emploi de cadre/)
  assert.match(html, /fiche M1811/)
})

test('no "you searched" note when the title is the job itself', () => {
  assert.doesNotMatch(metierHtml(fiche, { code: 'M1811', title: 'data engineer', figures: '', esc }), /Tu cherchais/)
})

test('group figures say plainly they are not the job alone', () => {
  const html = groupFiguresHtml({ label: 'Data engineer', group, groupLabel: "Ingénieurs de l'informatique", target: 2035, ai: { lo: -0.39, hi: 0.01 }, aiFamily: 'Informatique', esc })
  assert.match(html, /ne compte pas les « Data engineer » à part/)
  assert.match(html, /pas ceux du métier seul/)
  assert.match(html, /230\s000<\/b> en 2035/)
  assert.match(html, /de −39 % à \+1 %/)
})

test('fragile groups give the actual reason', () => {
  const html = groupFiguresHtml({ label: 'X', group: { ...group, fragile: ['saut de plus de 15 % en un an'] }, groupLabel: 'G', target: 2035, ai: null, aiFamily: 'F', esc })
  assert.match(html, /Pas de projection fiable pour ce groupe \(saut de plus de 15 % en un an\)/)
})
