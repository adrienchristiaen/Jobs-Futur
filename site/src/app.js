// Câblage de la page : état, rendu des sections, événements.
import { loadSiteData } from './load.js'
import { searchFamilies, searchTitles } from './search.js'
import { fmtChange, fmtInt, fmtShare, verdict } from './format.js'
import { chartSvg, signalSvg } from './chart.js'
import { exposureLevel, scenarioSummary } from './scenario.js'
import { aiRange, essentialsHtml, fmtApprox, measuresHtml, outlook2030Html, wagesHtml, regionMapSvg, regionPanelHtml, agreementWord } from './extras.js'
import { terrain } from './curve.js'
import { subsHtml, professionHtml, professionFor } from './subs.js'
import { metierHtml, keyFigures, nowHtml, layersHtml, methodHtml, qualityHtml, futureHtml, compareBlock } from './metier.js'
import { jobCurveHtml, marketHtml } from './job-curve.js'
import { HERO, SAGE, SCENE_H, SCENE_W, drawScene, drawSprite } from './scene.js'
import { segments, drawGuide } from './guide.js'
import { CHAPTERS, chapterOpacity, chapterProgress, drawIntro, introFacts, irisAt, yearAt, NOW_TO } from './intro.js'
import { pressHtml, pressStep } from './press.js'
import { mountVoie } from './voie.js'
import { dashboardHtml } from './dashboard.js'

const DATA = await loadSiteData()
const FAMILIES = DATA.families
const BY_CODE = new Map(FAMILIES.map((f) => [f.code, f]))
// sous-familles (5 caractères) → leur fiche ; la famille est le préfixe à 3 caractères
const SUB_BY_CODE = new Map(FAMILIES.flatMap((f) => (f.subs || []).map((s) => [s.code, s])))
const familyOf = (code) => (BY_CODE.has(code) ? code : BY_CODE.has(code.slice(0, 3)) ? code.slice(0, 3) : null)
const LAST = DATA.meta.last_year
const END = FAMILIES[0].outlook.at(-1)[0]
const REG_YEAR = 2030 // le registre compare à 2030 ; la fiche laisse choisir l'horizon
const HORIZONS = [2030, 2035, 2040].filter((y) => y <= END)
const FIRST = FAMILIES[0].history[0][0]
const $ = (id) => document.getElementById(id)
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c])
const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)').matches

const state = { code: 'M2X', year: LAST, terrain: null, frame: 0, manual: false, scenario: null, tab: 'ia', region: '11', horizon: 2030, sub: null, profession: null, rome: null, fiche: null }
const SHOWN = new Set(DATA.meta.scenarios?.shown || [])
const DEFS = (DATA.meta.scenarios?.definitions || []).filter((d) => !SHOWN.size || SHOWN.has(d.key))
const DEF = new Map(DEFS.map((d) => [d.key, d]))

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
  drawScene(ctx, state.terrain, colors, { x: heroX(), frame: state.frame }, DEF.get(state.scenario)?.group === 'Crise')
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

// ---- partager et imprimer une fiche ----
function copyLink() {
  const url = `${location.href.split('#')[0]}#metier-${state.code.toLowerCase()}`
  const done = (msg) => {
    $('copied').textContent = msg
    clearTimeout(copyLink.t)
    copyLink.t = setTimeout(() => ($('copied').textContent = ''), 2500)
  }
  ;(navigator.clipboard?.writeText(url) ?? Promise.reject())
    .then(() => done('Lien copié'))
    .catch(() => {
      $('copied').innerHTML = `<label>Copie ce lien : <input readonly value="${esc(url)}" size="40"></label>`
      $('copied').querySelector('input').select()
    })
}

// ---- horizon : 2030 testé directement, 2035 et 2040 avec une fourchette extrapolée ----
function horizonPicker() {
  if (HORIZONS.length < 2) return ''
  return `<div class="horizon" role="group" aria-label="Horizon de la projection"><span>Voir jusqu'en</span>${HORIZONS.map((y) => `<button type="button" data-horizon="${y}" aria-pressed="${y === state.horizon}">${y}</button>`).join('')}</div>`
}
function longNote(year) {
  if (year <= LAST + 6) return ''
  const h = String(Math.round((year - LAST) / 5) * 5)
  const t = DATA.meta.long_horizon?.[h === '10' || h === '15' ? h : '15']?.principale
  const pctTxt = (x) => `${Math.round(x * 100)} %`
  const test = t ? `Testée sur le passé à ${h} ans (années 1990 à 2010), la méthode a vu plus juste que le simple pari « tout reste comme aujourd'hui » ${t.wins} fois sur ${t.runs}, et la zone probable a contenu le vrai chiffre plus de 8 fois sur 10.` : ''
  return `<p class="long-note">Au-delà de ${LAST + 6}, la zone probable s'élargit : elle est calculée à partir des erreurs passées de la méthode. ${test} Elle couvre les aléas « normaux » du passé, pas une rupture comme l'IA : pour ça, regarde « Et si… ».</p>`
}

// ---- sous-familles (225 familles fines de la Dares, test v5) ----
function searchedNote(f) {
  const s = state.sub && SUB_BY_CODE.get(state.sub)
  if (state.title && s) return `<p class="searched">Tu cherchais <b>${esc(state.title)}</b> : la Dares le compte dans « ${esc(s.label)} », une des ${f.subs.length} sous-familles ci-dessous.</p>`
  if (state.title) return `<p class="searched">Tu cherchais <b>${esc(state.title)}</b> : ce métier fait partie de la famille ci-dessous, suivie par la Dares.</p>`
  if (s) return `<p class="searched">Sous-famille <b>${esc(s.label)}</b> : elle fait partie de la famille ci-dessous.</p>`
  return ''
}
function subsBlock(f, year) {
  if (!f.subs) return ''
  const t = DATA.meta.v5?.summary?.['b+zone']
  const cov = t ? Math.round(t.coverage * 10) : 8
  return `<h3 class="sub" id="sous-familles">Dans le détail : ${f.subs.length} sous-familles</h3>
    <p class="sub-intro">Leur passé diffère, parfois beaucoup. Pour l'avenir, testé sur le passé, suivre la tendance propre de chaque sous-famille n'a pas fait mieux que partir de l'avenir de la famille et du poids actuel de la sous-famille dedans. C'est donc ce qu'on affiche, avec une zone probable qui tient compte du fait que ce poids bouge (elle a contenu le vrai chiffre ${cov} fois sur 10).</p>
    ${subsHtml(f.subs, { target: year, highlight: state.sub, esc })}
    <p class="note">${f.professions?.length ? 'Certains métiers restent regroupés même ici. Quand une profession a un registre officiel, elle a sa propre fiche juste en dessous.' : 'Certains métiers restent regroupés même ici : leurs chiffres propres viendront de registres officiels quand il en existe.'}</p>`
}

function professionsBlock(f, year) {
  if (!f.professions?.length) return ''
  const t = DATA.meta.v6
  const note = t?.decision?.chosen === 'propre'
    ? 'Testé sur le passé, prolonger la tendance propre de la profession a fait mieux : c\'est ce qui est affiché.'
    : (t?.decision?.reasons || []).some((r) => r.startsWith('moins de'))
      ? `Faute d'assez d'essais sur le passé (${t?.summary?.propre?.runs ?? 0}), on suit l'avenir de sa sous-famille. Son propre passé et les sources ci-dessous en disent souvent plus.`
      : `Testé sur le passé (${t.summary.propre.runs} essais, sur les professions aux séries assez longues) : suivre la tendance propre était plus juste, mais sa marge d'incertitude était trop large (elle contenait le vrai chiffre à chaque fois, au lieu d'environ 8 fois sur 10). La règle fixée avant le test l'écarte, donc on suit l'avenir de la sous-famille. Son propre passé et les sources ci-dessous en disent souvent plus.`
  return `<h3 class="sub" id="professions">Professions suivies par un registre officiel</h3>
    <p class="sub-intro">Pour ces professions, on connaît l'effectif exact chaque année, car il faut être inscrit pour exercer.</p>
    ${[...f.professions].sort((a, b) => b.history.at(-1)[1] - a.history.at(-1)[1]).map((p) => professionHtml(p, { target: year, esc, highlight: state.profession, testNote: p.tested ? note : '', open: f.professions.length <= 2 })).join('')}
    ${f.professions.length > 2 ? '<p class="note">Clique sur une profession pour voir le détail.</p>' : ''}`
}

// ---- fiche d'un métier précis (ROME), chargée à la demande par grand domaine ----
const FICHES = {}
async function loadFiche(rome) {
  const letter = rome[0]
  FICHES[letter] ??= fetch(`metiers/${letter}.json`).then((r) => (r.ok ? r.json() : {})).catch(() => ({}))
  return (await FICHES[letter])[rome] || null
}
async function openMetier(rome, title, opts = {}) {
  const fiche = await loadFiche(rome)
  if (!fiche || !familyOf(fiche.sub)) return false
  select(fiche.sub, { ...opts, title, fiche, rome })
  return true
}
function render() {
  const f = BY_CODE.get(state.code)
  return state.fiche ? metierSheet(f) : sheet(f)
}
function metierSheet(f) {
  const fiche = state.fiche
  const sub = SUB_BY_CODE.get(state.sub)
  const prof = (f.professions || []).find((p) => p.slug === (state.profession || fiche.registry))
  const v = verdict(f, state.horizon)
  const trend = v.kind === 'fragile' ? { kind: 'fragile' } : { kind: v.kind, year: v.year, change: v.central / v.now - 1, lo: v.lower / v.now - 1, hi: v.upper / v.now - 1 }
  const figures = keyFigures({ fiche, prof, trend }, esc) + nowHtml(fiche.market?.now, DATA.meta.dashboard) + jobCurveHtml({ fiche, prof, family: f }, esc) + marketHtml(fiche.market?.quarters) + compareBlock(layersHtml({ fiche, prof, sub, family: f, to: v.year }, esc)) + futureHtml({ family: f, year: v.year, retireBy: LAST + 11, dashboard: DATA.meta.dashboard }, esc) + qualityHtml(fiche.quality, DATA.meta.quality, fiche.group?.label, esc) + methodHtml(fiche, DATA.meta.v7, esc)
  $('sheet').removeAttribute('aria-busy')
  $('sheet').innerHTML = `
    ${metierHtml(fiche, { code: state.rome, title: state.title, figures, esc })}
    <p><button type="button" class="ghost" id="to-family">Voir sa famille « ${esc(f.label)} »</button></p>
    <span class="sheet-actions"><button type="button" class="ghost" id="copy-link">Copier le lien</button><button type="button" class="ghost" id="print-sheet">Imprimer</button></span>
    <span class="copied" id="copied" role="status"></span>`
}

// ---- fiche métier ----
function sheet(f) {
  const v = verdict(f, state.horizon)
  const domain = DATA.domains[f.domain] || ''
  const sentence = {
    up: `Même dans le cas le moins favorable, il y aurait plus d'emplois en ${v.year} qu'aujourd'hui.`,
    down: `Même dans le cas le plus favorable, il y aurait moins d'emplois en ${v.year} qu'aujourd'hui.`,
    uncertain: `D'ici ${v.year}, le nombre d'emplois peut aussi bien monter que baisser. Tendance : ${v.lean}.`,
    fragile: `Les chiffres de cette famille sont trop instables pour dire si elle va monter ou baisser (${(v.reasons || []).join(' ; ')}). Ne te fie pas à la courbe.`,
  }[v.kind]
  const ages = f.senior_share == null ? '' : `
    <div class="fig-n"><b>${fmtShare(f.senior_share)}</b><span>ont 55 ans ou plus</span></div>
    <div class="fig-n"><b>${fmtShare(f.young_share)}</b><span>ont moins de 30 ans</span></div>`
  $('sheet').removeAttribute('aria-busy')
  $('sheet').innerHTML = `
    ${searchedNote(f)}
    <h2 id="sheet-title">${esc(f.label)}</h2>
    <div class="sheet-meta"><span class="domain">${esc(domain)}</span>
      <span class="sheet-actions"><button type="button" class="ghost" id="copy-link">Copier le lien de cette fiche</button><button type="button" class="ghost" id="print-sheet">Imprimer</button></span>
      <span class="copied" id="copied" role="status"></span></div>
    <div class="say v-${v.kind}">
      <canvas width="12" height="12" class="sage" aria-hidden="true"></canvas>
      <div><strong>${v.kind === 'fragile' ? v.title : `${v.title} d'ici ${v.year}`}</strong><p>${sentence}</p></div>
    </div>
    ${essentialsHtml({ v, level: f.exposure ? exposureLevel(f.exposure) : null, senior: f.senior_share, retireBy: LAST + 11, wages: f.wages, allMedian: DATA.meta.extras?.wages_all?.median, ai: v.kind === 'fragile' ? null : aiRange(f, v.year), trend: v.kind === 'fragile' ? null : v.central / v.now - 1, jobs: false }, esc)}
    <h3 class="sub">En chiffres</h3>
    <div class="figs">
      <div class="fig-n"><b>${fmtApprox(v.now)}</b><span>personnes exercent ce métier (${LAST})</span></div>
      <div class="fig-n"><b>${fmtApprox(v.central)}</b><span>en ${v.year} si la tendance continue (${fmtChange(v.now, v.central)})</span></div>
      <div class="fig-n"><b class="range"><span>${fmtApprox(v.lower)}</span> à <span>${fmtApprox(v.upper)}</span></b><span>zone probable en ${v.year} : 8 chances sur 10 que le vrai chiffre soit dedans</span></div>
      ${ages}
    </div>
    ${horizonPicker()}
    ${longNote(v.year)}
    ${subsBlock(f, v.year)}
    ${professionsBlock(f, v.year)}
    <div class="fig chart" id="chart"></div>
    <p class="legend"><i class="l-hist"></i>observé <i class="l-proj"></i>si la tendance continue <i class="l-band"></i>zone probable ${f.scenarios && !f.fragile?.length ? '<i class="l-ai"></i>avec l\'IA, selon sa vitesse' : ''}<span id="legend-scen"></span></p>
    ${whatIfBlock(f)}
    <h3 class="sub">Pour aller plus loin</h3>
    ${tabsBlock(f)}
    ${f.keywords.length && !f.subs ? `<details><summary>Les ${f.keywords.length} métiers regroupés ici</summary><ul class="kw">${f.keywords.map((k) => `<li>${esc(k)}</li>`).join('')}</ul></details>` : ''}
    <p class="note">La courbe prolonge la tendance des 5 dernières années, en la freinant. L'IA, les crises et les budgets n'y entrent pas : teste-les avec « Et si… ». <a href="#fiabilite">Peut-on s'y fier ?</a></p>`
  bindTabs(f)
  const sage = $('sheet').querySelector('.sage')
  drawSprite(sage.getContext('2d'), SAGE, 0, 0)
  renderScenario()
}

// ---- onglets de la fiche ----
const TABS = [
  { key: 'ia', label: 'IA', html: (f) => exposureBlock(f) + (f.measures ? `<h3>Selon les autres mesures</h3>${measuresHtml(f.measures, esc)}${agreementNote()}` : '') + postingsBlock(f) },
  { key: '2030', label: 'Postes 2030', html: (f) => (f.outlook_2030 ? outlook2030Html(f.outlook_2030, esc) : `<p>L'étude « Les métiers en 2030 » regroupe cette famille avec d'autres : pas de chiffre fiable à ce niveau.</p>`) },
  { key: 'salaire', label: 'Salaire', html: (f) => (f.wages ? wagesHtml(f.wages, DATA.meta.extras?.wages_all, esc) : `<p>Pas assez de salariés observés dans cette famille (beaucoup d'indépendants).</p>`) },
  { key: 'region', label: 'Par région', html: (f) => regionBlock(f) },
  { key: 'passerelles', label: 'Passerelles', html: (f) => pathwaysBlock(f) || '<p>Pas de passerelle documentée.</p>' },
]
function tabsBlock(f) {
  const tabs = TABS.filter((t) => t.key !== 'region' || f.regions)
  if (!tabs.some((t) => t.key === state.tab)) state.tab = tabs[0].key
  return `<div class="tabs" role="tablist" aria-label="Détails du métier">${tabs.map((t) => `<button type="button" role="tab" id="tab-${t.key}" aria-controls="panel" aria-selected="${t.key === state.tab}" tabindex="${t.key === state.tab ? 0 : -1}" data-tab="${t.key}">${t.label}</button>`).join('')}</div>
    <div class="tab-panel" id="panel" role="tabpanel" aria-labelledby="tab-${state.tab}">${tabs.find((t) => t.key === state.tab).html(f)}</div>`
}
function bindTabs(f) {
  const list = $('sheet').querySelector('.tabs')
  if (!list) return
  const buttons = [...list.querySelectorAll('[role=tab]')]
  const show = (key, focus) => {
    state.tab = key
    for (const b of buttons) {
      const on = b.dataset.tab === key
      b.setAttribute('aria-selected', on)
      b.tabIndex = on ? 0 : -1
      if (on && focus) b.focus()
    }
    const panel = $('panel')
    panel.setAttribute('aria-labelledby', `tab-${key}`)
    panel.innerHTML = TABS.find((t) => t.key === key).html(f)
    bindRegion(f)
  }
  list.addEventListener('click', (e) => {
    const b = e.target.closest('[role=tab]')
    if (b) show(b.dataset.tab)
  })
  list.addEventListener('keydown', (e) => {
    const i = buttons.findIndex((b) => b.dataset.tab === state.tab)
    const next = e.key === 'ArrowRight' ? i + 1 : e.key === 'ArrowLeft' ? i - 1 : null
    if (next == null) return
    e.preventDefault()
    show(buttons[(next + buttons.length) % buttons.length].dataset.tab, true)
  })
  bindRegion(f)
}
function agreementNote() {
  const a = DATA.meta.extras?.measures?.agreement
  if (!a) return ''
  const vals = Object.values(a)
  const lo = Math.min(...vals)
  const hi = Math.max(...vals)
  return `<p class="small">Sur l'ensemble des 86 familles, les classements des quatre mesures sont ${agreementWord(lo)} à ${agreementWord(hi)} (corrélation de rang de ${lo.toFixed(2).replace('.', ',')} à ${hi.toFixed(2).replace('.', ',')}). Sources : OIT (2025) ; Eloundou, Manning, Mishkin et Rock, <i>Science</i> (2024) ; Felten, Raj et Seamans, <i>Strategic Management Journal</i> (2021) ; Anthropic Economic Index (2026). Les trois dernières notent des métiers américains, rapprochés des métiers français par les tables officielles BLS et Insee.</p>`
}

// ---- carte des régions ----
function regionBlock(f) {
  const geo = DATA.meta.extras?.regions
  if (!geo || !f.regions) return '<p>Pas de données régionales.</p>'
  if (!f.regions[state.region]) state.region = '11'
  const name = geo.regions.find((r) => r.code === state.region)?.name || ''
  return `<div class="region-grid">
      <div class="map-box">${regionMapSvg(geo, f.regions, state.region)}
        <p class="map-legend small"><span><i class="r-lo"></i>moins présent</span><span><i class="r-mid"></i>comme ailleurs</span><span><i class="r-hi"></i>plus présent</span></p></div>
      <div class="region-panel" aria-live="polite">${regionPanelHtml(name, f.regions[state.region], esc)}</div>
    </div>
    <p class="small">Clique sur une région. Emplois : recensement 2022 (lieu de résidence). Salaires : base Tous salariés 2023 (lieu de travail). Postes à pourvoir : « Les métiers en 2030 », déclinaison régionale (2023). Métropole seulement.</p>`
}
function bindRegion(f) {
  const map = $('sheet').querySelector('.map')
  if (!map) return
  const pick = (el) => {
    const path = el.closest('[data-region]')
    if (!path) return
    state.region = path.dataset.region
    $('panel').innerHTML = regionBlock(f)
    bindRegion(f)
    $('sheet').querySelector(`[data-region="${state.region}"]`)?.focus()
  }
  map.addEventListener('click', (e) => pick(e.target))
  map.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault()
      pick(e.target)
    }
  })
}

const pct = (x) => `${Math.round(x * 100)} %`
function exposureBlock(f) {
  if (!f.exposure) return ''
  const e = f.exposure
  const level = exposureLevel(e)
  return `<div class="expo expo-${level.kind}">
    <p><strong>Exposition à l'IA générative : ${level.label.toLowerCase()}</strong></p>
    <p>${pct(e.share_exposed)} des emplois de cette famille sont dans des professions que l'Organisation internationale du travail juge exposées, dont ${pct(e.share_high)} fortement. Exposé ne veut pas dire remplacé : une partie des tâches peut être automatisée ou simplement assistée.</p>
    <p>${pct(e.public_share)} de ces emplois sont dans l'administration, l'enseignement, la santé ou l'action sociale, donc sensibles aux budgets publics.</p>
  </div>`
}
// ---- offres d'emploi (Indeed) ----
const CAT_FR = {
  Accounting: 'Comptabilité', 'Administrative Assistance': 'Assistanat administratif', 'Agriculture & Forestry': 'Agriculture et forêt',
  'Arts & Entertainment': 'Arts et spectacles', 'Banking & Finance': 'Banque et finance', 'Beauty & Wellness': 'Beauté et bien-être',
  Childcare: "Garde d'enfants", 'Cleaning & Sanitation': 'Nettoyage', Construction: 'Bâtiment', 'Customer Service': 'Service client',
  'Education & Instruction': 'Enseignement', 'Food Preparation & Service': 'Restauration', 'Human Resources': 'Ressources humaines',
  'IT Infrastructure, Operations & Support': 'Informatique : infrastructure et support', 'IT Systems & Solutions': 'Informatique : systèmes et solutions',
  'Industrial Engineering': 'Ingénierie industrielle', 'Installation & Maintenance': 'Installation et maintenance', Insurance: 'Assurance',
  Legal: 'Juridique', 'Loading & Stocking': 'Manutention et stockage', 'Logistic Support': 'Logistique', Management: 'Management',
  Marketing: 'Marketing', 'Media & Communications': 'Médias et communication', Nursing: 'Soins infirmiers', Pharmacy: 'Pharmacie',
  'Physicians & Surgeons': 'Médecins et chirurgiens', 'Production & Manufacturing': 'Production industrielle', 'Project Management': 'Gestion de projet',
  'Real Estate': 'Immobilier', Retail: 'Commerce de détail', Sales: 'Vente', 'Security & Public Safety': 'Sécurité', 'Software Development': 'Développement logiciel',
}
const catFr = (c) => CAT_FR[c] || c
const pctSigned = (v) => `${v > 0 ? '+' : v < 0 ? '−' : ''}${Math.abs(Math.round(v * 100))}\u202f%`
const MONTHS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre']
const monthFr = (m) => `${MONTHS[+m.slice(5) - 1]} ${m.slice(0, 4)}`

function postingsBlock(f) {
  const p = DATA.meta.postings
  if (!p || !f.postings?.length) return ''
  const rows = f.postings.map((c) => `<li>${esc(catFr(c.category))} : <b>${pctSigned(c.change)}</b></li>`).join('')
  return `<section class="block" aria-labelledby="offres-t">
    <h3 id="offres-t">Offres d'emploi depuis ChatGPT</h3>
    <p>Évolution des offres en ligne entre ${monthFr(p.reference)} et ${monthFr(p.last_month)} :</p>
    <ul>${rows}</ul>
    <p class="small">Toutes catégories confondues : ${pctSigned(p.market_change)}. Les offres ne sont pas l'emploi : elles reculent aussi avec les taux d'intérêt et la conjoncture. Source : Indeed Hiring Lab.</p>
  </section>`
}

function pouls() {
  const p = DATA.meta.postings
  if (!p) {
    $('pouls').hidden = true
    return
  }
  const r = p.reading
  const titles = {
    aucun: 'Pas nettement, pour l\'instant',
    signal: 'Oui, et plus vite que d\'habitude',
    inverse: 'Non, elles résistent même mieux',
  }
  $('pouls-title').textContent = titles[r.verdict]
  const g = p.group_change
  const more = g.exposed < g.less_exposed ? 'un peu plus' : 'un peu moins'
  const past = p.gaps.filter(([m, v]) => m > p.reference && m < p.gaps.at(-12)[0] && v < r.pre_low)
  const recent = r.verdict === 'aucun'
    ? `Sur les 12 derniers mois, l'écart reste dans la plage d'avant ChatGPT : selon la règle fixée à l'avance, ce n'est pas un signal net.`
    : `Sur les 12 derniers mois, l'écart sort de la plage d'avant ChatGPT ${r.verdict === 'signal' ? r.months_below : r.months_above} fois : selon la règle fixée à l'avance, c'est un signal.`
  const plain = r.verdict === 'aucun'
    ? `Cet écart reste dans les variations normales : rien ne prouve encore un effet de l'IA sur les offres.`
    : r.verdict === 'signal'
      ? `Cet écart sort des variations normales : c'est un premier signal d'un effet de l'IA.`
      : `Les métiers exposés résistent mieux que d'habitude.`
  $('pouls-lead').textContent = `Depuis la sortie de ChatGPT (${monthFr(p.reference)}), les offres d'emploi en ligne ont baissé dans presque tous les métiers (${pctSigned(p.market_change)} en moyenne), ${more} dans les métiers exposés à l'IA (${pctSigned(g.exposed)}) que dans les autres (${pctSigned(g.less_exposed)}). ${plain}`
  $('pouls-detail').textContent = [
    `Entre ${monthFr(p.reference)} et ${monthFr(p.last_month)}, les offres en ligne ont baissé de ${Math.abs(Math.round(p.market_change * 100))} % en moyenne, ${more} dans les catégories exposées à l'IA (${pctSigned(g.exposed)}) que dans les autres (${pctSigned(g.less_exposed)}).`,
    past.length ? `Entre ${monthFr(past[0][0])} et ${monthFr(past.at(-1)[0])}, l'écart est passé ${past.length} mois sous la plage habituelle, puis y est revenu.` : '',
    recent,
  ].filter(Boolean).join(' ')
  $('pouls-limits').textContent = "Limites : la plage de référence ne couvre que 2022, encore marquée par la reprise post-COVID. Les catégories d'Indeed ne recoupent qu'à peu près les familles de la Dares. Et l'IA peut changer le contenu des offres sans en changer le nombre."
  $('pouls-map').innerHTML = p.categories.map((c) => `<li>${esc(catFr(c.category))} → ${c.families.length ? c.families.map((code) => esc(BY_CODE.get(code)?.label || code)).join(', ') : `<i>non rattachée</i>`}</li>`).join('')
  const box = $('pouls-chart')
  const render = () => {
    box.innerHTML = signalSvg(p.gaps, { min: r.pre_low, max: r.pre_high }, box.clientWidth, box.clientHeight, { cutAt: '2022-12', yearStart: '-01', label: "Écart mensuel d'évolution sur un an des offres, catégories exposées contre moins exposées" })
  }
  new ResizeObserver(render).observe(box)
  render()
}

function pathwaysBlock(f) {
  if (!f.pathways?.length) return ''
  const rows = f.pathways.map((p) => {
    const g = BY_CODE.get(p.code)
    if (!g) return ''
    const v = verdict(g, state.horizon)
    const lvl = g.exposure ? exposureLevel(g.exposure) : null
    return `<li><button type="button" class="path-btn" data-code="${g.code}">
      <span class="path-name">${esc(g.label)}</span>
      <span class="path-meta"><span class="v-${v.kind}">${fmtChange(v.now, v.central)} d'ici ${v.year}</span>${lvl ? ` · IA : ${lvl.label.toLowerCase()}${p.less_exposed ? ' <em class="chip ok">moins exposé que ce métier</em>' : ''}` : ''}</span>
    </button></li>`
  }).join('')
  return `<section class="paths" aria-labelledby="paths-t">
    <h3 id="paths-t">Passerelles vers des métiers voisins</h3>
    <p class="small">Les familles vers lesquelles France Travail juge les mobilités accessibles depuis ce métier, des plus fréquentes aux moins fréquentes.</p>
    <ul>${rows}</ul>
  </section>`
}

function whatIfBlock(f) {
  if (!f.scenarios || !DEFS.length) return ''
  const groups = [...new Set(DEFS.filter((d) => f.scenarios[d.key]).map((d) => d.group))]
  return `<section class="whatif" aria-labelledby="whatif-t">
    <h3 id="whatif-t">Et si…</h3>
    <div class="scen-groups">${groups.map((g) => `<div class="scen-group"><span>${esc(g)}</span>${DEFS.filter((d) => d.group === g && f.scenarios[d.key]).map((d) => `<button type="button" class="scen-btn" data-scen="${d.key}" aria-pressed="${state.scenario === d.key}">${esc(d.title.replace(/^(IA|Crise|Budget) : /, ''))}</button>`).join('')}</div>`).join('')}</div>
    <div id="scen-out" aria-live="polite"></div>
  </section>`
}
function renderScenario() {
  const f = BY_CODE.get(state.code)
  const out = $('scen-out')
  for (const b of document.querySelectorAll('.scen-btn')) b.setAttribute('aria-pressed', b.dataset.scen === state.scenario)
  const s = state.scenario && scenarioSummary(f, state.scenario, state.horizon)
  if (out) {
    out.innerHTML = s
      ? `<p><b>${esc(DEF.get(state.scenario).title)} : ${fmtApprox(s.value)} emplois en ${s.year}</b>, soit ${fmtChange(f.history.at(-1)[1], s.value)} par rapport à aujourd'hui (et ${fmtChange(s.central, s.value)} par rapport à la tendance).</p>
         <p class="small">${esc(DEF.get(state.scenario).text)}${s.caveat ? ` ${esc(s.caveat)}` : ''}</p>`
      : `<p class="small">Choisis un scénario : il s'affiche en vert sur le graphique, à côté de la trajectoire centrale. Ce sont des hypothèses, pas des prévisions.</p>`
  }
  const legend = $('legend-scen')
  if (legend) legend.innerHTML = s ? ` <i class="l-scen"></i>scénario` : ''
  drawChart()
  draw()
}
$('sheet').addEventListener('click', (e) => {
  const path = e.target.closest('.path-btn')
  if (path) return select(path.dataset.code, { scroll: true })
  if (e.target.closest('#copy-link')) return copyLink()
  if (e.target.closest('#to-family')) {
    select(state.code, {})
    return $('sheet-title')?.focus()
  }
  if (e.target.closest('#print-sheet')) return print()
  const h = e.target.closest('[data-horizon]')
  if (h) {
    state.horizon = +h.dataset.horizon
    render()
    return $('sheet').querySelector(`[data-horizon="${state.horizon}"]`)?.focus()
  }
  const b = e.target.closest('.scen-btn')
  if (!b) return
  state.scenario = state.scenario === b.dataset.scen ? null : b.dataset.scen
  renderScenario()
  drawGuideNow()
})

// Zone couverte par les scénarios IA, année par année : affichée par défaut.
function aiBandOf(f) {
  if (f.fragile?.length) return null
  const paths = Object.entries(f.scenarios || {}).filter(([k]) => k.startsWith('ia')).map(([, s]) => new Map(s.path))
  if (!paths.length) return null
  return f.outlook.map(([y]) => [y, Math.min(...paths.map((p) => p.get(y))), Math.max(...paths.map((p) => p.get(y)))])
}

let chartObserver = null
function drawChart() {
  const box = $('chart')
  if (!box) return
  const render = () => {
    const f = BY_CODE.get(state.code)
    box.innerHTML = chartSvg(f, box.clientWidth, box.clientHeight, state.scenario ? f.scenarios?.[state.scenario]?.path : null, aiBandOf(f))
  }
  chartObserver?.disconnect()
  chartObserver = new ResizeObserver(render)
  chartObserver.observe(box)
  render()
}

function select(target, { scroll = false, title = null, fiche = null, rome = null } = {}) {
  const code = familyOf(target)
  const f = code && BY_CODE.get(code)
  if (!f) return
  state.code = code
  state.sub = SUB_BY_CODE.has(target) && (f.subs || []).length ? target : null
  state.title = title
  state.rome = fiche ? rome : null
  state.fiche = fiche
  state.profession = professionFor(title, f.professions || []) || (fiche && professionFor(fiche.label, f.professions || []))
  state.terrain = terrain((fiche && SUB_BY_CODE.get(state.sub)) || f, SCENE_W, { top: 52, bottom: SCENE_H - 12 })
  $('q').value = ''
  $('suggest').innerHTML = ''
  // changement de métier : la fiche s'efface en mosaïque et la nouvelle arrive (View Transitions)
  const swap = () => {
    render()
    draw()
  }
  if (!reduceMotion && state.shown && document.startViewTransition) document.startViewTransition(swap)
  else swap()
  state.shown = true
  for (const row of document.querySelectorAll('.reg-row')) row.setAttribute('aria-current', row.dataset.code === code)
  const hash = state.rome ? `metier-rome-${state.rome.toLowerCase()}` : `metier-${(state.sub || code).toLowerCase()}`
  if (location.hash.slice(1) !== hash) history.replaceState(null, '', `#${hash}`)
  if (scroll) $('explorer').scrollIntoView({ behavior: reduceMotion ? 'auto' : 'smooth' })
}

// ---- recherche : intitulés de métiers (ROME, chargés à la demande) puis familles ----
let TITLES = []
let titlesLoading = null
function loadTitles() {
  titlesLoading ??= fetch('search-index.json')
    .then((r) => (r.ok ? r.json() : []))
    .then((t) => {
      TITLES = t
      suggest()
    })
    .catch(() => {})
  return titlesLoading
}
function matches(q) {
  const titles = searchTitles(TITLES, q, 5).filter((t) => familyOf(t.code))
  const families = searchFamilies(FAMILIES, q, titles.length ? 3 : 6)
  return { titles, families }
}
function suggest() {
  const q = $('q').value
  if (!q.trim()) return ($('suggest').innerHTML = '')
  const { titles, families } = matches(q)
  $('suggest').innerHTML = !titles.length && !families.length
    ? `<li class="empty">Aucun métier trouvé. Essaie un mot plus court, ou parcours le registre plus bas.</li>`
    : [
        ...titles.map((t) => `<li><button type="button" data-code="${t.code}" data-rome="${t.rome || ''}" data-title="${esc(t.label)}">${esc(t.label)}<small>fiche métier</small></button></li>`),
        ...families.map((r) => `<li><button type="button" class="fam" data-code="${r.family.code}">${esc(r.family.label)}<small>famille de métiers</small></button></li>`),
      ].join('')
}
$('q').addEventListener('focus', loadTitles)
$('q').addEventListener('input', () => {
  loadTitles()
  suggest()
})
$('suggest').addEventListener('click', (e) => {
  const b = e.target.closest('button[data-code]')
  if (!b) return
  if (b.dataset.rome) openMetier(b.dataset.rome, b.dataset.title).then((ok) => ok || select(b.dataset.code, { title: b.dataset.title }))
  else select(b.dataset.code, { title: b.dataset.title || null })
})
$('search-form').addEventListener('submit', (e) => {
  e.preventDefault()
  const { titles, families } = matches($('q').value)
  const t = titles[0]
  if (t?.rome) openMetier(t.rome, t.label).then((ok) => ok || select(t.code, { title: t.label }))
  else if (t) select(t.code, { title: t.label })
  else if (families[0]) select(families[0].family.code)
})
for (const b of document.querySelectorAll('.presets button')) b.addEventListener('click', () => select(b.dataset.code))

// ---- voyage dans le temps : curseur, et défilement de la page vers le futur ----
$('year').min = FIRST
$('year').max = END
$('sign-end').textContent = END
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
  const rows = FAMILIES.filter((f) => !domain || f.domain === domain).map((f) => ({ f, v: verdict(f, REG_YEAR) }))
  const change = (r) => r.v.central / r.v.now - 1
  if (order === 'up') rows.sort((a, b) => change(b) - change(a))
  if (order === 'down') rows.sort((a, b) => change(a) - change(b))
  if (order === 'name') rows.sort((a, b) => a.f.label.localeCompare(b.f.label, 'fr'))
  if (order === 'ai') rows.sort((a, b) => (b.f.exposure?.index ?? 0) - (a.f.exposure?.index ?? 0))
  const max = Math.max(...FAMILIES.map((f) => Math.abs(verdict(f, REG_YEAR).central / verdict(f, REG_YEAR).now - 1)))
  $('reg-list').innerHTML = rows.map(({ f, v }) => {
    const c = change({ v })
    const w = (Math.abs(c) / max) * 50
    return `<li><button type="button" class="reg-row" data-code="${f.code}" aria-current="${f.code === state.code}">
      <span class="reg-name">${esc(f.label)}${f.exposure && exposureLevel(f.exposure).kind === 'high' ? ' <em class="chip">IA : forte exposition</em>' : ''}</span>
      <span class="reg-now">${fmtInt(v.now)}</span>
      <span class="reg-bar"><i class="v-${v.kind}" style="${c >= 0 ? 'left:50%' : `left:${50 - w}%`};width:${w}%"></i></span>
      <span class="reg-chg v-${v.kind}">${fmtChange(v.now, v.central)}</span>
    </button></li>`
  }).join('')
  $('reg-count').textContent = `${rows.length} famille${rows.length > 1 ? 's' : ''} de métiers`
}

function registrySummary() {
  const kinds = { up: 0, down: 0, uncertain: 0, fragile: 0 }
  for (const f of FAMILIES) kinds[verdict(f, REG_YEAR).kind]++
  const n = FAMILIES.length
  const plural = (k, one, many) => `<b>${k}</b> ${k > 1 ? many : one}`
  $('reg-summary').innerHTML = `D'ici ${REG_YEAR} : ${plural(kinds.up, 'hausse probable', 'hausses probables')}, ${plural(kinds.down, 'baisse probable', 'baisses probables')}. Pour les ${kinds.uncertain} autres, le passé ne permet pas de trancher, et le site préfère le dire plutôt que d'inventer.${kinds.fragile ? ` ${kinds.fragile} familles, en gris, ont des chiffres trop fragiles (petits effectifs ou sauts d'une année sur l'autre).` : ''} Attention : ces tendances n'intègrent pas l'IA ; chaque fiche montre ce qu'elle pourrait changer.`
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

// ---- les tests sur le passé ----
const pct1 = (x) => `${(x * 100).toLocaleString('fr-FR', { maximumFractionDigits: 1 })} %`
const num1 = (x) => x.toLocaleString('fr-FR', { maximumFractionDigits: 1 })

// Tous les tests, dans un format commun, avec des noms qui parlent.
function allTests() {
  const [past5, recent5, broad] = DATA.validation
  const span = (t) => (t.runs === 1 ? t.periods[0].replace('→', ' → ') : `${t.runs} périodes, de ${t.periods[0].split('→')[0]} à ${t.periods.at(-1).split('→')[1]}`)
  const tests = [
    { ...past5, kind: 'fiab', title: 'Prévoir 5 ans à l\'avance', when: span(past5) },
  ]
  for (const h of ['10', '15']) {
    const v = DATA.meta.long_horizon?.[h]?.principale
    if (v) tests.push({ kind: 'fiab', title: `Prévoir ${h} ans à l'avance`, when: `${v.runs} périodes, années 1990 à 2010`, decisive: true, naive_error: v.naive_error, model_error: v.model_error, wins: v.wins, runs: v.runs, coverage: v.coverage, verdict: v.show_number ? 'GO' : 'NO-GO', rank: v.mean_rank })
  }
  tests.push({ ...recent5, kind: 'fiab', title: 'Prévoir 5 ans à l\'avance, période récente', when: `${span(recent5)}, avec le COVID` })
  const v3 = DATA.meta.v3
  if (v3) {
    const old = v3.summary.actuel
    const neu = v3.summary.combinaison
    tests.push({
      kind: 'amelioration',
      title: 'Moyenne de trois méthodes simples',
      when: `${neu.runs} périodes, années 1990 à 2024 · novembre 2026`,
      decisive: true,
      verdict: v3.decision.chosen === 'combinaison' ? 'GO' : 'NO-GO',
      labels: ['Une seule méthode', 'Moyenne de trois méthodes'],
      naive_error: old.error,
      model_error: neu.error,
      coverage: neu.coverage,
      note: `Taille de l'erreur : plus la barre est courte, mieux c'est. Le gain est modeste (environ 2 %), un peu plus net à 5 ans, nul à 15 ans. Vrai chiffre dans la zone probable : ${pct1(neu.coverage)} des fois.`,
    })
  }
  const v2 = DATA.meta.v2
  if (v2) {
    const old = v2.summary.actuel
    const neu = v2.summary['zone-par-metier']
    tests.push({
      kind: 'amelioration',
      title: 'Nouvelle zone probable, propre à chaque métier',
      when: `${neu.runs} périodes, années 2000 à 2010 · novembre 2026`,
      decisive: true,
      verdict: v2.decision.chosen === 'zone-par-metier' ? 'GO' : 'NO-GO',
      labels: ['Ancienne zone, la même pour tous', 'Nouvelle zone, par métier'],
      naive_error: old.score,
      model_error: neu.score,
      coverage: neu.coverage,
      note: `Score de la zone probable : plus il est bas, mieux elle est à la fois étroite et juste. Vrai chiffre dedans : ${pct1(neu.coverage)} des fois (objectif : environ 80 %). Contrepartie : le site tranche encore moins souvent, car les métiers instables, qui donnaient les verdicts, ont maintenant une zone plus large.`,
    })
  }
  const v4 = DATA.meta.v4
  if (v4) {
    const old = v4.summary.actuel
    const neu = v4.summary.canal
    tests.push({
      kind: 'amelioration',
      title: 'Corriger avec la vague informatique',
      when: `${neu.runs} périodes · novembre 2026`,
      decisive: true,
      verdict: v4.decision.chosen === 'canal' ? 'GO' : 'NO-GO',
      labels: ['Sans correction', 'Avec correction'],
      naive_error: old.error,
      model_error: neu.error,
      coverage: neu.coverage,
      note: "Les métiers routiniers ont bien reculé pendant la vague informatique, mais la tendance des dernières années le capte déjà : ajouter une correction fait moins bien. Rejetée. Le rythme mesuré sert en revanche au scénario « IA comme les vagues passées ».",
    })
  }
  const v5 = DATA.meta.v5
  if (v5) {
    const split = v5.summary.actuel
    const own = v5.summary.propre
    const fixed = v5.summary['b+zone']
    tests.push({
      kind: 'amelioration',
      title: 'Sous-familles : suivre leur propre tendance',
      when: `${own.runs} périodes, 2016 à 2024 · novembre 2026`,
      decisive: true,
      verdict: v5.decision.chosen === 'propre' ? 'GO' : 'NO-GO',
      labels: ['Avenir de la famille × poids actuel', 'Tendance propre'],
      naive_error: split.error,
      model_error: own.error,
      coverage: own.coverage,
      note: "Pour une sous-famille (ex. « juristes et avocats »), prolonger sa propre tendance n'a pas fait mieux que partir de l'avenir de sa famille et de son poids actuel dedans. Seulement 4 essais : ces séries fines commencent en 2004.",
    })
    tests.push({
      kind: 'amelioration',
      title: 'Sous-familles : zone probable élargie',
      when: `${fixed.runs} périodes, 2016 à 2024 · novembre 2026`,
      decisive: true,
      verdict: v5.decision_b.chosen === 'b+zone' ? 'GO' : 'NO-GO',
      labels: ['Zone de la famille', 'Zone qui tient compte du poids qui bouge'],
      naive_error: split.score,
      model_error: fixed.score,
      coverage: fixed.coverage,
      note: `Score de la zone probable : plus il est bas, mieux c'est. La zone de départ ne contenait le vrai chiffre que ${pct1(split.coverage)} des fois, trop peu ; la nouvelle : ${pct1(fixed.coverage)} (objectif : environ 80 %).`,
    })
  }
  tests.push({ ...broad, kind: 'indicatif', title: 'Contrôle complémentaire', when: span(broad), decisive: false })
  return tests
}

function testVerdict(t) {
  if (!t.decisive) return { cls: 'info', text: `Indicatif : notre méthode a été plus juste ${t.wins} fois sur ${t.runs}.` }
  if (t.kind === 'amelioration') return t.verdict === 'GO' ? { cls: 'go', text: 'Adoptée' } : { cls: 'nogo', text: 'Rejetée : la méthode actuelle reste en place.' }
  if (t.verdict === 'GO') return { cls: 'go', text: 'Réussi' }
  const close = t.model_error < t.naive_error && t.coverage >= 0.65
  return {
    cls: 'nogo',
    text: close
      ? `Raté de justesse : la prévision était plus juste que le pari, mais le vrai chiffre n'est tombé dans la zone probable que ${pct1(t.coverage)} des fois, il fallait au moins 70 %.`
      : 'Raté',
  }
}

function score() {
  const tests = allTests()
  const fiab = tests.filter((t) => t.kind === 'fiab')
  const ok = fiab.filter((t) => t.verdict === 'GO').length
  const imp = tests.filter((t) => t.kind === 'amelioration')
  const adopted = imp.filter((t) => t.verdict === 'GO').length
  $('score-summary').textContent = `Fiabilité : ${fiab.length} tests, ${ok} réussis, ${fiab.length - ok} raté${fiab.length - ok > 1 ? 's' : ''} de justesse. Un test est réussi si la méthode fait mieux que le pari « tout reste comme aujourd'hui », classe les métiers mieux que le hasard, et si sa zone probable contient le vrai chiffre entre 7 et 9 fois sur 10. Améliorations essayées : ${imp.length}, dont ${adopted} adoptées et ${imp.length - adopted} rejetée${imp.length - adopted > 1 ? 's' : ''}.`
  $('score-cards').innerHTML = tests.map((t) => {
    const max = Math.max(t.naive_error, t.model_error)
    const v = testVerdict(t)
    return `<article class="card ${v.cls}">
      <h3>${esc(t.title)}</h3>
      <p class="meta">${{ fiab: 'Test de fiabilité', amelioration: 'Amélioration essayée', indicatif: 'Contrôle indicatif' }[t.kind]} · ${esc(t.when)}</p>
      <div class="duel">
        <span>${t.labels?.[0] ?? "Pari « tout reste comme aujourd'hui »"}</span><span class="bar"><i style="width:${(t.naive_error / max) * 100}%"></i></span><b>${t.labels ? t.naive_error.toLocaleString('fr-FR', { maximumFractionDigits: 3 }) : num1(t.naive_error)}</b>
        <span>${t.labels?.[1] ?? 'Notre méthode'}</span><span class="bar"><i class="ours" style="width:${(t.model_error / max) * 100}%"></i></span><b>${t.labels ? t.model_error.toLocaleString('fr-FR', { maximumFractionDigits: 3 }) : num1(t.model_error)}</b>
      </div>
      <p class="small">${t.note ?? `Taille de l'erreur : plus la barre est courte, mieux c'est. Notre méthode a été plus juste ${t.wins} fois sur ${t.runs}.${t.coverage != null ? ` Vrai chiffre dans la zone probable : ${pct1(t.coverage)} des fois (objectif : environ 80 %).` : ''}`}</p>
      <p class="verdict">${v.text}</p>
    </article>`
  }).join('')
}

// ---- méthode des scénarios ----
function scenarioMethod() {
  const m = DATA.meta.scenarios
  if (!m) return
  const f2 = (x) => x.toLocaleString('fr-FR', { maximumFractionDigits: 2 })
  $('scen-defs').innerHTML = DEFS.map((d) => `<li><b>${esc(d.title)}.</b> ${esc(d.text)}</li>`).join('')
  $('scen-ai').textContent = `Pour chaque famille, on mesure la part de ses emplois dans des professions que l'OIT juge exposées à l'IA générative (niveaux 1 à 4 de son indice 2025), via les tables officielles de l'Insee et de la Dares. Calibrage, fixé avant le calcul : l'OCDE a observé un écart de croissance de ${f2(m.ai.oecd_annual_gap * 100)} point par an entre métiers très et peu exposés à l'automatisation (2012-2019) ; ici, l'écart d'exposition entre le quart le plus et le quart le moins exposé de l'emploi vaut ${f2(m.ai.quartile_gap)}, d'où un effet de ${f2(m.ai.beta * 100)} % par an et par point d'exposition. Contrôle : entre 2004 et 2019, la corrélation de rang entre exposition et croissance des familles vaut ${m.ai.check_rank_2004_2019 == null ? 'non calculable' : f2(m.ai.check_rank_2004_2019)}${m.ai.check_rank_2004_2019 > 0 ? " : jusqu'ici, les métiers aujourd'hui exposés à l'IA ont plutôt plus progressé que les autres. Aucun recul lié à cette exposition n'est encore visible dans les données françaises : le scénario IA reste une hypothèse." : m.ai.check_rank_2004_2019 < 0 ? ' : les métiers exposés ont déjà moins progressé que les autres.' : '.'}`
  $('scen-crises').textContent = `Lors de la récession de 1993, ${m.crises.net_1993} familles sur ${m.crises.families} se sont écartées de leur tendance au-delà de leur bruit habituel ; ${m.crises.net_2008} lors de la crise de 2008. Les deux crises n'ont pas touché les mêmes métiers : le site les présente séparément.`
}

// ---- premiers signaux de l'IA ----
let sigObserver = null
function earlySignal() {
  const e = DATA.meta.scenarios?.early_signal
  if (!e) {
    $('signaux').hidden = true
    return
  }
  const p = (v) => `${v > 0 ? '+' : v < 0 ? '−' : ''}${Math.abs(v * 100).toLocaleString('fr-FR', { maximumFractionDigits: 1 })}\u202f%`
  const titles = {
    'pas de signal': 'Pas de recul visible en France, pour l\'instant',
    signal: 'Oui, les jeunes y reculent déjà',
    'signal inverse': 'Non, ils y progressent même plus vite',
  }
  $('sig-title').textContent = titles[e.verdict]
  $('sig-lead').textContent = e.verdict === 'pas de signal'
    ? `Les 15-24 ans n'ont pas perdu de place dans les métiers exposés à l'IA, au-delà des variations habituelles. Aux États-Unis, une étude de Stanford mesure déjà un recul chez les jeunes : s'il existe en France, il est encore trop faible pour être vu ici.`
    : e.verdict === 'signal'
      ? `Les 15-24 ans perdent de la place dans les métiers exposés à l'IA, plus que d'habitude.`
      : `Les 15-24 ans gagnent de la place dans les métiers exposés à l'IA, plus que d'habitude.`
  $('sig-detail').textContent = `En 2025, l'écart moyen est de ${p(e.post_mean)}, dans la plage habituelle d'avant ChatGPT (de ${p(e.pre_min)} à ${p(e.pre_max)}). Environ ${fmtInt(Math.round(e.young_exposed_2025 / 1000) * 1000)} jeunes de 15 à 24 ans travaillent dans ces métiers exposés.`
  $('sig-power').textContent = `Limite importante : les données trimestrielles bougent beaucoup, et 2021 porte encore la trace du COVID. Ce test ne verrait qu'un recul de plus de ${Math.abs(Math.round(e.pre_min * 100))} % environ. Aux États-Unis, Stanford mesure un recul relatif de 13 % (2025), puis 19 % (2026), chez les 22-25 ans, sur des données de paie bien plus fines. Un recul de 13 % serait à peine visible ici, un recul de 19 % le serait : l'absence de signal exclut un effet aussi fort qu'aux États-Unis aujourd'hui, mais pas un effet modéré.`
  const box = $('sig-chart')
  const render = () => {
    box.innerHTML = signalSvg(e.series, { min: e.pre_min, max: e.pre_max }, box.clientWidth, box.clientHeight)
  }
  sigObserver = new ResizeObserver(render)
  sigObserver.observe(box)
  render()
}

// ---- sources, éditions et vérification automatique ----
function sourcesList() {
  const list = DATA.meta.sources
  if (!list?.length) return
  const day = (d) => new Date(d).toLocaleDateString('fr-FR', { day: 'numeric', month: 'long', year: 'numeric' })
  const checked = list.map((s) => s.checked).filter(Boolean).sort().at(-1)
  $('auto-update').textContent = `Le site se met à jour seul chaque lundi : il cherche les nouvelles éditions de chaque source, recalcule tout et ne publie que si les contrôles passent. Dernière vérification : ${checked ? day(checked) : 'inconnue'}.`
  $('sources-list').innerHTML = list.map((s) => {
    const name = s.url ? `<a href="${esc(s.url)}">${esc(s.name)}</a>` : esc(s.name)
    const edition = s.edition ? `, édition ${s.edition}` : ''
    const manual = s.status === 'copie conservée' ? ' (site du producteur fermé aux robots : copie archivée)' : ''
    return `<li>${esc(s.producer)}, ${name}${edition}. ${esc(s.licence)}.${manual}</li>`
  }).join('') + `<li>OCDE, « What happened to jobs at high risk of automation? » (2021) ; Sénat, bilan de la RGPP (2012) ; Brynjolfsson et al., Stanford (2025-2026).</li>`
}

// ---- démarrage ----
function fromHash() {
  const m = location.hash.match(/^#metier-([a-z0-9]{3}(?:[0-9]{2})?)$/)
  return m && familyOf(m[1].toUpperCase()) ? m[1].toUpperCase() : null
}
const romeFromHash = () => location.hash.match(/^#metier-rome-([a-z][0-9]{4})$/)?.[1].toUpperCase() ?? null
addEventListener('hashchange', () => {
  const rome = romeFromHash()
  if (rome && rome !== state.rome) return openMetier(rome, null, { scroll: true })
  const code = fromHash()
  if (code && (state.rome || code !== (state.sub || state.code))) select(code, { scroll: true })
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
sourcesList()
$('generated').textContent = new Date(DATA.meta.generated).toLocaleDateString('fr-FR', { day: 'numeric', month: 'long', year: 'numeric' })
$('fingerprints').innerHTML = Object.entries(DATA.meta.fingerprints).map(([n, h]) => `<li><code>${esc(n)}</code> <code>${h}</code></li>`).join('')
mountVoie($('voie-app'), {
  load: () => fetch('orientation.json').then((r) => r.json()),
  trend: (job) => {
    const code = familyOf(job.sub || '')
    if (!code) return null
    const v = verdict(BY_CODE.get(code), REG_YEAR)
    return v.kind === 'fragile' ? null : v.central / v.now - 1
  },
})
$('dash').innerHTML = dashboardHtml(DATA.meta.dashboard, { 'ia-rythme': 'IA au rythme actuel', 'ia-chomage': 'Rupture IA (chômage de masse)' }, esc)
const romeAtStart = romeFromHash()
select(fromHash() || state.code)
if (romeAtStart) openMetier(romeAtStart, null)
registry()
registrySummary()
score()
scenarioMethod()
earlySignal()
pouls()

// ---- le guide : l'explorateur traverse un monde par rubrique, au fil de la lecture ----
const guide = { canvas: $('guide-canvas'), p: 0, frame: 0, lastY: scrollY, segs: [] }
const gctx = guide.canvas.getContext('2d')
function measureGuide() {
  // pixels carrés : la hauteur fixe l'échelle, la largeur suit l'écran
  const c = guide.canvas
  const scale = Math.max(1, Math.round(c.clientHeight / 26))
  const w = Math.max(80, Math.round(c.clientWidth / scale))
  if (c.width !== w) c.width = w
  const max = Math.max(1, document.documentElement.scrollHeight - innerHeight)
  const ids = ['explorer', 'registre', 'ia-aujourdhui', 'fiabilite']
  guide.segs = segments(ids.map((id) => ({ id, top: $(id).getBoundingClientRect().top + scrollY - innerHeight * 0.3 })), max)
  guide.max = max
}
function companion() {
  const group = DEF.get(state.scenario)?.group
  return group === 'Crise' ? 'pluie' : state.scenario?.startsWith('ia') ? 'robot' : null
}
function drawGuideNow() {
  drawGuide(gctx, { p: guide.p, frame: guide.frame, companion: companion(), night: colors.night, segs: guide.segs })
  $('to-top').classList.toggle('on', scrollY > innerHeight)
}
let guideTick = false
addEventListener('scroll', () => {
  if (guideTick) return
  guideTick = true
  requestAnimationFrame(() => {
    guideTick = false
    guide.p = scrollY / guide.max
    // un pas toutes les 24 px défilés ; immobile si l'utilisateur a demandé moins d'animations
    if (!reduceMotion) guide.frame = Math.floor(scrollY / 24)
    drawGuideNow()
  })
}, { passive: true })
addEventListener('resize', () => {
  measureGuide()
  drawGuideNow()
})
new ResizeObserver(() => {
  measureGuide()
  drawGuideNow()
}).observe(document.body)
guide.canvas.addEventListener('click', (e) => {
  const r = guide.canvas.getBoundingClientRect()
  scrollTo({ top: ((e.clientX - r.left) / r.width) * guide.max, behavior: reduceMotion ? 'auto' : 'smooth' })
})
$('to-top').addEventListener('click', () => {
  scrollTo({ top: 0, behavior: reduceMotion ? 'auto' : 'smooth' })
  $('q').focus({ preventScroll: true })
})
measureGuide()
guide.p = scrollY / guide.max
drawGuideNow()

// ---- l'intro : un film piloté par le défilement ----
$('press-list').innerHTML = pressHtml(esc)
const film = { sec: $('intro'), stage: $('stage'), canvas: $('intro-canvas'), caps: [...document.querySelectorAll('.cap')], pressItems: [...document.querySelectorAll('#press-list li')] }
if (reduceMotion) film.pressItems.forEach((li) => li.classList.add('on'))
film.ctx = film.canvas.getContext('2d')
{
  const facts = introFacts(FAMILIES)
  const millions = (n) => (n / 1e6).toLocaleString('fr-FR', { maximumFractionDigits: 1 })
  $('cap-start-t').textContent = `En ${facts.first}, ${millions(facts.total0)} millions de personnes ont un emploi en France.`
  const r = facts.riser
  const f = facts.faller
  $('cap-past-p').textContent = `En ${facts.last}, elles sont ${millions(facts.total1)} millions. ${r.label} : ×${r.ratio.toLocaleString('fr-FR', { maximumFractionDigits: 1 })}. ${f.label} : ${Math.round((f.ratio - 1) * 100)} %.`.replace(/(-|−)(\d+) %/, '−$2\u202f%')
}
function filmProgress() {
  const span = film.sec.offsetHeight - innerHeight
  return span > 0 ? Math.max(0, Math.min(1, (scrollY - film.sec.offsetTop) / span)) : 0.6
}
function measureFilm() {
  const scale = Math.max(3, Math.round(film.stage.clientHeight / 190))
  film.canvas.width = Math.max(120, Math.round(film.stage.clientWidth / scale))
  film.canvas.height = Math.max(90, Math.round(film.stage.clientHeight / scale))
}
function drawFilm() {
  const p = reduceMotion ? 0.3 : filmProgress()
  const frame = reduceMotion ? 0 : Math.floor(scrollY / 18)
  const at = drawIntro(film.ctx, { p, frame, night: colors.night })
  $('film-year').textContent = Math.round(yearAt(p, FIRST, LAST, END))
  $('film-year').parentElement.classList.toggle('future', p > NOW_TO)
  if (!reduceMotion) {
    for (const [i, c] of CHAPTERS.entries()) {
      const o = chapterOpacity(c, p)
      const el = film.caps[i]
      el.style.opacity = o
      el.style.transform = `translateY(${Math.round((1 - o) * 18)}px)`
      el.style.visibility = o > 0 ? 'visible' : 'hidden'
      if (c.id === 'press') {
        film.stage.classList.toggle('in-press', o > 0.1)
        const shown = pressStep(chapterProgress(c, p), film.pressItems.length)
        film.pressItems.forEach((li, k) => li.classList.toggle('on', k < shown))
      }
    }
    const iris = irisAt(p)
    film.stage.style.setProperty('--iris', `${Math.round(iris * 150)}%`)
    film.stage.style.setProperty('--hx', `${((at.heroX / film.canvas.width) * 100).toFixed(1)}%`)
    film.stage.style.setProperty('--hy', `${((at.heroY / film.canvas.height) * 100).toFixed(1)}%`)
    $('scroll-cue').style.opacity = p < 0.03 ? 1 : 0
  }
}
let filmTick = false
addEventListener('scroll', () => {
  if (filmTick || reduceMotion) return
  const r = film.sec.getBoundingClientRect()
  if (r.bottom < 0 || r.top > innerHeight) return
  filmTick = true
  requestAnimationFrame(() => {
    filmTick = false
    drawFilm()
  })
}, { passive: true })
new ResizeObserver(() => {
  measureFilm()
  drawFilm()
}).observe(film.stage)
document.documentElement.classList.toggle('still', reduceMotion)
measureFilm()
drawFilm()

