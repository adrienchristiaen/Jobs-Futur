// Sous-familles d'une famille de métiers (Dares FAP 225), test v5 / v5b.
import { verdict, fmtChange } from './format.js'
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
