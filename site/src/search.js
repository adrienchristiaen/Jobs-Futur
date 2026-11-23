// Recherche d'un métier parmi les familles professionnelles de la Dares.
// Les intitulés officiels sont au masculin pluriel : la correspondance tolère
// les terminaisons (infirmière → infirmiers). Les alias couvrent les noms courants
// absents des intitulés officiels ; ils sont listés ici, en clair.
import { STOP_WORDS, tokens } from './text.js'

const IT = ['M2X', 'M1X']
export const ALIASES = {
  data: IT, dev: IT, developpeur: IT, developpeuse: IT, programmeur: IT, codeur: IT,
  logiciel: IT, devops: IT, cloud: IT, cyber: IT, cybersecurite: IT, informaticien: IT,
  informaticienne: IT, web: IT,
  prof: ['W0X'], professeur: ['W0X'], professeure: ['W0X'], instituteur: ['W0X'], institutrice: ['W0X'],
  chauffeur: ['J3X'], routier: ['J3X'], taxi: ['J3X'],
  rh: ['L5X', 'L4X'], recruteur: ['L5X'],
  ux: ['U1X'], ui: ['U1X'],
  gendarme: ['P4X'], militaire: ['P4X'], soldat: ['P4X'],
  fonctionnaire: ['P0X', 'P1X', 'P2X'],
}

export function wordMatches(query, word) {
  if (query.length < 4) return word === query
  const stem = query.slice(0, Math.max(4, query.length - 2))
  return word.startsWith(stem)
}

function bestScore(token, labelWords, keywordWords) {
  if (labelWords.some((w) => wordMatches(token, w))) return 3
  if (keywordWords.some((w) => wordMatches(token, w))) return 1
  return 0
}

export function searchFamilies(families, query, limit = 6) {
  const terms = tokens(query).filter((t) => !STOP_WORDS.has(t))
  if (!terms.length) return []
  const aliasCodes = new Set(terms.flatMap((t) => ALIASES[t] || []))
  const results = []
  for (const family of families) {
    const labelWords = tokens(family.label)
    const keywordWords = family.keywords.flatMap(tokens)
    const scores = terms.map((t) => bestScore(t, labelWords, keywordWords))
    const matched = scores.every((s) => s > 0)
    const isAlias = aliasCodes.has(family.code)
    if (!matched && !isAlias) continue
    const score = scores.reduce((a, b) => a + b, 0) + (isAlias ? 10 : 0)
    results.push({ family, score, via: matched ? 'label' : 'alias' })
  }
  const size = (f) => f.history.at(-1)[1]
  return results.sort((a, b) => b.score - a.score || size(b.family) - size(a.family)).slice(0, limit)
}

// Équivalences français ↔ anglais pour les intitulés de poste (le ROME mêle les deux).
export const SYNONYMS = {
  ingenieur: ['engineer'], engineer: ['ingenieur'],
  developpeur: ['developer'], developpeuse: ['developer'], developer: ['developpeur', 'developpeuse'],
  analyste: ['analyst'], analyst: ['analyste'],
  scientifique: ['scientist'], scientist: ['scientifique'],
  architecte: ['architect'], architect: ['architecte'],
  chef: ['lead', 'manager'], manager: ['chef', 'responsable'], responsable: ['manager'],
}

function variants(term) {
  return [term, ...(SYNONYMS[term] || [])]
}

// Recherche parmi les ~14 000 intitulés de métiers du ROME (France Travail) : [libellé, famille].
export function searchTitles(titles, query, limit = 5) {
  const terms = tokens(query).filter((t) => !STOP_WORDS.has(t))
  if (!terms.length) return []
  const q = terms.join(' ')
  const hits = []
  for (const [label, code, rome] of titles) {
    const words = tokens(label)
    if (!terms.every((t) => variants(t).some((v) => words.some((w) => wordMatches(v, w))))) continue
    const norm = words.join(' ')
    const exact = norm === q || norm.startsWith(q + ' ') ? 0 : 1
    hits.push({ label, code, rome, rank: [exact, words.length, label.length] })
  }
  hits.sort((a, b) => a.rank[0] - b.rank[0] || a.rank[1] - b.rank[1] || a.rank[2] - b.rank[2])
  const seen = new Set()
  return hits.filter((h) => !seen.has(h.label) && seen.add(h.label)).slice(0, limit)
}
