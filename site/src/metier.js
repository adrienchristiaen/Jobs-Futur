// Fiche d'un métier précis (ROME 4.0) : trois chiffres, un graphique, le reste replié.
// Du plus fin au plus large : le métier seul (registre, ou estimation), son groupe du
// recensement, sa sous-famille et sa famille (Dares). Chaque niveau garde son étiquette.
import { fmtApprox } from './extras.js'
import { exposureLevel } from './scenario.js'

export const ROME_SOURCE = 'https://www.data.gouv.fr/datasets/repertoire-operationnel-des-metiers-et-des-emplois-rome/'

const list = (items, esc, cls = '') => (items?.length ? `<ul class="${cls}">${items.map((t) => `<li>${esc(t)}</li>`).join('')}</ul>` : '')
const signed = (x) => `${x > 0 ? '+' : x < 0 ? '−' : ''}${Math.abs(Math.round(x * 100))} %`
const times = (a, b) => `×${(b / a).toLocaleString('fr-FR', { minimumFractionDigits: 1, maximumFractionDigits: 1 })}`

export function metierHtml(fiche, { code, title, figures, esc }) {
  const other = title && title.toLowerCase() !== fiche.label.toLowerCase()
  const tags = [fiche.cadre && 'cadre', fiche.reglemente && 'réglementé', fiche.numerique && 'numérique'].filter(Boolean)
  const core = new Set(fiche.coeur || [])
  return `<article class="metier">
    <h2 id="sheet-title">${esc(fiche.label)}</h2>
    ${other ? `<p class="searched">Intitulé cherché : <b>${esc(title)}</b></p>` : ''}
    ${tags.length ? `<p class="tags">${tags.map((t) => `<span class="chip">${esc(t)}</span>`).join('')}</p>` : ''}
    ${figures}
    <details class="about"><summary>Le métier en bref</summary>
      ${(fiche.definition || []).map((t) => `<p>${esc(t)}</p>`).join('')}
      ${fiche.acces?.length ? `<h4>Accès</h4>${fiche.acces.map((t) => `<p>${esc(t)}</p>`).join('')}` : ''}
      ${fiche.savoir_faire?.length ? `<h4>Savoir-faire</h4><ul class="skills">${fiche.savoir_faire.map((t) => `<li${core.has(t) ? ' class="core"' : ''}>${esc(t)}</li>`).join('')}</ul>` : ''}
      ${fiche.savoirs?.length ? `<h4>Connaissances</h4>${list(fiche.savoirs, esc, 'chips')}` : ''}
      ${fiche.contextes?.length ? `<h4>Conditions</h4>${list(fiche.contextes, esc, 'chips')}` : ''}
      <p class="note"><a href="${ROME_SOURCE}" rel="noopener">France Travail, ROME 4.0</a>, fiche ${esc(code)}</p>
    </details>
  </article>`
}

// ---- trois chiffres -----------------------------------------------------------------------
// prof : profession à registre (chiffre officiel) ; trend : tendance de la famille (verdict).
export function keyFigures({ fiche, prof, trend }, esc) {
  const tiles = []
  const e = fiche.estimate
  if (prof?.history?.length) {
    const [y, n] = prof.history.at(-1)
    tiles.push(tile(fmtApprox(n), `personnes en ${y}, registre officiel`))
  } else if (e) {
    tiles.push(tile(`≈ ${fmtApprox(e.mid)}`, `personnes, entre ${fmtApprox(e.low)} et ${fmtApprox(e.high)}${e.thin ? ' — peu fiable : ce métier recrute surtout hors offres d\'emploi (concours, réseau)' : ''}`, e.thin ? 'thin' : ''))
  } else if (fiche.group) {
    tiles.push(tile(fmtApprox(fiche.group.people), `personnes dans son groupe « ${esc(fiche.group.label)} »`))
  }
  const m = fiche.market
  if (m?.offers?.length > 1 && m.offers[0] > 0) {
    tiles.push(tile(times(m.offers[0], m.offers.at(-1)), `offres d'emploi depuis ${m.periods[0].slice(0, 4)} (${fmtApprox(m.offers.at(-1))} sur 12 mois)`))
  }
  if (trend && trend.kind !== 'fragile') {
    tiles.push(tile(signed(trend.change), `d'ici ${trend.year} pour sa famille (de ${signed(trend.lo)} à ${signed(trend.hi)})`, `k-${trend.kind}`))
  }
  return tiles.length ? `<div class="keyfigs">${tiles.join('')}</div>` : ''
}

const tile = (big, small, cls = '') => `<div class="keyfig ${cls}"><b>${big}</b><span>${small}</span></div>`

// ---- graphique par étages (échelle logarithmique) -------------------------------------------
// layers : [{ key, label, points: [[année, valeur]], dashedFrom?, breakAt? }], du plus large au plus fin.
export function layersSvg(layers, { from, to, band } = {}) {
  const W = 320, H = 170, L = 40, R = 6, T = 8, B = 18
  const pts = layers.flatMap((l) => l.points).filter(([, v]) => v > 0)
  if (!pts.length) return ''
  const x0 = from ?? Math.min(...pts.map((p) => p[0])), x1 = to ?? Math.max(...pts.map((p) => p[0]))
  const vs = pts.map((p) => p[1]).concat(band ? [band.low, band.high] : []).filter((v) => v > 0 && Number.isFinite(v))
  const lo = Math.log10(Math.min(...vs) / 1.3), hi = Math.log10(Math.max(...vs) * 1.3)
  const x = (yr) => L + ((yr - x0) * (W - L - R)) / Math.max(1, x1 - x0)
  const y = (v) => T + ((hi - Math.log10(v)) * (H - T - B)) / (hi - lo)
  const path = (ps) => ps.map(([a, v]) => `${x(a).toFixed(1)},${y(v).toFixed(1)}`).join(' ')
  const lines = layers.map((l) => {
    const ps = l.points.filter(([a, v]) => v > 0 && a >= x0 && a <= x1)
    const split = (at) => [ps.filter(([a]) => a < at), ps.filter(([a]) => a >= at)]
    const [solid, dashed] = l.dashedFrom ? split(l.dashedFrom) : [ps, []]
    const segs = l.breakAt ? split(l.breakAt) : [solid]
    const join = l.breakAt && segs[0].length && segs[1].length ? `<polyline class="ly-${l.key} brk" points="${path([segs[0].at(-1), segs[1][0]])}"/>` : ''
    const tail = dashed.length ? `<polyline class="ly-${l.key} proj" points="${path([solid.at(-1), ...dashed].filter(Boolean))}"/>` : ''
    return segs.map((s) => (s.length > 1 ? `<polyline class="ly-${l.key}" points="${path(s)}"/>` : s.length ? `<circle class="ly-${l.key}" r="2.5" cx="${x(s[0][0])}" cy="${y(s[0][1])}"/>` : '')).join('') + join + tail
  }).join('')
  const err = band ? `<line class="ly-metier" x1="${x(band.year)}" x2="${x(band.year)}" y1="${y(Math.max(band.low, 10 ** lo))}" y2="${y(band.high)}"/><circle class="ly-metier" r="3" cx="${x(band.year)}" cy="${y(band.mid)}"/>` : ''
  const ticks = niceTicks(10 ** lo, 10 ** hi).map((v) => `<text x="${L - 4}" y="${y(v) + 3}" text-anchor="end">${fmtShort(v)}</text><line x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}" class="grid"/>`).join('')
  const years = [x0, x1].map((a, i) => `<text x="${x(a)}" y="${H - 4}" text-anchor="${i ? 'end' : 'start'}">${a}</text>`).join('')
  return `<svg class="layers" viewBox="0 0 ${W} ${H}" role="img" aria-label="Nombre de personnes, ${x0} à ${x1}, échelle logarithmique">${ticks}${years}${lines}${err}</svg>`
}

function niceTicks(a, b) {
  const out = []
  for (let p = Math.floor(Math.log10(a)); p <= Math.ceil(Math.log10(b)); p++) {
    for (const m of [1, 3]) { const v = m * 10 ** p; if (v >= a && v <= b) out.push(v) }
  }
  return out
}
const fmtShort = (v) => (v >= 1e6 ? `${v / 1e6} M` : v >= 1e3 ? `${v / 1e3} k` : `${v}`).replace('.', ',')

export function layersHtml({ fiche, prof, sub, family, to }, esc) {
  const layers = []
  if (family) layers.push({ key: 'famille', label: `Famille « ${family.label} »`, points: [...family.history, ...(family.outlook || []).map((o) => [o[0], o[1]])], dashedFrom: family.history.at(-1)[0] + 1 })
  if (sub && sub.code !== family?.code && sub.label !== fiche.group?.label) layers.push({ key: 'sous', label: `Sous-famille « ${sub.label} »`, points: sub.history })
  const g = fiche.group
  if (g?.years) layers.push({ key: 'groupe', label: `Groupe « ${g.label} »`, points: g.years.map((a, i) => [a, g.values[i]]), breakAt: g.break })
  if (prof?.history?.length) layers.push({ key: 'metier', label: `${fiche.label} (registre)`, points: prof.history })
  else if (fiche.history) layers.push({ key: 'metier', label: `${fiche.label} (estimation)`, points: fiche.history.years.map((a, i) => [a, fiche.history.mid[i]]) })
  const e = !prof && fiche.estimate
  const band = e ? { year: Number(e.date.slice(0, 4)), low: e.low, mid: e.mid, high: e.high } : null
  if (band && !layers.some((l) => l.key === 'metier')) layers.push({ key: 'metier', label: `${fiche.label} (estimation)`, points: [] })
  const svg = layersSvg(layers, { band, to })
  if (!svg) return ''
  return `<figure class="layers-fig">${svg}<figcaption>${layers.map((l) => `<span class="lg"><i class="sw-${l.key}"></i>${esc(l.label)}</span>`).join('')}</figcaption></figure>`
}

// Le graphique par étages (métier, groupe, famille), replié sous la courbe du métier.
export const compareBlock = (html) => (html ? `<details class="compare"><summary>Comparer avec son groupe et sa famille</summary>${html}</details>` : '')

// ---- d'où viennent les chiffres (replié) --------------------------------------------------
export function methodHtml(fiche, check, esc) {
  const items = []
  if (fiche.estimate && check) items.push(`Métier seul : effectif de son groupe × sa part des offres d'emploi du groupe (France Travail). Testé sur ${check.offers.n} métiers à registre : ${check.offers.inside} dans la fourchette.`)
  if (fiche.group?.years) items.push(`Groupe : recensements de l'Insee ${fiche.group.years[0]}–${fiche.group.years.at(-1)}${fiche.group.break ? ` ; nomenclature changée en ${fiche.group.break} (pointillé)` : ''}.`)
  items.push('Famille : Dares ; pointillés = tendance projetée, testée sur le passé.')
  if (fiche.market) items.push('Offres d\'emploi : France Travail et partenaires, cumul sur 12 mois.')
  return `<details class="method"><summary>D'où viennent ces chiffres ?</summary>${list(items, esc)}</details>`
}

// ---- ce qu'en vivent ceux qui l'exercent (Dares, groupe fin) -------------------------------
const GAUGES = [
  ['stay', "Ne veulent pas changer d'emploi"],
  ['cdi', 'En CDI'],
  ['short', 'En CDD ou intérim'],
  ['saturday', 'Travaillent le samedi'],
]

export function qualityHtml(q, ref, groupLabel, esc) {
  if (!q) return ''
  const pct = (v) => `${Math.round(v * 100)} %`
  const rows = GAUGES.filter(([k]) => q[k] != null).map(([k, label]) => {
    const r = ref?.all?.[k]
    return `<div class="gauge"><span class="g-label">${label}</span><span class="g-bar"><i style="width:${Math.round(q[k] * 100)}%"></i>${r != null ? `<em style="left:${Math.round(r * 100)}%" title="tous métiers"></em>` : ''}</span><b>${pct(q[k])}</b>${r != null ? `<small>tous métiers : ${pct(r)}</small>` : ''}</div>`
  }).join('')
  const salary = q.salary ? `<p class="g-salary">Salaire net médian : <b>${fmtApprox(q.salary)} €</b> par mois</p>` : ''
  return `<section class="quality"><h3 class="sub">Ce qu'en disent ceux qui l'exercent</h3>${rows}${salary}<p class="note">Groupe « ${esc(groupLabel)} », Dares, ${esc(ref?.period || '')}.</p></section>`
}

// ---- et demain ? (famille du métier : IA, scénarios, renouvellement, conjoncture) ----------

const SCEN = [['ia-rythme', 'IA au rythme actuel'], ['crise-2008', 'Crise (comme 2008)'], ['ia-chomage', 'Rupture IA (chômage de masse)']]

// ---- « En ce moment » : le métier lui-même, dernier trimestre comparé à un an plus tôt ---------
const END = { 1: 'fin mars', 2: 'fin juin', 3: 'fin septembre', 4: 'fin décembre' }
export function nowHtml(now, dashboard) {
  if (!now) return ''
  const when = `${END[now.period[5]]} ${now.period.slice(0, 4)}`
  const all = (v) => (v == null ? '' : ` (tous métiers : ${signed(v)})`)
  if (!now.reliable) {
    const national = dashboard?.crisis ? ` ; tous métiers : offres ${signed(dashboard.crisis.yoy)} sur un an` : ''
    return `<p class="now"><b>En ce moment</b> (${when}) : trop peu d'offres pour une variation fiable sur ce métier${national}.</p>`
  }
  const seekers = now.seekers_yoy == null ? '' : `, demandeurs d'emploi <b>${signed(now.seekers_yoy)}</b>${all(dashboard?.total?.seekers_yoy)}`
  return `<p class="now"><b>En ce moment</b>, sur un an à ${when} : offres d'emploi <b>${signed(now.offers_yoy)}</b>${all(dashboard?.crisis?.yoy)}${seekers}.</p>`
}

export function futureHtml({ family, year, retireBy, dashboard }, esc) {
  if (!family) return ''
  const now = family.history.at(-1)[1]
  const at = (path) => (path.find((p) => p[0] === year) || path.at(-1))[1]
  const rows = [['Tendance (testée sur le passé)', at(family.outlook) / now - 1]]
  for (const [k, label] of SCEN) {
    if (!family.scenarios?.[k]) continue
    const v = at(family.scenarios[k].path) / now - 1
    rows.push([k === 'crise-2008' && Math.abs(v - rows[0][1]) < 0.02 ? `${label} — cette famille avait tenu en 2008` : label, v])
  }
  const level = family.exposure && exposureLevel(family.exposure)
  const o = family.outlook_2030
  return `<section class="future"><h3 class="sub">Et demain ?</h3>
    ${level ? `<p>Exposition à l'IA : <b>${level.label}</b> (famille « ${esc(family.label)} »).</p>` : ''}
    <table class="scen-table"><caption>Emplois de la famille d'ici ${year}</caption>${rows.map(([l, v]) => `<tr><th scope="row">${esc(l)}</th><td>${signed(v)}</td></tr>`).join('')}</table>
    <ul class="future-notes">
      ${family.senior_share != null ? `<li>${Math.round(family.senior_share * 100)} % partiront à la retraite d'ici ${retireBy} : autant de postes à reprendre.</li>` : ''}
      ${o ? `<li>Projection officielle « Métiers 2030 » (faite avant ChatGPT) : ${fmtApprox(o.needs)} postes à pourvoir de 2019 à 2030, dont ${fmtApprox(o.retirements)} départs en fin de carrière.</li>` : ''}
      ${dashboard?.gdp?.recession ? '<li class="warn">La France est en récession. La tendance s\'arrête aux chiffres de 2024 et n\'en tient pas encore compte.</li>' : ''}
    </ul></section>`
}
