// Compléments de la fiche : autres mesures d'exposition, postes à pourvoir d'ici 2030,
// salaires, carte des régions. Fonctions pures qui renvoient du HTML ou du SVG.
import { fmtInt } from './format.js'

export const euros = (n) => `${fmtInt(Math.round(n / 10) * 10)} €`

export const MEASURES = [
  { key: 'oit', label: 'OIT 2025', what: "tâches qu'une IA générative peut faire (jugement d'experts)" },
  { key: 'gpt', label: 'Eloundou et al. 2024', what: 'tâches accélérées par un modèle de langage (étude publiée dans Science)' },
  { key: 'aioe', label: 'Felten et al. 2021', what: "capacités humaines touchées par l'IA en général, avant ChatGPT" },
  { key: 'usage', label: 'Anthropic 2026', what: "usage réel observé d'un assistant IA (Claude) au travail" },
]

export function agreementWord(rho) {
  return rho >= 0.8 ? 'très proches' : rho >= 0.5 ? 'assez proches' : 'différents'
}

export function measuresHtml(m, esc) {
  const values = MEASURES.map((d) => m[d.key])
  const spread = Math.max(...values) - Math.min(...values)
  const verdict = spread <= 0.3
    ? 'Les quatre mesures concordent : le classement de ce métier ne dépend pas de la source choisie.'
    : `Les mesures ne sont pas d'accord (écart de ${Math.round(spread * 100)} rangs sur 100) : le niveau d'exposition de ce métier reste discuté.`
  const rows = MEASURES.map((d) => {
    const v = m[d.key]
    return `<li><span class="m-name">${esc(d.label)}<small>${esc(d.what)}</small></span><span class="m-bar" aria-hidden="true"><i style="width:${Math.round(v * 100)}%"></i></span><b>${Math.round(v * 100)}<small>/100</small></b></li>`
  }).join('')
  return `<p>Rang du métier parmi les 86 familles, de 0 (le moins exposé) à 100 (le plus exposé), selon quatre mesures indépendantes.</p>
    <ul class="measures">${rows}</ul>
    <p><strong>${verdict}</strong></p>`
}

export function outlook2030Html(o, esc) {
  const share = Math.round((o.needs / o.employment_2019) * 100)
  const gapText = o.gap > 0
    ? `Les jeunes sortant de formation ne suffiraient pas : il manquerait environ <b>${fmtInt(o.gap)} postes</b>, à pourvoir par des reconversions, des chômeurs ou l'immigration.`
    : `Il y aurait plus de jeunes débutants que de postes à pourvoir (${fmtInt(-o.gap)} de plus) : la concurrence à l'embauche pourrait être forte.`
  return `<div class="figs">
      <div class="fig-n"><b>${fmtInt(o.needs)}</b><span>postes à pourvoir entre 2019 et 2030, soit ${share} % des emplois de 2019</span></div>
      <div class="fig-n"><b>${fmtInt(o.retirements)}</b><span>viennent de départs en fin de carrière</span></div>
      <div class="fig-n"><b>${o.net_creation >= 0 ? '+' : '−'}${fmtInt(Math.abs(o.net_creation))}</b><span>${o.net_creation >= 0 ? 'emplois en plus (créations nettes)' : 'emplois en moins (destructions nettes)'}</span></div>
    </div>
    <p>${gapText}</p>
    <p class="small">Source : France Stratégie et Dares, « Les métiers en 2030 » (2022), scénario de référence, converti dans les familles de ce site. Cette projection a été faite avant ChatGPT : elle ne tient pas compte de l'IA générative.</p>`
}

export function wagesHtml(w, all, esc) {
  const top = w.p75 == null ? 'plus de 4 170 €' : euros(w.p75)
  const low = w.p25 == null ? '?' : euros(w.p25)
  const cmp = w.median == null || all?.median == null ? '' : w.median > all.median * 1.05 ? 'au-dessus' : w.median < all.median * 0.95 ? 'en dessous' : 'proche'
  const cmpText = cmp && `C'est ${cmp} du salaire médian de l'ensemble des métiers (${euros(all.median)}).`
  return `<div class="figs">
      <div class="fig-n"><b>${w.median == null ? 'plus de 4 170 €' : euros(w.median)}</b><span>salaire net mensuel médian : la moitié gagne plus, la moitié moins</span></div>
      <div class="fig-n"><b class="range"><span>${low}</span> à <span>${top}</span></b><span>pour la moitié des salariés du milieu</span></div>
    </div>
    <p>${cmpText}</p>
    <p class="small">Source : Insee, base Tous salariés 2023 (fichier au 1/12), salariés à temps complet présents toute l'année, primes comprises, secteurs privé et public. Les indépendants ne sont pas comptés.</p>`
}

const SPEC_CLASSES = [[0.8, 'r-lo'], [0.95, 'r-mlo'], [1.05, 'r-mid'], [1.25, 'r-mhi'], [Infinity, 'r-hi']]
const specClass = (s) => (s == null ? 'r-na' : SPEC_CLASSES.find(([max]) => s < max)[1])

export function specWord(s) {
  if (s == null) return 'pas de donnée'
  if (s >= 1.25) return 'nettement plus présent'
  if (s >= 1.05) return 'un peu plus présent'
  if (s > 0.95) return 'aussi présent'
  if (s > 0.8) return 'un peu moins présent'
  return 'nettement moins présent'
}

export function regionMapSvg(geo, values, selected) {
  return `<svg viewBox="0 0 ${geo.width} ${geo.height}" class="map" role="group" aria-label="Carte des régions : clique pour voir le détail">
${geo.regions.map((r) => `<path d="${r.d}" class="${specClass(values[r.code]?.spec)}${r.code === selected ? ' sel' : ''}" tabindex="0" role="button" aria-pressed="${r.code === selected}" data-region="${r.code}"><title>${r.name} : ${specWord(values[r.code]?.spec)} qu'en moyenne</title></path>`).join('\n')}
</svg>`
}

export function regionPanelHtml(name, v, esc) {
  return `<h4>${esc(name)}</h4>
    <ul class="kv">
      <li><span>Emplois</span><b>${fmtInt(v.emp)}</b></li>
      <li><span>Ce métier y est</span><b>${specWord(v.spec)} qu'ailleurs</b></li>
      <li><span>Salaire net médian</span><b>${v.wage == null ? 'trop peu de données' : euros(v.wage)}</b></li>
      <li><span>Postes à pourvoir 2019-2030</span><b>${v.needs == null ? 'non publié' : fmtInt(v.needs)}</b></li>
    </ul>`
}
