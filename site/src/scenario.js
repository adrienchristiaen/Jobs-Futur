// Lecture des scénarios « et si… » d'un métier, en langage clair. Fonctions pures.

const CAVEATS = {
  noise: "Lors de cette crise, l'écart de ce métier est resté dans son bruit habituel : pas d'effet net mesurable.",
  raw: "Écart brut : les séries sont trop courtes pour mesurer le bruit habituel autour du COVID.",
}

export function scenarioSummary(family, key, target = null) {
  const scen = family.scenarios?.[key]
  if (!scen) return null
  const [year, value] = (target && scen.path.find((p) => p[0] === target)) || scen.path.at(-1)
  const central = family.outlook.find((p) => p[0] === year)[1]
  const caveat = scen.net === false ? CAVEATS.noise : scen.net === null ? CAVEATS.raw : null
  return { year, value, central, vsCentral: value / central - 1, caveat }
}

// Niveaux lisibles, d'après la part des emplois dans des professions très exposées (OIT 3 et 4)
// et l'indice moyen. Seuils fixes, affichés sur la page méthode.
export function exposureLevel(e) {
  if (e.share_high >= 0.3 || e.index >= 0.35) return { kind: 'high', label: 'Forte' }
  if (e.share_high >= 0.1 || e.index >= 0.15) return { kind: 'mid', label: 'Moyenne' }
  return { kind: 'low', label: 'Faible' }
}
