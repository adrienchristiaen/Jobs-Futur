// Normalisation du texte pour la recherche : minuscules, sans accents ni ponctuation.

export const STOP_WORDS = new Set(['de', 'des', 'du', 'la', 'le', 'les', 'et', 'en', 'au', 'aux', 'un', 'une', 'hors'])

export function normalize(text) {
  return String(text)
    .toLowerCase()
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')
    .replace(/œ/g, 'oe')
    .replace(/[^a-z0-9]+/g, ' ')
    .trim()
}

export function tokens(text) {
  return normalize(text)
    .split(' ')
    .filter((t) => t.length > 1)
}
