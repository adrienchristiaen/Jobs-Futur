// Scène pixel art (personnages et décors originaux) dessinée sur un canvas basse définition.
// Le sol suit la courbe d'emploi ; au-delà d'aujourd'hui, la brume couvre la fourchette.

export const SCENE_W = 320
export const SCENE_H = 168

// Explorateur : casquette rouge, veste bleue, sac jaune. k contour, s peau, w blanc.
const HERO_TOP = [
  '....kkkk....',
  '...krrrrk...',
  '..krrrrrrkk.',
  '...kssssk...',
  '...kswskk...',
  '...kssssk...',
  '..kkbbbbkyk.',
  '.ksbbbbbkyyk',
  '.ksbbwbbkyyk',
  '..kbbbbbkyk.',
  '...kggggk...',
]
const HERO_LEGS = [
  ['...kgkkgk...', '..kgk..kgk..', '..kk....kk..'],
  ['....kggk....', '....kgk.....', '....kkk.....'],
]
// Archiviste : chapeau, lunettes, longue robe verte, parchemin.
export const SAGE = [
  '....kkkk....',
  '..kkppppkk..',
  '.kpppppppk..',
  '..kssssk....',
  '..kwkwkk....',
  '..kssssk....',
  '..kvvvvk....',
  '.kvvvvvvkww.',
  '.kvvvvvvkww.',
  '.kvvvvvvk...',
  '.kvvvvvvk...',
  '..kkkkkk....',
]
export const HERO = [...HERO_TOP, ...HERO_LEGS[0]]
export const HERO_FRAMES = HERO_LEGS.map((legs) => [...HERO_TOP, ...legs])
const SPRITE_COLORS = {
  k: '#1b1b2f', r: '#e04838', s: '#f2c08a', w: '#ffffff', b: '#3a64c8',
  y: '#f2c94c', g: '#5a5f73', p: '#7a4fb8', v: '#2f8f5b',
}

export function drawSprite(ctx, rows, x0, y0, scale = 1, extra = {}) {
  rows.forEach((row, y) => {
    ;[...row].forEach((c, x) => {
      if (c === '.') return
      ctx.fillStyle = extra[c] || SPRITE_COLORS[c]
      ctx.fillRect(x0 + x * scale, y0 + y * scale, scale, scale)
    })
  })
}

function seeded(seed) {
  let s = seed
  return () => (s = (s * 16807) % 2147483647) / 2147483647
}

function sky(ctx, p) {
  const bands = 8
  for (let i = 0; i < bands; i++) {
    const t = i / (bands - 1)
    ctx.fillStyle = t < 0.5 ? p.sky1 : p.sky2
    ctx.fillRect(0, Math.floor((i * SCENE_H) / bands), SCENE_W, Math.ceil(SCENE_H / bands))
  }
  // tramage entre les deux teintes du ciel, comme sur une console portable
  ctx.fillStyle = p.sky2
  for (let y = SCENE_H * 0.35; y < SCENE_H * 0.5; y += 2) {
    for (let x = (y / 2) % 4; x < SCENE_W; x += 4) ctx.fillRect(x, y, 1, 1)
  }
  const rnd = seeded(7)
  if (p.night) {
    ctx.fillStyle = '#ffffff'
    for (let i = 0; i < 40; i++) ctx.fillRect(Math.floor(rnd() * SCENE_W), Math.floor(rnd() * 70), 1, 1)
  }
  ctx.fillStyle = p.night ? '#f4f1d0' : '#fff3a8'
  for (let dy = -7; dy <= 7; dy++) {
    const w = Math.round(Math.sqrt(49 - dy * dy))
    ctx.fillRect(268 - w, 26 + dy, w * 2, 1)
  }
  if (p.night) {
    ctx.fillStyle = p.sky1
    for (let dy = -7; dy <= 7; dy++) {
      const w = Math.round(Math.sqrt(49 - dy * dy))
      ctx.fillRect(272 - w, 23 + dy, w * 2, 1)
    }
  }
  ctx.fillStyle = p.cloud
  for (let i = 0; i < 4; i++) {
    const cx = Math.floor(rnd() * 240)
    const cy = 14 + Math.floor(rnd() * 34)
    ctx.fillRect(cx, cy, 22, 4)
    ctx.fillRect(cx + 4, cy - 3, 12, 3)
    ctx.fillRect(cx + 8, cy - 5, 6, 2)
  }
}

function hills(ctx, p) {
  ctx.fillStyle = p.hill
  for (let x = 0; x < SCENE_W; x++) {
    const h = 72 + Math.round(10 * Math.sin(x / 23) + 6 * Math.sin(x / 9 + 1))
    ctx.fillRect(x, h, 1, SCENE_H - h)
  }
}

function sign(ctx, p, x, groundY) {
  ctx.fillStyle = p.post
  ctx.fillRect(x, groundY - 12, 2, 12)
  ctx.fillRect(x - 6, groundY - 16, 14, 6)
  ctx.fillStyle = p.board
  ctx.fillRect(x - 5, groundY - 15, 12, 4)
}

export function drawScene(ctx, t, p, hero, storm = false) {
  ctx.imageSmoothingEnabled = false
  sky(ctx, p)
  hills(ctx, p)
  const rnd = seeded(42)
  for (let x = 0; x < SCENE_W; x++) {
    const past = x <= t.presentX
    const top = past ? t.center[x] : t.lower[x]
    ctx.fillStyle = past ? p.grass : p.grassFuture
    ctx.fillRect(x, top, 1, 3)
    ctx.fillStyle = p.dirt
    ctx.fillRect(x, top + 3, 1, SCENE_H - top - 3)
    ctx.fillStyle = p.dirtDark
    for (let y = top + 5 + (x % 3); y < SCENE_H; y += 6) ctx.fillRect(x, y, 1, 1)
    if (past && rnd() < 0.08) {
      ctx.fillStyle = p.grassDark
      ctx.fillRect(x, top - 2, 1, 2)
    }
    if (!past) {
      // brume tramée : la fourchette, de l'hypothèse basse à l'hypothèse haute
      ctx.fillStyle = p.fog
      for (let y = t.upper[x]; y < t.lower[x]; y++) if ((x + y) % 2 === 0) ctx.fillRect(x, y, 1, 1)
      if (x % 4 < 2) {
        ctx.fillStyle = p.path
        ctx.fillRect(x, t.center[x], 1, 2)
      }
    }
  }
  sign(ctx, p, 10, t.center[10])
  sign(ctx, p, t.presentX, t.center[t.presentX])
  sign(ctx, p, SCENE_W - 12, t.lower[SCENE_W - 12])
  const hx = Math.max(0, Math.min(SCENE_W - 12, Math.round(hero.x) - 6))
  const ground = t.center[Math.max(0, Math.min(SCENE_W - 1, Math.round(hero.x)))]
  const rows = [...HERO_TOP, ...HERO_LEGS[hero.frame % 2]]
  ctx.fillStyle = 'rgba(0,0,0,.25)'
  ctx.fillRect(hx + 2, ground, 8, 1)
  drawSprite(ctx, rows, hx, ground - rows.length)
  if (storm) rain(ctx)
}

// Crise : ciel assombri et pluie fine.
function rain(ctx) {
  ctx.fillStyle = 'rgba(20,24,44,.35)'
  ctx.fillRect(0, 0, SCENE_W, SCENE_H)
  ctx.fillStyle = 'rgba(200,215,255,.8)'
  const rnd = seeded(99)
  for (let i = 0; i < 90; i++) {
    const x = Math.floor(rnd() * SCENE_W)
    const y = Math.floor(rnd() * SCENE_H)
    ctx.fillRect(x, y, 1, 3)
  }
}
