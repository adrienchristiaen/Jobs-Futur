import { test } from 'node:test'
import assert from 'node:assert/strict'
import { metierHtml, groupFiguresHtml, countHtml, marketHtml } from '../src/metier.js'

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

test('headcount ladder: finest group, then the job alone when an estimate exists', () => {
  const g = { code: 'M2X93', label: 'Experts SI', people: 166100 }
  const without = countHtml({ label: 'Data engineer', group: g }, esc)
  assert.match(without, /Experts SI/)
  assert.match(without, /166/)
  assert.match(without, /recensement 2022/)
  assert.match(without, /Aucune source publique ne compte les « Data engineer » seuls/)
  const est = { low: 9000, mid: 18000, high: 36000, share: 0.11, offers: 2100, group_offers: 19000, date: '2026-11' }
  const check = { offers: { n: 18, inside: 17 }, offers_shared: { n: 7, inside: 6 }, source: 'https://zenodo.org/records/24139436' }
  const withEst = countHtml({ label: 'Data engineer', group: g, estimate: est }, esc, check)
  assert.match(withEst, /entre 9\D?000 et 36\D?000/)
  assert.match(withEst, /11 %/)
  assert.match(withEst, /6 sur 7/)
  assert.match(withEst, /zenodo/)
})

test('no group, no block', () => {
  assert.equal(countHtml({ label: 'X' }, esc), '')
})

test('job market block: offers, job seekers and share over the years', () => {
  const market = {
    periods: ['2021T4', '2022T4', '2023T4', '2024T4', '2025T4', '2026T2'],
    offers: [5320, 5750, 6910, 8260, 9790, 9840],
    seekers: [470, 510, 770, 1660, 2100, 2090],
    share: [0.151, 0.13, 0.1, 0.09, 0.088, 0.088],
  }
  const html = marketHtml(market, 'Data engineer', esc)
  assert.match(html, /<svg/)
  assert.match(html, /5\D?320 en 2021/)
  assert.match(html, /9\D?840 à mi-2026/)
  assert.match(html, /×\s?1,8/)
  assert.match(html, /×\s?4,4/)
  assert.match(html, /15 % .* 9 %/)
  assert.match(html, /pas des effectifs/)
})

test('no market data, no block', () => {
  assert.equal(marketHtml(undefined, 'X', esc), '')
})
