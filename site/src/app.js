// Câblage de la page : état, rendu des sections, événements.
import { searchFamilies } from './search.js'
import { fmtChange, fmtInt, fmtShare, verdict } from './format.js'
import { chartSvg } from './chart.js'
import { terrain } from './curve.js'
import { HERO, SAGE, SCENE_H, SCENE_W, drawScene, drawSprite } from './scene.js'

const DATA = JSON.parse(document.getElementById('site-data').textContent)
const FAMILIES = DATA.families
const BY_CODE = new Map(FAMILIES.map((f) => [f.code, f]))
const LAST = DATA.meta.last_year
const END = FAMILIES[0].outlook.at(-1)[0]
const FIRST = FAMILIES[0].history[0][0]
const $ = (id) => document.getElementById(id)
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c])
const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)').matches

const state = { code: 'M2X', year: LAST, terrain: null, frame: 0, manual: false }

// ---- couleurs de la scène, lues depuis le CSS (thème jour / nuit) ----
const probe = document.createElement('i')
probe.hidden = true
document.body.append(probe)
function palette() {
  const keys = ['sky1', 'sky2', 'cloud', 'hill', 'grass', 'grassDark', 'grassFuture', 'dirt', 'dirtDark', 'fog', 'path', 'post', 'board']
  const p = {}
  for (const k of keys) {
    probe.style.color = `var(--${k.replace(/[A-Z]/g, (m) => '-' + m.toLowerCase())})`
    p[k] = getComputedStyle(probe).color
  }
  const [r, g, b] = p.sky1.match(/\d+/g).map(Number)
  p.night = r + g + b < 250
  return p
}

// ---- scène ----
const world = $('world')
const ctx = world.getContext('2d')
let colors = palette()
function heroX() {
  return state.terrain.xOf(state.year)
}
function draw() {
  if (!state.terrain) return
  drawScene(ctx, state.terrain, colors, { x: heroX(), frame: state.frame })
  const f = BY_CODE.get(state.code)
  const value = state.terrain.valueAt(state.year)
  $('hud-year').textContent = Math.round(state.year)
  $('hud-value').textContent = `${fmtInt(value)} emplois`
  $('hud-when').textContent = state.year > LAST + 0.5 ? 'projection' : 'observé'
  $('year').value = Math.round(state.year)
  $('year-out').textContent = Math.round(state.year)
  for (const [id, yr] of [['sign-first', FIRST], ['sign-now', LAST], ['sign-end', END]]) {
    $(id).style.left = `${(state.terrain.xOf(yr) / SCENE_W) * 100}%`
  }
  world.setAttribute('aria-label', `Paysage de l'emploi : ${f.label}, ${Math.round(state.year)}`)
}

let walkTo = null
function setYear(target) {
  target = Math.max(FIRST, Math.min(END, target))
  if (reduceMotion) {
    state.year = target
    return draw()
  }
  const startWalk = walkTo === null
  walkTo = target
  if (!startWalk) return
  let tick = 0
  const step = () => {
    const d = walkTo - state.year
    if (Math.abs(d) < 0.05) {
      state.year = walkTo
      walkTo = null
      state.frame = 0
      return draw()
    }
    state.year += Math.sign(d) * Math.min(Math.abs(d), 0.35)
    if (++tick % 4 === 0) state.frame++
    draw()
    requestAnimationFrame(step)
  }
  requestAnimationFrame(step)
}

// ---- fiche métier ----
function sheet(f) {
  const v = verdict(f)
  const domain = DATA.domains[f.domain] || ''
  const sentence = {
    up: `Même dans l'hypothèse basse, il y aurait plus d'emplois en ${v.year} qu'aujourd'hui.`,
    down: `Même dans l'hypothèse haute, il y aurait moins d'emplois en ${v.year} qu'aujourd'hui.`,
    uncertain: `La fourchette va d'une baisse à une hausse : on ne peut pas trancher. La tendance est ${v.lean}.`,
  }[v.kind]
  const ages = f.senior_share == null ? '' : `
    <div class="fig-n"><b>${fmtShare(f.senior_share)}</b><span>ont 55 ans ou plus : autant de départs à la retraite à remplacer d'ici une dizaine d'années</span></div>
    <div class="fig-n"><b>${fmtShare(f.young_share)}</b><span>ont moins de 30 ans</span></div>`
  $('sheet').innerHTML = `
    <p class="domain">${esc(domain)}</p>
    <h2 id="sheet-title">${esc(f.label)}</h2>
    <div class="say v-${v.kind}">
      <canvas width="12" height="12" class="sage" aria-hidden="true"></canvas>
      <div><strong>${v.title} d'ici ${v.year}</strong><p>${sentence}</p></div>
    </div>
    <div class="figs">
      <div class="fig-n"><b>${fmtInt(v.now)}</b><span>emplois en ${LAST}</span></div>
      <div class="fig-n"><b>${fmtInt(v.central)}</b><span>en ${v.year} selon la projection (${fmtChange(v.now, v.central)})</span></div>
      <div class="fig-n"><b class="range"><span>${fmtInt(v.lower)}</span> à <span>${fmtInt(v.upper)}</span></b><span>fourchette : 8 chances sur 10 d'être dedans</span></div>
      ${ages}
    </div>
    <div class="fig chart" id="chart"></div>
    <p class="legend"><i class="l-hist"></i>observé <i class="l-proj"></i>projection <i class="l-band"></i>fourchette à 80 %</p>
    ${f.keywords.length ? `<details><summary>Les ${f.keywords.length} métiers regroupés ici</summary><ul class="kw">${f.keywords.map((k) => `<li>${esc(k)}</li>`).join('')}</ul></details>` : ''}
    <p class="note">Projection : tendance des 5 dernières années, amortie. Elle ne tient pas encore compte de l'IA, des crises ni des décisions politiques. <a href="#methode">Comment c'est calculé</a></p>`
  const sage = $('sheet').querySelector('.sage')
  drawSprite(sage.getContext('2d'), SAGE, 0, 0)
  drawChart()
}

let chartObserver = null
function drawChart() {
  const box = $('chart')
  if (!box) return
  const render = () => {
    box.innerHTML = chartSvg(BY_CODE.get(state.code), box.clientWidth, box.clientHeight)
  }
  chartObserver?.disconnect()
  chartObserver = new ResizeObserver(render)
  chartObserver.observe(box)
  render()
}

function select(code, { scroll = false } = {}) {
  const f = BY_CODE.get(code)
  if (!f) return
  state.code = code
  state.terrain = terrain(f, SCENE_W, { top: 52, bottom: SCENE_H - 12 })
  $('q').value = ''
  $('suggest').innerHTML = ''
  sheet(f)
  draw()
  for (const row of document.querySelectorAll('.reg-row')) row.setAttribute('aria-current', row.dataset.code === code)
  const hash = `metier-${code.toLowerCase()}`
  if (location.hash.slice(1) !== hash) history.replaceState(null, '', `#${hash}`)
  if (scroll) $('explorer').scrollIntoView({ behavior: reduceMotion ? 'auto' : 'smooth' })
}

// ---- recherche ----
function suggest() {
  const q = $('q').value
  const results = searchFamilies(FAMILIES, q)
  $('suggest').innerHTML = q.trim() && !results.length
    ? `<li class="empty">Aucun métier trouvé. Essaie un mot plus court, ou parcours le registre plus bas.</li>`
    : results.map((r) => `<li><button type="button" data-code="${r.family.code}">${esc(r.family.label)}</button></li>`).join('')
}
$('q').addEventListener('input', suggest)
$('suggest').addEventListener('click', (e) => {
  const b = e.target.closest('button[data-code]')
  if (b) select(b.dataset.code)
})
$('search-form').addEventListener('submit', (e) => {
  e.preventDefault()
  const first = searchFamilies(FAMILIES, $('q').value)[0]
  if (first) select(first.family.code)
})
for (const b of document.querySelectorAll('.presets button')) b.addEventListener('click', () => select(b.dataset.code))

// ---- voyage dans le temps : curseur, et défilement de la page vers le futur ----
$('year').min = FIRST
$('year').max = END
$('year').addEventListener('input', (e) => {
  state.manual = true
  state.year = Number(e.target.value)
  draw()
})
let ticking = false
addEventListener('scroll', () => {
  if (ticking) return
  ticking = true
  requestAnimationFrame(() => {
    ticking = false
    const section = $('explorer')
    const span = Math.max(1, section.offsetTop + section.offsetHeight - innerHeight)
    const p = Math.max(0, Math.min(1, scrollY / span))
    if (state.manual && p > 0.02) state.manual = false
    if (!state.manual) setYear(LAST + p * (END - LAST))
  })
}, { passive: true })

// ---- registre ----
function registry() {
  const domain = $('reg-domain').value
  const order = $('reg-sort').value
  const rows = FAMILIES.filter((f) => !domain || f.domain === domain).map((f) => ({ f, v: verdict(f) }))
  const change = (r) => r.v.central / r.v.now - 1
  if (order === 'up') rows.sort((a, b) => change(b) - change(a))
  if (order === 'down') rows.sort((a, b) => change(a) - change(b))
  if (order === 'name') rows.sort((a, b) => a.f.label.localeCompare(b.f.label, 'fr'))
  const max = Math.max(...FAMILIES.map((f) => Math.abs(verdict(f).central / verdict(f).now - 1)))
  $('reg-list').innerHTML = rows.map(({ f, v }) => {
    const c = change({ v })
    const w = (Math.abs(c) / max) * 50
    return `<li><button type="button" class="reg-row" data-code="${f.code}" aria-current="${f.code === state.code}">
      <span class="reg-name">${esc(f.label)}</span>
      <span class="reg-now">${fmtInt(v.now)}</span>
      <span class="reg-bar"><i class="v-${v.kind}" style="${c >= 0 ? 'left:50%' : `left:${50 - w}%`};width:${w}%"></i></span>
      <span class="reg-chg v-${v.kind}">${fmtChange(v.now, v.central)}</span>
    </button></li>`
  }).join('')
  $('reg-count').textContent = `${rows.length} famille${rows.length > 1 ? 's' : ''} de métiers`
}

function registrySummary() {
  const kinds = { up: 0, down: 0, uncertain: 0 }
  for (const f of FAMILIES) kinds[verdict(f).kind]++
  const n = FAMILIES.length
  if (kinds.uncertain > n / 2) $('reg-title').textContent = `D'ici ${END}, la plupart des métiers restent dans la brume`
  const plural = (k, one, many) => `<b>${k}</b> ${k > 1 ? many : one}`
  $('reg-summary').innerHTML = `Sur ${n} familles : ${plural(kinds.up, 'hausse probable', 'hausses probables')}, ${plural(kinds.down, 'baisse probable', 'baisses probables')}, ${plural(kinds.uncertain, 'trajectoire incertaine', 'trajectoires incertaines')}. À 6 ans, la fourchette reste large : la méthode refuse de trancher quand le passé ne le permet pas.`
}
$('reg-domain').innerHTML = `<option value="">Tous les domaines</option>${Object.entries(DATA.domains)
  .filter(([c]) => FAMILIES.some((f) => f.domain === c))
  .map(([c, l]) => `<option value="${c}">${esc(l)}</option>`).join('')}`
$('reg-domain').addEventListener('change', registry)
$('reg-sort').addEventListener('change', registry)
$('reg-list').addEventListener('click', (e) => {
  const b = e.target.closest('.reg-row')
  if (b) select(b.dataset.code, { scroll: true })
})

// ---- notre score ----
const pct1 = (x) => `${(x * 100).toLocaleString('fr-FR', { maximumFractionDigits: 1 })} %`
function score() {
  const why = (t) => {
    const r = []
    if (t.wins < t.runs) r.push(`moins précise que « rien ne change » sur ${t.runs - t.wins} période${t.runs - t.wins > 1 ? 's' : ''} sur ${t.runs}`)
    if (t.rank <= 0) r.push('elle ne classe pas mieux les métiers que le hasard')
    if (t.coverage < 0.7) r.push(`fourchettes trop étroites : la réalité est tombée dedans dans ${pct1(t.coverage)} des cas, il en fallait au moins 70 %`)
    if (t.coverage > 0.9) r.push(`fourchettes trop larges : la réalité est tombée dedans dans ${pct1(t.coverage)} des cas`)
    return r
  }
  $('score-cards').innerHTML = DATA.validation.map((t) => {
    const max = Math.max(t.naive_error, t.model_error)
    return `<article class="card ${t.verdict === 'GO' ? 'go' : 'nogo'}">
      <p class="tag">${t.decisive ? 'Test décisif' : 'Contrôle indicatif'}</p>
      <h3>${esc(t.name)}</h3>
      <p class="meta">${esc(t.data)} · ${t.runs === 1 ? t.periods[0].replace('→', ' → ') : `${t.runs} périodes, de ${t.periods[0].split('→')[0]} à ${t.periods.at(-1).split('→')[1]}`}</p>
      <div class="duel">
        <span>« Rien ne change »</span><span class="bar"><i style="width:${(t.naive_error / max) * 100}%"></i></span><b>${t.naive_error.toLocaleString('fr-FR')}</b>
        <span>Notre méthode</span><span class="bar"><i class="ours" style="width:${(t.model_error / max) * 100}%"></i></span><b>${t.model_error.toLocaleString('fr-FR')}</b>
      </div>
      <p class="small">Erreur moyenne, en points de part d'emploi (plus c'est court, mieux c'est). Meilleure ${t.wins} fois sur ${t.runs}. Réalité dans la fourchette : ${pct1(t.coverage)}.</p>
      <p class="verdict">${t.verdict === 'GO' ? 'Réussi' : 'Raté'}${why(t).length ? ` : ${why(t).join(' ; ')}` : ''}</p>
    </article>`
  }).join('')
}

// ---- démarrage ----
function fromHash() {
  const m = location.hash.match(/^#metier-([a-z0-9]{3})$/)
  return m && BY_CODE.has(m[1].toUpperCase()) ? m[1].toUpperCase() : null
}
addEventListener('hashchange', () => {
  const code = fromHash()
  if (code && code !== state.code) select(code, { scroll: true })
})
matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => {
  colors = palette()
  draw()
})
new MutationObserver(() => {
  colors = palette()
  draw()
}).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] })

drawSprite($('logo').getContext('2d'), HERO, 0, 0)
$('total').textContent = fmtInt(DATA.meta.total_last_year)
$('generated').textContent = new Date(DATA.meta.generated).toLocaleDateString('fr-FR', { day: 'numeric', month: 'long', year: 'numeric' })
$('fingerprints').innerHTML = Object.entries(DATA.meta.fingerprints).map(([n, h]) => `<li><code>${esc(n)}</code> <code>${h}</code></li>`).join('')
select(fromHash() || state.code)
registry()
registrySummary()
score()
