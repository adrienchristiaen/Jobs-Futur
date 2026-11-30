// « Trouver ma voie » : du choix de situations à une liste de métiers, avec le pourquoi.
// Fonctions pures, testées sur des profils types. Aucune donnée ne quitte le navigateur.
export const TYPES = ['R', 'I', 'A', 'S', 'E', 'C']
export const HOUSES = {
  R: { name: 'Bâtisseur', text: 'Tu aimes le concret : faire, réparer, construire, bouger.' },
  I: { name: 'Chercheur', text: 'Tu veux comprendre comment ça marche, analyser, résoudre.' },
  A: { name: 'Créatif', text: 'Tu as besoin d\'imaginer, de créer, de t\'exprimer.' },
  S: { name: 'Aidant', text: 'Tu te sens utile en aidant, soignant, transmettant.' },
  E: { name: 'Meneur', text: 'Tu aimes convaincre, décider, lancer des projets.' },
  C: { name: 'Organisateur', text: 'Tu aimes l\'ordre, la précision, les choses bien tenues.' },
}

export function profileOf(picks) {
  const p = Object.fromEntries(TYPES.map((t) => [t, 0]))
  for (const t of picks) if (t in p) p[t] += 1
  return p
}

export function houseOf(profile) {
  const sorted = TYPES.slice().sort((a, b) => profile[b] - profile[a])
  const [first, second] = sorted
  return profile[second] > 0 && profile[second] >= 0.6 * profile[first] ? [first, second] : [first]
}

const clip = (x) => Math.max(-1, Math.min(1, x))
const median = (xs) => { const s = xs.filter((x) => x != null).sort((a, b) => a - b); return s.length ? s[s.length >> 1] : null }
const pct = (x) => `${Math.round(x * 100)} %`

// options : { profile, cards: {idIntérêt: 1 | -1}, priorities: {studies: 'short'|'long', salary, stable, weekends, future: 0..2}, trend: (job) => variation }
export function rankJobs(data, { profile, cards = {}, priorities = {}, trend } = {}) {
  const col = Object.fromEntries(data.columns.map((c, i) => [c, i]))
  const interestLabel = new Map(data.interests)
  const jobs = data.jobs.map((r) => Object.fromEntries(data.columns.map((c) => [c, r[col[c]]])))
  const top = Math.max(1, ...Object.values(profile))
  const norm = Math.sqrt(Object.values(profile).reduce((a, v) => a + v * v, 0)) || 1
  const ref = { salary: median(jobs.map((j) => j.salary)), cdi: median(jobs.map((j) => j.cdi)), saturday: median(jobs.map((j) => j.saturday)) }
  const scored = jobs.filter((j) => j.riasec).map((j) => {
    const reasons = []
    // Proximité (cosinus) entre le profil et le métier (type majeur 2, mineur 1).
    const fit = (2 * profile[j.riasec] + (j.riasec2 ? profile[j.riasec2] : 0)) / ((j.riasec2 ? Math.sqrt(5) : 2) * norm)
    if (profile[j.riasec] >= 0.6 * top) reasons.push(`Profil ${HOUSES[j.riasec].name}`)
    let score = 3 * fit
    const liked = j.interests.filter((i) => cards[i] === 1)
    const disliked = j.interests.filter((i) => cards[i] === -1)
    if (j.interests.length && (liked.length || disliked.length)) {
      score += 1.5 * clip((liked.length - disliked.length) / Math.min(2, j.interests.length))
      for (const i of liked.slice(0, 2)) reasons.push(interestLabel.get(i).replace(/^J'aime |^Je suis |^Je souhaite |^J'ai /, '').replace(/^./, (c) => c.toUpperCase()))
    }
    const add = (w, x, why) => { if (!w || x == null) return; score += 0.6 * w * clip(x); if (x > 0.15 && why) reasons.push(why) }
    if (priorities.studies === 'short') add(1, j.cadre ? -1 : 0.3, null)
    if (priorities.studies === 'long') add(1, j.cadre ? 0.5 : -0.3, null)
    add(priorities.salary, j.salary != null && ref.salary ? (j.salary - ref.salary) / ref.salary : null, j.salary && `Salaire médian ${j.salary.toLocaleString('fr-FR')} €`)
    add(priorities.stable, j.cdi != null && ref.cdi ? (j.cdi - ref.cdi) / (1 - ref.cdi || 1) : null, j.cdi != null && `${pct(j.cdi)} en CDI`)
    add(priorities.weekends, j.saturday != null && ref.saturday ? (ref.saturday - j.saturday) / ref.saturday : null, 'Peu de travail le samedi')
    const t = trend ? trend(j) : null
    add(priorities.future, t == null ? null : t / 0.15, t != null && t > 0 ? 'Métier en croissance' : null)
    return { ...j, score, reasons: reasons.slice(0, 3) }
  })
  // Ex-aequo : le métier qui a le plus de postes d'abord ; au plus deux métiers par groupe,
  // pour ne pas proposer dix variantes d'un même métier rare.
  const size = (j) => Math.log10((j.people || 0) + 10) * 0.05
  const sorted = scored.sort((a, b) => b.score + size(b) - (a.score + size(a)))
  const seen = new Map()
  return sorted.filter((j) => {
    const n = (seen.get(j.group) || 0) + 1
    seen.set(j.group, n)
    return !j.group || n <= 2
  })
}
