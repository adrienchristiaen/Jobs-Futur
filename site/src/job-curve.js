// Courbe d'un métier seul (pré-enregistrement v13) : son passé, puis les quatre scénarios de
// sa famille appliqués à son effectif d'aujourd'hui, jusqu'en 2035. Le test sur le passé a
// écarté la « dynamique propre » du métier : il suit sa famille.
import { fmtApprox } from './extras.js'

export const UNTIL = 2035
const SCEN = [
  ['tendance', 'Tendance'],
  ['ia-rythme', 'IA au rythme actuel'],
  ['crise-2008', 'Crise (comme 2008)'],
  ['ia-chomage', 'Rupture IA'],
]

// Valeur d'une série [[année, valeur, …]] à une année, en interpolant entre deux points.
function at(path, year) {
  const pts = [...path].sort((a, b) => a[0] - b[0])
  for (let i = 1; i < pts.length; i++) {
    const [y0, v0] = pts[i - 1], [y1, v1] = pts[i]
    if (y0 <= year && year <= y1) return v0 + ((v1 - v0) * (year - y0)) / (y1 - y0)
  }
  return pts.at(-1)?.[0] === year ? pts.at(-1)[1] : null
}

// Le passé de la famille (avant ses projections) + la projection d'un scénario.
function familyPath(family, path) {
  const first = path[0]?.[0] ?? Infinity
  return [...family.history.filter(([y]) => y < first), ...path.map((p) => [p[0], p[1]])]
}

export function jobPaths({ fiche, prof, family }) {
  if (!family) return null
  const reg = prof?.history?.length ? prof.history.at(-1) : null
  const e = !reg && fiche.estimate
  const anchor = reg ? [reg[0], reg[1]] : e ? [Number(e.date.slice(0, 4)), e.mid] : null
  if (!anchor) return null
  const [a0, v0] = anchor
  const past = reg ? prof.history : (fiche.history?.years || []).map((y, i) => [y, fiche.history.mid[i]]).filter(([y]) => y < a0)
  const scenarios = []
  let band = null
  for (const [key, label] of SCEN) {
    const raw = key === 'tendance' ? family.outlook : family.scenarios?.[key]?.path
    if (!raw?.length) continue
    const path = familyPath(family, raw)
    const base = at(path, a0)
    if (!base) continue
    const points = []
    for (let y = a0; y <= UNTIL; y++) {
      const f = at(path, y)
      if (f == null) break
      points.push([y, Math.round((v0 * f) / base)])
    }
    scenarios.push({ key, label, points })
    if (key === 'tendance' && e) band = points.map(([y, v]) => [y, Math.round((v * e.low) / e.mid), Math.round((v * e.high) / e.mid)])
  }
  return scenarios.length ? { anchor, past, scenarios, band } : null
}

// ---- dessin ----------------------------------------------------------------------------------
const W = 320, H = 180, L = 44, R = 8, T = 10, B = 20
// Maximum arrondi (1, 2 ou 5 × 10^n) : graduations lisibles.
export function niceMax(v) {
  const p = 10 ** Math.floor(Math.log10(v))
  return [1, 2, 2.5, 5, 10].map((k) => k * p).find((m) => m >= v)
}
function frame(x0, x1, top, ticksX) {
  const vmax = niceMax(top)
  const x = (yr) => L + ((yr - x0) * (W - L - R)) / Math.max(1, x1 - x0)
  const y = (v) => T + (1 - v / vmax) * (H - T - B)
  const grid = [0, 0.5, 1].map((k) => `<line class="grid" x1="${L}" x2="${W - R}" y1="${y(vmax * k).toFixed(1)}" y2="${y(vmax * k).toFixed(1)}"/><text class="tick" x="${L - 4}" y="${(y(vmax * k) + 3).toFixed(1)}" text-anchor="end">${fmtApprox(vmax * k)}</text>`).join('')
  const anchor = (i) => (i === 0 ? 'start' : i === ticksX.length - 1 ? 'end' : 'middle')
  const xt = ticksX.map((yr, i) => `<text class="tick" x="${x(yr).toFixed(1)}" y="${H - 5}" text-anchor="${anchor(i)}">${yr}</text>`).join('')
  return { x, y, axes: grid + xt }
}
const line = (pts, x, y, cls) => (pts.length > 1 ? `<polyline class="${cls}" points="${pts.map(([a, v]) => `${x(a).toFixed(1)},${y(v).toFixed(1)}`).join(' ')}"/>` : '')

export function jobCurveSvg(p, label) {
  const all = [...p.past, p.anchor, ...p.scenarios.flatMap((s) => s.points)].map(([, v]) => v)
  const vmax = Math.max(...all, ...(p.band || []).map((b) => b[2])) 
  const x0 = Math.min(p.past[0]?.[0] ?? p.anchor[0], p.anchor[0] - 1)
  const mid = Math.round((x0 + UNTIL) / 2)
  const { x, y, axes } = frame(x0, UNTIL, vmax, [x0, mid, UNTIL])
  const band = p.band ? `<polygon class="jc-band" points="${[...p.band.map(([a, , hi]) => `${x(a).toFixed(1)},${y(hi).toFixed(1)}`), ...[...p.band].reverse().map(([a, lo]) => `${x(a).toFixed(1)},${y(lo).toFixed(1)}`)].join(' ')}"/>` : ''
  const past = line([...p.past, p.anchor], x, y, 'jc-past')
  const scen = p.scenarios.map((s) => line(s.points, x, y, `jc-s jc-${s.key}`)).join('')
  const dot = `<circle class="jc-now" cx="${x(p.anchor[0]).toFixed(1)}" cy="${y(p.anchor[1]).toFixed(1)}" r="3.5"/>`
  return `<svg class="jobcurve" viewBox="0 0 ${W} ${H}" role="img" aria-label="${label}">${axes}${band}${past}${scen}${dot}</svg>`
}

export function jobCurveHtml({ fiche, prof, family }, esc) {
  const p = jobPaths({ fiche, prof, family })
  if (!p) return ''
  const legend = p.scenarios.map((s) => `<span class="lg"><i class="jc-s jc-${s.key}"></i>${esc(s.label)} : ≈ ${fmtApprox(s.points.at(-1)[1])} en ${s.points.at(-1)[0]}</span>`).join('')
  const source = prof?.history?.length ? 'registre officiel' : 'estimation, ordre de grandeur'
  return `<figure class="jobcurve-fig"><figcaption class="jc-title">${esc(fiche.label)} : personnes en emploi (${source})</figcaption>
    ${jobCurveSvg(p, `Effectif de ${esc(fiche.label)} et projections jusqu'en ${UNTIL}`)}
    <figcaption>${legend}</figcaption>
    <p class="note">À partir d'aujourd'hui, le métier suit sa famille dans chaque scénario${p.band ? ' ; zone claire : marge de l\'estimation (÷2 à ×2)' : ''}. Testé sur 20 ans : faire suivre au métier sa propre pente prédisait moins bien.</p></figure>`
}

// ---- offres et demandeurs, trimestre par trimestre ---------------------------------------
const yearOf = (p) => Number(p.slice(0, 4)) + (Number(p[5]) - 1) / 4
export function marketSvg(q) {
  if (!q || q.periods.length < 2) return ''
  const xs = q.periods.map(yearOf)
  const x0 = xs[0], x1 = xs.at(-1)
  const vmax = Math.max(...q.offers, ...q.seekers.filter((v) => v != null))
  const years = [...new Set(q.periods.map((p) => Number(p.slice(0, 4))))]
  const { x, y, axes } = frame(x0, x1, vmax, [years[0], years.at(-1)])
  const pts = (vals) => vals.map((v, i) => [xs[i], v]).filter(([, v]) => v != null)
  return `<svg class="marketcurve" viewBox="0 0 ${W} ${H}" role="img" aria-label="Offres d'emploi et demandeurs d'emploi, chaque trimestre">${axes}${line(pts(q.offers), x, y, 'mc-offers')}${line(pts(q.seekers), x, y, 'mc-seekers')}</svg>`
}

const END = { 1: 'fin mars', 2: 'fin juin', 3: 'fin septembre', 4: 'fin décembre' }
export function marketHtml(q) {
  const svg = marketSvg(q)
  if (!svg) return ''
  const last = q.periods.at(-1)
  return `<figure class="marketcurve-fig"><figcaption class="jc-title">Chaque trimestre, jusqu'à ${END[last[5]]} ${last.slice(0, 4)} (dernier chiffre publié)</figcaption>${svg}
    <figcaption><span class="lg"><i class="mc-offers"></i>Offres d'emploi (sur 12 mois)</span><span class="lg"><i class="mc-seekers"></i>Demandeurs d'emploi</span></figcaption></figure>`
}
