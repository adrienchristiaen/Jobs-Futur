// L'intro : un court film piloté par le défilement. L'explorateur marche de 2004 à 2040 ;
// le décor défile en couches (parallaxe), le brouillard monte après aujourd'hui, l'IA et les
// crises apparaissent, puis un iris se ferme sur lui avant la recherche.
import { drawSprite, HERO_FRAMES } from './scene.js'

export const CHAPTERS = [
  { id: 'start', from: 0, to: 0.13 },
  { id: 'past', from: 0.13, to: 0.33 },
  { id: 'now', from: 0.33, to: 0.43 },
  { id: 'press', from: 0.43, to: 0.62 },
  { id: 'fog', from: 0.62, to: 0.76 },
  { id: 'forces', from: 0.76, to: 0.9 },
  { id: 'you', from: 0.9, to: 1 },
]
const FADE = 0.035

// Fondu enchaîné centré sur chaque frontière : à la frontière, les deux chapitres sont à moitié.
export function chapterOpacity(c, p) {
  const fadeIn = c.from === 0 ? 1 : (p - c.from + FADE / 2) / FADE
  const fadeOut = c.to === 1 ? 1 : (c.to + FADE / 2 - p) / FADE
  return Math.max(0, Math.min(1, fadeIn, fadeOut))
}

// 0 → premier jour ; de 0.4 à 0.6 on reste à aujourd'hui (le temps de lire la presse) ;
// 0.88 → dernière année projetée
export const NOW_FROM = 0.4
export const NOW_TO = 0.6
export function yearAt(p, first, now, last) {
  if (p <= NOW_FROM) return first + (p / NOW_FROM) * (now - first)
  if (p <= NOW_TO) return now
  return Math.min(last, now + ((p - NOW_TO) / (0.88 - NOW_TO)) * (last - now))
}

// Avancement d'un chapitre : 0 au début, 1 à la fin.
export function chapterProgress(c, p) {
  return Math.max(0, Math.min(1, (p - c.from) / (c.to - c.from)))
}

export function irisAt(p) {
  if (p < 0.93) return 1
  const v = 1 - (p - 0.93) / 0.07
  return v < 1e-6 ? 0 : v
}

export function introFacts(families) {
  const at = (f, y) => f.history.find((h) => h[0] === y)?.[1]
  const first = families[0].history[0][0]
  const last = families[0].history.at(-1)[0]
  let total0 = 0
  let total1 = 0
  for (const f of families) {
    total0 += at(f, first) || 0
    total1 += at(f, last) || 0
  }
  const solid = families.filter((f) => !f.fragile?.length && at(f, first) >= 150000 && at(f, last))
  const ratio = (f) => at(f, last) / at(f, first)
  const sorted = [...solid].sort((a, b) => ratio(b) - ratio(a))
  const pick = (f) => f && { code: f.code, label: f.label, ratio: ratio(f) }
  return { first, last, total0, total1, riser: pick(sorted[0]), faller: pick(sorted.at(-1)) }
}

// ---- dessin ----
const FILM_ROBOT = ['..kk..', '.kcck.', 'kcwcwk', 'kcccck', '.kkkk.', 'kcmcck', '.kcck.', '.k..k.']
const FILM_RC = { c: '#9aa7b8', m: '#e04838' }

// Mélange de deux couleurs #rrggbb, résultat en #rrggbb.
function mix(a, b, t) {
  const pa = a.match(/\w\w/g).map((h) => parseInt(h, 16))
  const pb = b.match(/\w\w/g).map((h) => parseInt(h, 16))
  return '#' + pa.map((v, i) => Math.round(v + (pb[i] - v) * t).toString(16).padStart(2, '0')).join('')
}

function ridge(ctx, W, H, offset, base, amp, freq, color, seed) {
  ctx.fillStyle = color
  for (let x = 0; x < W; x++) {
    const u = (x + offset) * freq
    const y = Math.round(base + Math.sin(u + seed) * amp + Math.sin(u * 2.3 + seed * 2) * amp * 0.35)
    ctx.fillRect(x, y, 1, H - y)
  }
}

// state : { p, W, H, frame, night }
export function drawIntro(ctx, { p, frame, night }) {
  const W = ctx.canvas.width
  const H = ctx.canvas.height
  const future = Math.max(0, Math.min(1, (p - NOW_TO) / 0.2)) // 0 avant aujourd'hui, 1 dans le brouillard
  // ciel : jour → crépuscule → nuit brumeuse
  const top = night ? mix('#101a3c', '#1a1033', future) : mix('#7cc6ff', '#4a3f7a', future)
  const bottom = night ? mix('#28386e', '#3b2a5c', future) : mix('#d8f0ff', '#e0a37a', future)
  for (let i = 0; i < 6; i++) {
    ctx.fillStyle = mix(top, bottom, i / 5)
    ctx.fillRect(0, Math.floor((i * H * 0.7) / 6), W, Math.ceil((H * 0.7) / 6) + 1)
  }
  // soleil qui descend
  ctx.fillStyle = future > 0.6 ? '#f4f1d0' : '#fff3a8'
  const sy = Math.round(H * 0.18 + future * H * 0.25)
  ctx.fillRect(Math.round(W * 0.78) - 6, sy - 6, 12, 12)
  ctx.fillRect(Math.round(W * 0.78) - 8, sy - 4, 16, 8)
  // trois couches qui défilent à des vitesses différentes
  const travel = p * W * 3
  ridge(ctx, W, H, travel * 0.15, H * 0.42, H * 0.06, 0.035, night ? '#2b3566' : mix('#8fa6d6', '#5b4a86', future), 1)
  ridge(ctx, W, H, travel * 0.4, H * 0.56, H * 0.05, 0.05, night ? '#1f4a3a' : mix('#5fae6a', '#3e5f66', future), 4)
  const groundY = Math.round(H * 0.72)
  ctx.fillStyle = night ? '#2c6b3a' : mix('#4fa34f', '#2f4a52', future)
  ctx.fillRect(0, groundY, W, H - groundY)
  // sol : herbe et cailloux au premier plan, le plus rapide
  const off = Math.floor(travel) % 16
  ctx.fillStyle = night ? '#1f4f2b' : mix('#3b8c3f', '#24383f', future)
  for (let x = -off; x < W; x += 16) {
    ctx.fillRect(x, groundY + 3, 3, 1)
    ctx.fillRect(x + 8, groundY + 9, 2, 1)
  }
  // le chemin du passé s'arrête aujourd'hui : bornes des années
  const heroX = Math.round(W * 0.32)
  const yearsVisible = 8
  const pxPerYear = (W * 3) / 36
  const yearNow = yearAt(p, 2004, 2024, 2040)
  for (let y = 2004; y <= 2040; y += 4) {
    const x = Math.round(heroX + (y - yearNow) * pxPerYear * 0.75)
    if (x < -10 || x > W + 10 || Math.abs(y - yearNow) > yearsVisible * 2) continue
    ctx.fillStyle = '#5c3a1e'
    ctx.fillRect(x, groundY - 9, 2, 9)
    ctx.fillStyle = y <= 2024 ? '#f2d39b' : '#b9a7d6'
    ctx.fillRect(x - 4, groundY - 13, 10, 5)
  }
  // brouillard : colonnes tramées, de plus en plus denses
  if (future > 0) {
    ctx.fillStyle = night ? 'rgba(200,190,255,0.5)' : 'rgba(255,255,255,0.55)'
    const density = Math.floor(future * 6)
    for (let y = Math.round(H * 0.35); y < H; y += 2) {
      for (let x = (y / 2) % 2; x < W; x += 2) {
        if (((x * 7 + y * 3 + Math.floor(travel / 4)) % 8) < density) ctx.fillRect(x, y, 1, 1)
      }
    }
  }
  // l'IA : des robots apparaissent dans le brouillard ; les crises : un nuage d'orage
  // la presse : des journaux s'envolent autour de l'explorateur
  const press = p > 0.42 && p < 0.64 ? Math.min(1, (p - 0.42) / 0.04, (0.64 - p) / 0.04) : 0
  if (press > 0) {
    for (let i = 0; i < 9; i++) {
      const t = (frame * (0.6 + (i % 3) * 0.25) + i * 37) % (groundY + 20)
      const x = Math.round(((i * 0.11 + 0.05) * W + Math.sin((frame + i * 9) / 5) * 6) % W)
      const y = Math.round(t - 20)
      if ((i + 1) / 9 > press) continue
      ctx.fillStyle = '#f4f1e6'
      ctx.fillRect(x, y, 9, 7)
      ctx.fillStyle = '#4b4f63'
      ctx.fillRect(x + 1, y + 1, 7, 1)
      ctx.fillRect(x + 1, y + 3, 3, 1)
      ctx.fillRect(x + 5, y + 3, 3, 1)
      ctx.fillRect(x + 1, y + 5, 7, 1)
    }
  }
  const forces = Math.max(0, Math.min(1, (p - 0.76) / 0.1))
  if (forces > 0) {
    for (let i = 0; i < 3; i++) {
      const rx = Math.round(W * (0.55 + i * 0.13) - forces * 10 + Math.sin(frame / 3 + i) * 1)
      if (forces > i * 0.25) drawSprite(ctx, FILM_ROBOT, rx, groundY - FILM_ROBOT.length * 2, 2, FILM_RC)
    }
    const cx = Math.round(W * 0.6)
    ctx.fillStyle = '#4b4f63'
    const cy = Math.round(H * 0.3)
    ctx.fillRect(cx - 14, cy + 4, 28, 6)
    ctx.fillRect(cx - 9, cy, 18, 4)
    ctx.fillStyle = '#7fb2ff'
    for (let i = 0; i < 12; i++) ctx.fillRect(cx - 12 + ((i * 5) % 26), cy + 12 + ((i * 7 + frame * 2) % (groundY - cy - 12)), 1, 3)
  }
  // l'explorateur, deux fois plus grand
  const hero = HERO_FRAMES[frame % HERO_FRAMES.length]
  drawSprite(ctx, hero, heroX, groundY - hero.length * 2 + 2, 2)
  return { heroX: heroX + 12, heroY: groundY - 14 }
}
