import { test } from 'node:test'
import assert from 'node:assert/strict'
import { metierHtml, keyFigures, layersSvg, layersHtml, methodHtml, qualityHtml, futureHtml } from '../src/metier.js'

const esc = (s) => String(s)
const fiche = {
  label: 'Data engineer', cadre: true, reglemente: false, numerique: true,
  definition: ['Collecte des données.'], acces: ['Bac + 5.'],
  savoir_faire: ['Modéliser une base', 'Rédiger'], coeur: ['Modéliser une base'],
  savoirs: ['Python'], contextes: ['Télétravail'],
  group: { code: 'M2X93', label: 'Experts SI', people: 166100, years: [2019, 2021, 2022], values: [150000, 160000, 166100], break: 2022 },
  estimate: { low: 7600, mid: 15200, high: 30400, share: 0.092, date: '2026T2' },
  market: { periods: ['2021T4', '2026T2'], offers: [5320, 9840], seekers: [470, 2090], share: [0.045, 0.092] },
  history: { years: [2021, 2022], mid: [7200, 9900] },
}
const family = { code: 'M2X', label: 'Informaticiens', history: [[2004, 300000], [2024, 600000]], outlook: [[2025, 610000, 590000, 630000], [2030, 650000, 600000, 700000]] }

test('the sheet stays short: title, figures, the rest folded', () => {
  const html = metierHtml(fiche, { code: 'M1811', title: 'data ingénieur', figures: '<FIG>', esc })
  assert.match(html, /<h2[^>]*>Data engineer<\/h2>/)
  assert.match(html, /Intitulé cherché : <b>data ingénieur<\/b>/)
  assert.ok(html.indexOf('<FIG>') < html.indexOf('<details'), 'figures before folded details')
  assert.match(html, /<details class="about"><summary>Le métier en bref<\/summary>/)
})

test('three key figures: people, job offers, family trend', () => {
  const html = keyFigures({ fiche, trend: { kind: 'up', year: 2030, change: 0.08, lo: -0.02, hi: 0.15 } }, esc)
  assert.equal((html.match(/class="keyfig /g) || []).length, 3)
  assert.match(html, /≈ 15\D?200/)
  assert.match(html, /×1,8/)
  assert.match(html, /\+8 %/)
})

test('a registry beats the estimate', () => {
  const html = keyFigures({ fiche, prof: { history: [[2024, 98000]] } }, esc)
  assert.match(html, /98\D?000/)
  assert.match(html, /registre officiel/)
  assert.doesNotMatch(html, /≈/)
})

test('no trend tile for fragile families', () => {
  const html = keyFigures({ fiche: { group: fiche.group }, trend: { kind: 'fragile' } }, esc)
  assert.equal((html.match(/class="keyfig /g) || []).length, 1)
})

test('log chart: bigger layers drawn higher, projection dashed, break joined by a dotted line', () => {
  const svg = layersSvg([
    { key: 'famille', points: [[2004, 300000], [2024, 600000], [2030, 650000]], dashedFrom: 2025 },
    { key: 'groupe', points: [[2019, 150000], [2021, 160000], [2022, 166100]], breakAt: 2022 },
  ], { band: { year: 2026, low: 7600, mid: 15200, high: 30400 } })
  assert.match(svg, /class="ly-famille proj"/)
  assert.match(svg, /class="ly-groupe brk"/)
  const yOf = (cls) => Number(new RegExp(`class="${cls}" points="[\\d.]+,([\\d.]+)`).exec(svg)[1])
  assert.ok(yOf('ly-famille') < yOf('ly-groupe'), 'family above group')
  assert.match(svg, /<line class="ly-metier"/)
})

test('chart legend names every level', () => {
  const html = layersHtml({ fiche, family, sub: { code: 'M2X93', label: 'Experts SI (Dares)', history: [[2004, 100000], [2024, 210000]] } }, esc)
  for (const s of ['Famille « Informaticiens »', 'Sous-famille', 'Groupe « Experts SI »', 'Data engineer (estimation)']) assert.ok(html.includes(s), s)
})

test('method folded and short', () => {
  const html = methodHtml(fiche, { offers: { n: 18, inside: 16 } }, esc)
  assert.match(html, /^<details class="method">/)
  assert.match(html, /16 dans la fourchette/)
  assert.match(html, /nomenclature changée en 2022/)
})

test('quality gauges: value, all-jobs reference, salary, source line', () => {
  const html = qualityHtml(
    { stay: 0.856, cdi: 0.797, short: 0.022, saturday: 0.22, salary: 3200 },
    { period: '2023-2025', all: { stay: 0.847, cdi: 0.732, short: 0.11, saturday: 0.35 } },
    'Experts SI', esc,
  )
  assert.match(html, /Ne veulent pas changer d'emploi/)
  assert.match(html, /86 %/)
  assert.match(html, /tous métiers : 85 %/)
  assert.match(html, /3\D?200 €/)
  assert.match(html, /Dares, 2023-2025/)
  assert.equal((html.match(/class="gauge"/g) || []).length, 4)
})

test('no quality data, no block', () => {
  assert.equal(qualityHtml(undefined, {}, 'x', esc), '')
})

test('a zero low estimate does not break the log chart', () => {
  const svg = layersSvg([{ key: 'groupe', points: [[2020, 900], [2024, 1000]] }], { band: { year: 2026, low: 0, mid: 40, high: 80 } })
  assert.match(svg, /<svg/)
  assert.doesNotMatch(svg, /NaN|Infinity/)
})

test('thin estimate carries a warning', () => {
  const html = keyFigures({ fiche: { ...fiche, estimate: { ...fiche.estimate, thin: true } } }, esc)
  assert.match(html, /peu fiable/)
})

test('future block: AI exposure, four scenarios, retirements, official 2030 needs', () => {
  const family = {
    label: 'Ingénieurs de l\'informatique', history: [[2024, 900000]], senior_share: 0.132,
    exposure: { index: 0.57, share_high: 0.42 },
    outlook: [[2030, 1017000, 950000, 1080000]],
    scenarios: { 'ia-rythme': { path: [[2030, 618000]] }, 'crise-2008': { path: [[2030, 1013000]] }, 'ia-chomage': { path: [[2030, 308000]] } },
    outlook_2030: { needs: 237500, retirements: 108000 },
  }
  const dash = { crisis: { yoy: -0.143 }, gdp: { quarters: [['2026T3', -0.2]], recession: false } }
  const html = futureHtml({ family, year: 2030, retireBy: 2034, dashboard: dash }, esc)
  assert.match(html, /Et demain/)
  assert.match(html, /Exposition à l'IA : <b>Forte<\/b>/)
  for (const s of ['Tendance', 'IA au rythme actuel', 'Crise', 'Rupture IA']) assert.ok(html.includes(s), s)
  assert.match(html, /\+13 %/)
  assert.match(html, /−31 %/)
  assert.match(html, /avait tenu en 2008/)
  assert.match(html, /13 % partiront à la retraite d'ici 2034/)
  assert.match(html, /238\D?000 postes à pourvoir/)
  assert.doesNotMatch(html, /ralentit/)
})

test('now block: this job\'s own change over a year, next to the national figure', async () => {
  const { nowHtml } = await import('../src/metier.js')
  const dash = { crisis: { yoy: -0.143 }, total: { seekers_yoy: 0.014 } }
  const now = { period: '2026T2', offers: 9840, offers_yoy: 0.05, seekers: 2090, seekers_yoy: 0.21, reliable: true }
  const html = nowHtml(now, dash)
  assert.match(html, /fin juin 2026/)
  assert.match(html, /\+5 %/)
  assert.match(html, /\+21 %/)
  assert.match(html, /tous métiers : −14 %/)
  assert.match(nowHtml({ ...now, reliable: false }, dash), /trop peu d'offres/)
  assert.equal(nowHtml(null, dash), '')
})
