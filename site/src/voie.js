// Interface du parcours « Trouver ma voie » : situations → priorités → maison et métiers →
// cartes facultatives. Tout reste en mémoire dans la page : rien n'est envoyé ni enregistré.
import { SITUATIONS, PRIORITIES } from './voie-questions.js'
import { HOUSES, houseOf, profileOf, rankJobs } from './voie-score.js'

const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c])

// Ordre des réponses mélangé mais fixe pour chaque question (pas de « bonne place »).
const ORDER = SITUATIONS.map((_, i) => ['R', 'I', 'A', 'S', 'E', 'C'].sort((a, b) => ((a.charCodeAt(0) * (i + 3)) % 7) - ((b.charCodeAt(0) * (i + 3)) % 7)))

export function mountVoie(root, { load, trend }) {
  const st = { screen: 'start', i: 0, picks: [], priorities: {}, cards: {}, card: 0, data: null }
  const go = (screen) => { st.screen = screen; render(); root.querySelector('h3, button')?.focus({ preventScroll: true }) }
  const data = async () => (st.data ??= await load())

  function render() {
    root.innerHTML = ({ start, situation, priorities, result, cards })[st.screen]()
  }
  const bar = (n, total) => `<div class="v-progress" role="progressbar" aria-valuemin="0" aria-valuemax="${total}" aria-valuenow="${n}"><i style="width:${(100 * n) / total}%"></i></div>`

  function start() {
    return `<div class="v-card v-start"><h3>Trouve ta voie</h3>
      <p>10 petites situations, 5 questions sur ce qui compte pour toi, et tu découvres ton profil et des métiers à explorer.</p>
      <p class="note">3 minutes. Rien n'est enregistré.</p>
      <button type="button" data-act="begin">Commencer</button></div>`
  }
  function situation() {
    const s = SITUATIONS[st.i]
    return `${bar(st.i, SITUATIONS.length)}<div class="v-card"><p class="v-step">Situation ${st.i + 1} sur ${SITUATIONS.length}</p><h3>${esc(s.q)}</h3>
      <div class="v-options">${ORDER[st.i].map((t, k) => `<button type="button" data-pick="${t}"><kbd>${k + 1}</kbd>${esc(s.a[t])}</button>`).join('')}</div>
      ${st.i ? '<button type="button" class="ghost" data-act="back">← Retour</button>' : ''}</div>`
  }
  function priorities() {
    return `<div class="v-card"><h3>Ce qui compte pour toi</h3>${PRIORITIES.map((p) => `<fieldset class="v-prio"><legend>${esc(p.q)}</legend>${p.options.map(([v, l]) => `<label><input type="radio" name="${p.key}" value="${v}" ${String(st.priorities[p.key] ?? (p.key === 'studies' ? 'any' : 0)) === String(v) ? 'checked' : ''}> ${esc(l)}</label>`).join('')}</fieldset>`).join('')}
      <button type="button" data-act="results">Voir mes résultats</button></div>`
  }
  function ranking() {
    return rankJobs(st.data, { profile: profileOf(st.picks), cards: st.cards, priorities: st.priorities, trend })
  }
  function result() {
    const house = houseOf(profileOf(st.picks))
    const jobs = ranking().slice(0, 10)
    const name = house.map((t) => HOUSES[t].name).join(' · ')
    return `<div class="v-card v-result"><p class="v-step">Ton profil</p><h3 class="v-house">${esc(name)}</h3>
      <p>${house.map((t) => esc(HOUSES[t].text)).join(' ')}</p>
      <h4>10 métiers à explorer</h4>
      <ol class="v-jobs">${jobs.map((j) => `<li><a href="#metier-rome-${j.code.toLowerCase()}">${esc(j.label)}</a>${j.reasons.length ? `<span>${j.reasons.map(esc).join(' · ')}</span>` : ''}</li>`).join('')}</ol>
      <p class="note">Ce sont des pistes, pas un verdict : ce site est un projet indépendant, pas un service officiel d'orientation. Pour aller plus loin, parles-en au psychologue de l'Éducation nationale de ton établissement ou dans un CIO.</p>
      <div class="v-actions"><button type="button" data-act="cards">Affiner avec 30 cartes « J'aime… »</button><button type="button" class="ghost" data-act="restart">Recommencer</button></div></div>`
  }
  function cards() {
    const list = st.data.interests
    if (st.card >= list.length) return result()
    const [, label] = list[st.card]
    return `${bar(st.card, list.length)}<div class="v-card v-swipe" tabindex="-1"><p class="v-step">Carte ${st.card + 1} sur ${list.length}</p><h3 class="v-statement">${esc(label)}</h3>
      <div class="v-swipe-btns"><button type="button" data-card="-1" aria-label="Pas du tout (flèche gauche)">✗ Pas du tout</button><button type="button" data-card="0" aria-label="Bof (flèche bas)">~ Bof</button><button type="button" data-card="1" aria-label="Oui (flèche droite)">✓ Oui !</button></div>
      <p class="note">Sur téléphone : glisse à droite ou à gauche. Au clavier : flèches.</p>
      <button type="button" class="ghost" data-act="results">Voir les résultats maintenant</button></div>`
  }

  const answerCard = (v) => { st.cards[st.data.interests[st.card][0]] = v; st.card += 1; go(st.card >= st.data.interests.length ? 'result' : 'cards') }

  root.addEventListener('click', async (e) => {
    const b = e.target.closest('button')
    if (!b) return
    if (b.dataset.pick) { st.picks[st.i] = b.dataset.pick; st.i += 1; return go(st.i >= SITUATIONS.length ? 'priorities' : 'situation') }
    if (b.dataset.card) return answerCard(Number(b.dataset.card))
    const act = b.dataset.act
    if (act === 'begin') { await data(); return go('situation') }
    if (act === 'back') { st.i -= 1; st.picks.length = st.i; return go('situation') }
    if (act === 'results') {
      for (const p of PRIORITIES) {
        const v = root.querySelector(`input[name="${p.key}"]:checked`)?.value
        if (v != null) st.priorities[p.key] = p.key === 'studies' ? v : Number(v)
      }
      return go('result')
    }
    if (act === 'cards') { st.card = 0; return go('cards') }
    if (act === 'restart') { Object.assign(st, { i: 0, picks: [], priorities: {}, cards: {}, card: 0 }); return go('start') }
  })
  root.addEventListener('keydown', (e) => {
    if (st.screen === 'situation' && /^[1-6]$/.test(e.key)) root.querySelectorAll('[data-pick]')[Number(e.key) - 1]?.click()
    if (st.screen === 'cards') {
      const v = { ArrowLeft: -1, ArrowDown: 0, ArrowRight: 1 }[e.key]
      if (v !== undefined) { e.preventDefault(); answerCard(v) }
    }
  })
  let x0 = null
  root.addEventListener('touchstart', (e) => { if (st.screen === 'cards') x0 = e.touches[0].clientX }, { passive: true })
  root.addEventListener('touchend', (e) => {
    if (x0 == null) return
    const dx = e.changedTouches[0].clientX - x0
    x0 = null
    if (Math.abs(dx) > 60) answerCard(dx > 0 ? 1 : -1)
  })
  render()
}
