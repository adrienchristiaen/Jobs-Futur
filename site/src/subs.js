// Sous-familles d'une famille de métiers (Dares FAP 225), test v5 / v5b.
import { verdict, fmtChange, fmtInt } from './format.js'
import { fmtApprox } from './extras.js'

// Évolution observée entre la première et la dernière année publiées.
export function pastChange(sub) {
  const [y0, v0] = sub.history[0]
  const [y1, v1] = sub.history.at(-1)
  return { from: y0, to: y1, text: v0 ? fmtChange(v0, v1) : '—' }
}

// Petite courbe : passé (trait plein) puis projection centrale (pointillés), même échelle.
export function sparkSvg(sub, target) {
  const past = sub.history.map(([y, v]) => [y, v])
  const future = sub.outlook.filter((o) => o[0] <= target).map(([y, c]) => [y, c])
  const all = [...past, ...future]
  const xs = all.map((p) => p[0])
  const ys = all.map((p) => p[1])
  const [x0, x1] = [Math.min(...xs), Math.max(...xs)]
  const [y0, y1] = [Math.min(...ys) * 0.95, Math.max(...ys) * 1.05]
  const W = 96, H = 28
  const pt = ([x, y]) => `${(((x - x0) / (x1 - x0 || 1)) * W).toFixed(1)},${(H - ((y - y0) / (y1 - y0 || 1)) * H).toFixed(1)}`
  const line = (pts, cls) => (pts.length > 1 ? `<polyline class="${cls}" points="${pts.map(pt).join(' ')}"/>` : '')
  return `<svg class="spark" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" aria-hidden="true">${line(past, 'sp-past')}${line([past.at(-1), ...future], 'sp-proj')}</svg>`
}

const KIND = { up: 'hausse probable', down: 'baisse probable', uncertain: 'impossible de trancher', fragile: 'chiffres fragiles' }

export function subsHtml(subs, { target, highlight = null, esc }) {
  const rows = subs.map((s) => {
    const v = verdict(s, target)
    const p = pastChange(s)
    const zone = v.kind === 'fragile' ? '' : `<span class="sub-zone">zone probable ${fmtApprox(v.lower)} à ${fmtApprox(v.upper)}</span>`
    return `<li class="subfam${s.code === highlight ? ' is-you' : ''}"${s.code === highlight ? ' aria-current="true"' : ''}>
      <div class="sub-name"><b>${esc(s.label)}</b>${s.code === highlight ? '<span class="you">ton métier</span>' : ''}</div>
      ${sparkSvg(s, v.year)}
      <div class="sub-figs">
        <span><b>${fmtApprox(v.now)}</b> en ${p.to}</span>
        <span>${p.text} depuis ${p.from}</span>
        <span>${v.kind === 'fragile' ? 'pas de projection fiable' : `<b>${fmtApprox(v.central)}</b> en ${v.year}`}</span>
        ${zone}
      </div>
      <span class="chip k-${v.kind}">${KIND[v.kind]}</span>
    </li>`
  })
  return `<ul class="subfams">${rows.join('')}</ul>`
}

// Profession suivie par un registre officiel (test v6).
const pctx = (v) => `${(v * 100).toLocaleString('fr-FR', { maximumFractionDigits: v < 0.1 ? 1 : 0 })}\u202f%`
export function professionHtml(p, { target, esc, highlight = null, testNote = '', open = false }) {
  const hist = p.history
  const jan = p.basis !== 'year'
  const [y0, v0] = hist[0]
  const [y1, v1] = hist.at(-1)
  const o = p.outlook.find((x) => x[0] === target) || p.outlook.at(-1)
  const spark = p.outlook.length ? sparkSvg({ history: hist.map(([y, v]) => [jan ? y - 1 : y, v]), outlook: p.outlook }, o[0]) : ''
  const parts = p.exercise
    ? `<div class="ex-bar" role="img" aria-label="${esc(p.exercise.parts.map(([k, v]) => `${k} ${pctx(v)}`).join(', '))}">${p.exercise.parts.map(([k, v], i) => `<span class="ex-${i}" style="flex:${v}" title="${esc(k)} ${pctx(v)}"></span>`).join('')}</div>
      <p class="ex-leg">${p.exercise.parts.map(([k, v], i) => `<span><i class="ex-${i}"></i>${esc(k)} ${pctx(v)}</span>`).join('')} <small>(${p.exercise.year})</small></p>
      <p>${esc(p.exercise.summary)}</p>`
    : ''
  const proj = o
    ? `<p><b>${fmtApprox(o[1])}</b> en ${o[0]} si la tendance de sa sous-famille continue, zone probable ${fmtApprox(o[2])} à ${fmtApprox(o[3])}. ${esc(testNote)}</p>`
    : `<p>Pas de projection : ${p.no_projection === 'gaps' ? `la série officielle a des années manquantes, on ne peut pas la tester sur le passé.${p.gap_note ? ' ' + esc(p.gap_note) : ''}` : 'le registre compte plus de personnes que la statistique de la Dares pour ce métier. Les deux ne mesurent pas la même chose, on ne les mélange pas.'}</p>`
  const official = p.official_projection
    ? `<p class="official"><b>Projection officielle :</b> ${esc(p.official_projection.what)} <a href="${esc(p.official_projection.url)}" rel="noopener">${esc(p.official_projection.who)}, ${esc(p.official_projection.when)}</a></p>`
    : ''
  const studies = p.studies.length
    ? `<h4>Ce que disent les études</h4><ul class="studies">${p.studies.map((s) => `<li>${esc(s.what)} <a href="${esc(s.url)}" rel="noopener">${esc(s.who)}, ${esc(s.when)}</a></li>`).join('')}</ul>`
    : ''
  const other = p.other_count
    ? `<p class="other-count"><b>Autre comptage</b> (${esc(p.other_count.scope)}) : ${Object.entries(p.other_count.counts_jan1).map(([y, v]) => `${fmtInt(v)} au 1<sup>er</sup> janvier ${y}`).join(', ')}. ${esc(p.other_count.note)}</p>`
    : ''
  const you = p.slug === highlight
  return `<details class="prof${you ? ' is-you' : ''}"${you ? ' aria-current="true"' : ''}${open || you ? ' open' : ''}>
    <summary><span class="prof-h"><b>${esc(p.label)}</b>${you ? '<span class="you">ton métier</span>' : ''}</span>${spark}<span class="prof-n"><b>${fmtInt(v1)}</b> ${jan ? `au 1<sup>er</sup> janv. ${y1}` : `en ${y1}`} · ${fmtChange(v0, v1)} depuis ${y0}</span></summary>
    ${other}
    ${parts}
    ${p.drivers ? `<p><b>Ce qui le fait varier :</b> ${esc(p.drivers)}</p>` : ''}
    ${proj}
    ${official}
    ${studies}
    <details class="srcs"><summary>Sources des effectifs</summary><ul>${p.sources.map((s) => `<li><a href="${esc(s.url)}" rel="noopener">${esc(s.label)}</a> (consulté le ${esc(s.accessed)})</li>`).join('')}</ul></details>
  </details>`
}

// Le titre cherché correspond-il à une profession suivie ? (« Avocat / Avocate » → avocats)
export function professionFor(title, professions) {
  const t = (title || '').toLowerCase()
  return professions.find((p) => (p.titles || []).some((k) => t.startsWith(k)))?.slug ?? null
}
