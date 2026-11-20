// Graphique SVG de l'emploi d'un métier : passé (ligne pleine), projection (pointillés)
// et fourchette à 80 % (zone hachurée). Fonction pure : renvoie le SVG en texte.
import { fmtInt } from './format.js'

export function scaleLinear([d0, d1], [r0, r1]) {
  return (v) => r0 + ((v - d0) / (d1 - d0)) * (r1 - r0)
}

export function niceTicks(min, max, count = 5) {
  const raw = (max - min) / count
  const mag = 10 ** Math.floor(Math.log10(raw))
  const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => s >= raw)
  const ticks = []
  for (let v = Math.floor(min / step) * step; v < max + step; v += step) {
    ticks.push(Math.round(v))
    if (v >= max) break
  }
  return ticks
}

const short = (n) => (n >= 1e6 ? `${(n / 1e6).toLocaleString('fr-FR', { maximumFractionDigits: 1 })} M` : `${Math.round(n / 1000)} k`)

export function chartSvg(family, W, H, scenario = null, aiBand = null) {
  const m = { l: W < 520 ? 44 : 58, r: W < 520 ? 14 : 92, t: 18, b: 30 }
  const hist = family.history
  const out = family.outlook
  const [now, nowVal] = hist.at(-1)
  const values = [...hist.map((p) => p[1]), ...out.flatMap((p) => [p[2], p[3]]), ...(scenario || []).map((p) => p[1]), ...(aiBand || []).flatMap((p) => [p[1], p[2]])]
  const ticks = niceTicks(Math.min(...values), Math.max(...values), H < 260 ? 3 : 4)
  const x = scaleLinear([hist[0][0], out.at(-1)[0]], [m.l, W - m.r])
  const y = scaleLinear([ticks[0], ticks.at(-1)], [H - m.b, m.t])
  const pt = (yr, v) => `${x(yr).toFixed(1)},${y(v).toFixed(1)}`
  const years = []
  const stepYears = W < 520 ? 10 : 5
  for (let yr = Math.ceil(hist[0][0] / stepYears) * stepYears; yr <= out.at(-1)[0]; yr += stepYears) years.push(yr)

  const band = [[now, nowVal, nowVal], ...out.map((p) => [p[0], p[2], p[3]])]
  const bandPath = [...band.map((p) => pt(p[0], p[2])), ...[...band].reverse().map((p) => pt(p[0], p[1]))].join(' ')
  const [endYear, central, lower, upper] = out.at(-1)
  const label = (yr, v, text, cls) =>
    W < 520 ? '' : `<text x="${x(yr) + 8}" y="${y(v) + 4}" class="${cls}">${text}</text>`

  return `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="Emploi de ${family.label}, passé et projection" shape-rendering="crispEdges">
<defs><pattern id="hatch" width="6" height="6" patternUnits="userSpaceOnUse"><rect width="6" height="6" class="band-bg"/><rect width="2" height="2" class="band-dot"/></pattern></defs>
${ticks.map((t) => `<line x1="${m.l}" x2="${W - m.r}" y1="${y(t)}" y2="${y(t)}" class="grid"/><text x="${m.l - 8}" y="${y(t) + 4}" text-anchor="end" class="yt">${short(t)}</text>`).join('')}
${years.map((yr) => `<text x="${x(yr)}" y="${H - 8}" text-anchor="${x(yr) > W - 30 ? 'end' : 'middle'}" class="xt">${yr}</text>`).join('')}
<polygon points="${bandPath}" class="band" fill="url(#hatch)"/>
${aiBand ? `<polygon points="${[pt(now, nowVal), ...aiBand.map((p) => pt(p[0], p[2])), ...[...aiBand].reverse().map((p) => pt(p[0], p[1]))].join(' ')}" class="ai-band"/>` : ''}
<line x1="${x(now)}" x2="${x(now)}" y1="${m.t}" y2="${H - m.b}" class="now"/>
<text x="${x(now) - 6}" y="${m.t + 10}" text-anchor="end" class="now-t">aujourd’hui</text>
<polyline points="${hist.map((p) => pt(p[0], p[1])).join(' ')}" class="hist" fill="none"/>
<polyline points="${[pt(now, nowVal), ...out.map((p) => pt(p[0], p[1]))].join(' ')}" class="proj" fill="none"/>
${scenario ? `<polyline points="${[pt(now, nowVal), ...scenario.map((p) => pt(p[0], p[1]))].join(' ')}" class="scen" fill="none"/><rect x="${x(scenario.at(-1)[0]) - 4}" y="${y(scenario.at(-1)[1]) - 4}" width="8" height="8" class="dot-scen"/>` : ''}
${hist.filter((_, i) => i % 5 === 0 || i === hist.length - 1).map((p) => `<rect x="${x(p[0]) - 3}" y="${y(p[1]) - 3}" width="6" height="6" class="dot"/>`).join('')}
<rect x="${x(endYear) - 4}" y="${y(central) - 4}" width="8" height="8" class="dot-end"/>
${label(endYear, central, fmtInt(central), 'end-t')}
${label(endYear, upper, 'haut', 'band-t')}
${label(endYear, lower, 'bas', 'band-t')}
</svg>`
}

// Signal précoce : écart trimestriel (jeunes exposés vs peu exposés), plage habituelle d'avant
// ChatGPT et repère de fin 2022.
export function signalSvg(series, range, W, H, { cutAt = '2023T1', yearStart = 'T1', label = 'Écart trimestriel de la part des jeunes, métiers exposés contre peu exposés' } = {}) {
  const m = { l: 52, r: 14, t: 16, b: 30 }
  const vals = [...series.map((p) => p[1]), range.min, range.max, 0]
  const lim = Math.max(0.15, ...vals.map(Math.abs)) * 1.1
  const x = scaleLinear([0, series.length - 1], [m.l, W - m.r])
  const y = scaleLinear([-lim, lim], [H - m.b, m.t])
  const cut = series.findIndex((p) => p[0] >= cutAt)
  const xCut = (x(cut - 1) + x(cut)) / 2
  const pct = (v) => `${v > 0 ? '+' : v < 0 ? '−' : ''}${Math.abs(Math.round(v * 100))} %`
  const ticks = [-0.1, 0, 0.1].filter((t) => Math.abs(t) < lim)
  const years = series.map((p, i) => [p[0], i]).filter(([t]) => t.endsWith(yearStart))
  return `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="${label}">
<rect x="${m.l}" y="${y(range.max)}" width="${W - m.l - m.r}" height="${y(range.min) - y(range.max)}" class="sig-band"/>
${ticks.map((t) => `<line x1="${m.l}" x2="${W - m.r}" y1="${y(t)}" y2="${y(t)}" class="grid"/><text x="${m.l - 8}" y="${y(t) + 4}" text-anchor="end" class="yt">${pct(t)}</text>`).join('')}
${years.map(([t, i]) => `<text x="${x(i)}" y="${H - 8}" text-anchor="${i === 0 ? 'start' : 'middle'}" class="xt">${t.slice(0, 4)}</text>`).join('')}
<line x1="${xCut}" x2="${xCut}" y1="${m.t}" y2="${H - m.b}" class="now"/>
<text x="${xCut + 6}" y="${m.t + 12}" class="now-t">ChatGPT</text>
<polyline points="${series.map((p, i) => `${x(i).toFixed(1)},${y(p[1]).toFixed(1)}`).join(' ')}" class="sig-line" fill="none"/>
${series.map((p, i) => `<rect x="${x(i) - 3}" y="${y(p[1]) - 3}" width="6" height="6" class="${i >= cut ? 'dot-end' : 'dot'}"/>`).join('')}
</svg>`
}
