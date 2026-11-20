// Le guide : l'explorateur traverse un monde par rubrique, en bas de l'écran, au rythme de la
// lecture. Sa marche est la barre de progression ; cliquer sur la bande y emmène.
import { drawSprite, HERO_FRAMES } from './scene.js'

export const GUIDE_W = 320
export const GUIDE_H = 26

export const WORLDS = {
  explorer: 'plaine',
  registre: 'ville',
  'ia-aujourdhui': 'labo',
  fiabilite: 'archives',
}

// sections : [{ id, top }] dans l'ordre de la page ; max : hauteur défilable.
export function segments(sections, max) {
  return sections.map((s, i) => ({
    id: s.id,
    world: WORLDS[s.id] || 'plaine',
    from: i === 0 ? 0 : Math.min(1, s.top / max),
    to: i === sections.length - 1 ? 1 : Math.min(1, sections[i + 1].top / max),
  }))
}

export function worldAt(segs, p) {
  return (segs.find((s) => p >= s.from && p < s.to) || segs.at(-1)).world
}

export function heroPos(p, width, spriteW) {
  const min = 4
  const max = width - spriteW - 4
  return Math.round(min + Math.max(0, Math.min(1, p)) * (max - min))
}

// ---- compagnons (personnages originaux) ----
const ROBOT = [
  '...kk...',
  '..kcck..',
  '.kcccck.',
  '.kcwcwk.',
  '.kcccck.',
  '..kkkk..',
  '.kcmcck.',
  '.kcccck.',
  '..k..k..',
]
const UMBRELLA = [
  '...kkkkkk...',
  '.kkrrrrrrkk.',
  'krrrwrrwrrrk',
  'kkkkkkkkkkkk',
  '.....k......',
]
const COLORS = { c: '#9aa7b8', m: '#e04838' }

// ---- décors, en tuiles de 4 px, couleurs fixes (jour) ou assombries (nuit) ----
const PAL = {
  plaine: { sky: ['#8fd3ff', '#1e2a52'], ground: '#5cb85c', dark: '#3b8c3f', deco: '#2f6b33' },
  ville: { sky: ['#a8c8ff', '#1f2547'], ground: '#9a9aa6', dark: '#6b6b78', deco: '#4b5a8c' },
  labo: { sky: ['#cfc4ff', '#241d47'], ground: '#5b6178', dark: '#3e4357', deco: '#7b4bd1' },
  archives: { sky: ['#f3d7a8', '#3a2a1f'], ground: '#a0703f', dark: '#704c2a', deco: '#5c3a1e' },
}

// Pseudo-hasard stable par colonne : le décor ne bouge pas d'un rendu à l'autre.
function hash(x) {
  let h = Math.imul(x ^ 0x9e3779b9, 0x85ebca6b)
  h ^= h >>> 13
  h = Math.imul(h, 0xc2b2ae35)
  return (h ^ (h >>> 16)) >>> 0
}

function decor(ctx, world, x0, x1, night) {
  const p = PAL[world]
  ctx.fillStyle = p.sky[night ? 1 : 0]
  ctx.fillRect(x0, 0, x1 - x0, GUIDE_H)
  for (let x = x0; x < x1; x += 4) {
    const k = hash(x)
    if (world === 'plaine' && k % 4 === 0) {
      ctx.fillStyle = p.deco
      ctx.fillRect(x + 1, 10, 3, 6)
      ctx.fillRect(x, 8, 5, 3)
    } else if (world === 'ville' && k % 3 !== 0) {
      const h = 6 + (k % 9)
      ctx.fillStyle = p.deco
      ctx.fillRect(x, 18 - h, 4, h)
      ctx.fillStyle = night ? '#f2c94c' : '#dfe8ff'
      if (h > 8) ctx.fillRect(x + 1, 18 - h + 2, 1, 1)
    } else if (world === 'labo' && k % 3 === 0) {
      ctx.fillStyle = p.deco
      ctx.fillRect(x, 9, 4, 3)
      ctx.fillStyle = night ? '#7df0c8' : '#ffffff'
      ctx.fillRect(x + 1, 10, 2, 1)
      ctx.fillStyle = p.dark
      ctx.fillRect(x + 1, 12, 2, 6)
    } else if (world === 'archives' && k % 2 === 0) {
      ctx.fillStyle = p.deco
      ctx.fillRect(x, 6, 4, 12)
      ctx.fillStyle = ['#c0392b', '#2e86c1', '#d4ac0d', '#27ae60'][k % 4]
      ctx.fillRect(x + 1, 7 + (k % 3), 1, 4)
      ctx.fillRect(x + 2, 12, 1, 5)
    }
  }
  ctx.fillStyle = p.ground
  ctx.fillRect(x0, 18, x1 - x0, GUIDE_H - 18)
  ctx.fillStyle = p.dark
  for (let x = x0; x < x1; x += 2) if ((x / 2) % 3 === 0) ctx.fillRect(x, 20 + ((x / 2) % 2) * 2, 1, 1)
}

// state : { p, frame, companion: null | 'robot' | 'pluie', night, segs }
export function drawGuide(ctx, state) {
  const W = ctx.canvas.width
  ctx.clearRect(0, 0, W, GUIDE_H)
  for (const s of state.segs) {
    decor(ctx, s.world, Math.floor(s.from * W), Math.ceil(s.to * W), state.night)
    if (s.from > 0) {
      // panneau d'entrée de chaque monde
      const x = Math.floor(s.from * W)
      ctx.fillStyle = '#5c3a1e'
      ctx.fillRect(x, 11, 1, 7)
      ctx.fillStyle = '#f2d39b'
      ctx.fillRect(x - 2, 9, 5, 3)
    }
  }
  const x = heroPos(state.p, W, 12)
  const hero = HERO_FRAMES[state.frame % HERO_FRAMES.length]
  drawSprite(ctx, hero, x, 19 - hero.length, 1)
  if (state.companion === 'robot') drawSprite(ctx, ROBOT, x - 10, 19 - ROBOT.length, 1, COLORS)
  if (state.companion === 'pluie') {
    drawSprite(ctx, UMBRELLA, x, 19 - 14 - UMBRELLA.length + 1, 1)
    ctx.fillStyle = '#7fb2ff'
    for (let i = 0; i < 18; i++) {
      const rx = (x - 30 + ((i * 37 + state.frame * 3) % 72) + W) % W
      ctx.fillRect(rx, (i * 5 + state.frame * 2) % 16, 1, 2)
    }
  }
}
