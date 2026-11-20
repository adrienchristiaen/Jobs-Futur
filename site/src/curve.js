// Relief du paysage pixel : le sol suit la courbe d'emploi du métier.
// Plus il y a d'emplois, plus le sol est haut. Fonction pure, en pixels de la scène.
import { scaleLinear } from './chart.js'

function interpolate(points, year) {
  if (year <= points[0][0]) return points[0][1]
  for (let i = 1; i < points.length; i++) {
    const [y0, v0] = points[i - 1]
    const [y1, v1] = points[i]
    if (year <= y1) return v0 + ((year - y0) / (y1 - y0)) * (v1 - v0)
  }
  return points.at(-1)[1]
}

export function terrain(family, width, { top, bottom, margin = 10 }) {
  const hist = family.history
  const [now, nowVal] = hist.at(-1)
  const out = family.outlook
  const center = [...hist, ...out.map((p) => [p[0], p[1]])]
  const lowerPts = [[now, nowVal], ...out.map((p) => [p[0], p[2]])]
  const upperPts = [[now, nowVal], ...out.map((p) => [p[0], p[3]])]
  const all = [...hist.map((p) => p[1]), ...out.flatMap((p) => [p[2], p[3]])]
  const lo = Math.min(...all)
  const hi = Math.max(...all)
  const pad = (hi - lo) * 0.15 || hi * 0.1
  const yOf = scaleLinear([lo - pad, hi + pad], [bottom, top])
  const xOf = scaleLinear([hist[0][0], out.at(-1)[0]], [margin, width - margin])
  const yearOf = scaleLinear([margin, width - margin], [hist[0][0], out.at(-1)[0]])
  const cols = Array.from({ length: width }, (_, i) => yearOf(i))
  const h = (pts) => cols.map((yr) => Math.round(yOf(interpolate(pts, yr))))
  const mid = h(center)
  const up = h(upperPts)
  const down = h(lowerPts)
  return {
    center: mid,
    upper: cols.map((yr, i) => (yr <= now ? mid[i] : up[i])),
    lower: cols.map((yr, i) => (yr <= now ? mid[i] : down[i])),
    presentX: Math.round(xOf(now)),
    xOf,
    yearOf,
    valueAt: (yr) => interpolate(center, yr),
  }
}
