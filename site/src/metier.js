// Fiche d'un métier précis (ROME 4.0, France Travail), centrée sur ce métier.
// Les chiffres d'emploi n'existent pas métier par métier : on dit clairement de quel groupe
// statistique ils viennent, sans parler des autres métiers du groupe.
import { verdict, fmtChange } from './format.js'
import { fmtApprox } from './extras.js'
import { sparkSvg } from './subs.js'

export const ROME_SOURCE = 'https://www.data.gouv.fr/datasets/repertoire-operationnel-des-metiers-et-des-emplois-rome/'

const METIER_KIND = { up: 'hausse probable', down: 'baisse probable', uncertain: 'impossible de trancher', fragile: 'chiffres fragiles' }

const list = (items, esc, cls = '') => (items.length ? `<ul class="${cls}">${items.map((t) => `<li>${esc(t)}</li>`).join('')}</ul>` : '')

// Bloc « chiffres » quand la statistique publique ne compte pas ce métier seul.
export function groupFiguresHtml({ label, group, groupLabel, target, ai, aiFamily, esc }) {
  const v = verdict(group, target)
  const [y0, n0] = group.history[0]
  const figures = v.kind === 'fragile'
    ? `<p>Pas de projection fiable pour ce groupe (${esc((group.fragile || []).join(' ; ') || 'chiffres instables')}).</p>`
    : `<p><b>${fmtApprox(v.central)}</b> en ${v.year} si la tendance continue, zone probable ${fmtApprox(v.lower)} à ${fmtApprox(v.upper)}.</p>`
  const aiLine = ai && v.kind !== 'fragile'
    ? `<p>Avec l'IA, selon sa vitesse (scénarios calculés pour la famille « ${esc(aiFamily)} ») : de ${metierPct(ai.lo)} à ${metierPct(ai.hi)} par rapport à aujourd'hui en ${v.year}.</p>`
    : ''
  return `<p class="group-note">La statistique publique ne compte pas les « ${esc(label)} » à part. Elle les range dans <b>« ${esc(groupLabel)} »</b>, avec des métiers proches. Les chiffres ci-dessous sont ceux de ce groupe, pas ceux du métier seul.</p>
    <div class="group-figs">${sparkSvg(group, v.year)}
      <div><p><b>${fmtApprox(v.now)}</b> personnes dans ce groupe en ${group.history.at(-1)[0]}, ${fmtChange(n0, v.now)} depuis ${y0}.</p>${figures}${aiLine}</div>
      <span class="chip k-${v.kind}">${METIER_KIND[v.kind]}</span></div>`
}

const metierPct = (x) => `${x > 0 ? '+' : x < 0 ? '−' : ''}${Math.abs(Math.round(x * 100))} %`

export function metierHtml(fiche, { code, title, figures, esc }) {
  const other = title && title.toLowerCase() !== fiche.label.toLowerCase()
  const tags = [fiche.cadre && 'emploi de cadre', fiche.reglemente && 'métier réglementé', fiche.numerique && 'touché par la transition numérique'].filter(Boolean)
  const core = new Set(fiche.coeur || [])
  return `<article class="metier">
    <p class="kicker">Fiche métier</p>
    <h2 id="sheet-title">${esc(fiche.label)}</h2>
    ${other ? `<p class="searched">Tu cherchais <b>${esc(title)}</b> : c'est un des intitulés de ce métier.</p>` : ''}
    ${tags.length ? `<p class="tags">${tags.map((t) => `<span class="chip">${esc(t)}</span>`).join('')}</p>` : ''}
    <h3 class="sub">Ce que fait ce métier</h3>
    ${fiche.definition.map((t) => `<p>${esc(t)}</p>`).join('')}
    ${fiche.acces.length ? `<h3 class="sub">Comment y accéder</h3>${fiche.acces.map((t) => `<p>${esc(t)}</p>`).join('')}` : ''}
    ${fiche.savoir_faire.length ? `<h3 class="sub">Ce qu'il faut savoir faire</h3><ul class="skills">${fiche.savoir_faire.map((t) => `<li${core.has(t) ? ' class="core"' : ''}>${esc(t)}${core.has(t) ? ' <small>cœur de métier</small>' : ''}</li>`).join('')}</ul>` : ''}
    ${fiche.savoirs.length ? `<h3 class="sub">Connaissances</h3>${list(fiche.savoirs, esc, 'chips')}` : ''}
    ${fiche.contextes.length ? `<h3 class="sub">Conditions de travail</h3>${list(fiche.contextes, esc, 'chips')}` : ''}
    <h3 class="sub">Les chiffres</h3>
    ${figures}
    <p class="note">Description : <a href="${ROME_SOURCE}" rel="noopener">France Travail, répertoire des métiers ROME 4.0</a>, fiche ${esc(code)}. Chiffres d'emploi : Dares.</p>
  </article>`
}

// « Combien sont-ils ? » : du chiffre officiel le plus fin au métier seul (estimé, avec marge).
// `check` : résultat du test sur les métiers à registre (meta.v7).
export function countHtml(fiche, esc, check) {
  const g = fiche.group
  if (!g) return ''
  const e = fiche.estimate
  const s = check?.offers_shared
  const tested = check
    ? `<p class="note">Méthode testée sur ${check.offers.n} métiers qui ont un registre officiel : ${check.offers.inside} tombent dans la fourchette. Sur les ${s.n} cas les plus parlants (métier qui partage son groupe), ${s.inside} sur ${s.n}. ${check.worst ? `Plus gros écart : ${esc(check.worst.label.toLowerCase())} (estimation égale à ${Math.round(check.worst.ratio * 100)} % du vrai chiffre).` : ''}</p>`
    : ''
  const alone = e
    ? `<p>Le métier seul : <b>entre ${fmtApprox(e.low)} et ${fmtApprox(e.high)}</b> (estimation centrale ${fmtApprox(e.mid)}). Calcul : il représente ${Math.round(e.share * 100)} % des offres d'emploi de son groupe (${fmtApprox(e.offers)} sur ${fmtApprox(e.group_offers)}, toutes offres diffusées par France Travail et ses partenaires sur les 12 mois finissant au ${esc(quarter(e.date))}${check?.source ? `, <a href="${esc(check.source)}" rel="noopener">données</a>` : ''}), part appliquée à l'effectif du groupe. Fourchette large : un métier qui recrute beaucoup pèse plus dans les offres que dans l'emploi.</p>${tested}`
    : `<p>Aucune source publique ne compte les « ${esc(fiche.label)} » seuls, et trop peu d'offres d'emploi pour l'estimer. LinkedIn ne publie pas de données ouvertes.</p>`
  return `<div class="count-box"><h3 class="sub">Combien sont-ils ?</h3>
    <p>Chiffre officiel le plus fin : <b>environ ${fmtApprox(g.people)}</b> personnes dans « ${esc(g.label)} » (recensement 2022 de l'Insee, réparti avec la table de passage de la Dares). Ce groupe contient ce métier et des métiers proches.</p>
    ${alone}</div>`
}

const quarter = (p) => {
  const m = /^(\d{4})T([1-4])$/.exec(p || '')
  return m ? `${['31 mars', '30 juin', '30 septembre', '31 décembre'][m[2] - 1]} ${m[1]}` : p
}

// Marché du travail du métier seul (France Travail) : offres sur 12 mois et demandeurs d'emploi,
// en indice (100 au premier point) pour comparer deux échelles très différentes.
const periodLabel = (p) => (p.endsWith('T4') ? p.slice(0, 4) : `${p[5] === '2' ? 'mi-' : p[5] === '1' ? 'début ' : 'fin '}${p.slice(0, 4)}`)
const times = (a, b) => (a > 0 && b != null ? `×${(b / a).toLocaleString('fr-FR', { maximumFractionDigits: 1, minimumFractionDigits: 1 })}` : '')

function indexSvg(series, labels) {
  const W = 260, H = 100, P = 6, B = 14
  const idx = series.map((s) => (s.values[0] ? s.values.map((v) => (v == null ? null : (100 * v) / s.values[0])) : []))
  const all = idx.flat().filter((v) => v != null)
  const max = Math.max(...all, 100), min = Math.min(...all, 100)
  const x = (i) => P + (i * (W - 2 * P)) / Math.max(1, labels.length - 1)
  const y = (v) => H - B - ((v - min) * (H - B - P)) / Math.max(1, max - min)
  const lines = idx.map((vals, k) => {
    const pts = vals.map((v, i) => (v == null ? null : `${x(i).toFixed(1)},${y(v).toFixed(1)}`)).filter(Boolean).join(' ')
    return `<polyline points="${pts}" fill="none" stroke="${series[k].color}" stroke-width="2.5" ${series[k].dash ? 'stroke-dasharray="5 3"' : ''}/>`
  }).join('')
  return `<svg class="market-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="Évolution en indice, 100 en ${labels[0]}"><line x1="${P}" x2="${W - P}" y1="${y(100)}" y2="${y(100)}" stroke="currentColor" stroke-opacity=".25"/>${lines}<text x="${P}" y="${H - 2}" font-size="10" fill="currentColor">${labels[0]}</text><text x="${W - P}" y="${H - 2}" font-size="10" fill="currentColor" text-anchor="end">${labels.at(-1)}</text></svg>`
}

export function marketHtml(m, label, esc) {
  if (!m || !m.periods?.length) return ''
  const n = m.periods.length - 1
  const first = periodLabel(m.periods[0]), last = periodLabel(m.periods[n])
  const labels = m.periods.map(periodLabel)
  const pct = (v) => `${Math.round(v * 100)} %`
  const seek = m.seekers[0] != null && m.seekers[n] != null
  const svg = indexSvg([
    { values: m.offers, color: 'var(--accent)' },
    ...(seek ? [{ values: m.seekers, color: 'var(--ink, currentColor)', dash: true }] : []),
  ], labels)
  return `<div class="market"><h3 class="sub">Le marché du travail de ce métier</h3>
    ${svg}
    <p class="legend"><span class="sw sw-off"></span> offres d'emploi ${seek ? '<span class="sw sw-seek"></span> demandeurs d\'emploi' : ''} (indice 100 en ${esc(first)})</p>
    <ul>
      <li>Offres d'emploi sur 12 mois : ${fmtApprox(m.offers[0])} en ${esc(first)}, ${fmtApprox(m.offers[n])} à ${esc(last)} (${times(m.offers[0], m.offers[n])}).</li>
      ${seek ? `<li>Demandeurs d'emploi qui cherchent ce métier : ${fmtApprox(m.seekers[0])} en ${esc(first)}, ${fmtApprox(m.seekers[n])} à ${esc(last)} (${times(m.seekers[0], m.seekers[n])}).</li>` : ''}
      ${m.share[0] != null && m.share[n] != null ? `<li>Part des offres de son groupe : ${pct(m.share[0])} en ${esc(first)}, ${pct(m.share[n])} à ${esc(last)}.</li>` : ''}
    </ul>
    <p class="note">Ce sont des signaux du marché du travail des « ${esc(label)} », pas des effectifs : plus d'offres peut vouloir dire plus d'embauches ou plus de départs. Les codes métier ont changé en 2023 (ROME 4.0) : une partie de la hausse des premières années peut venir de ce changement de classement. Source : France Travail, API Marché du travail, toutes offres (France Travail et partenaires), demandeurs d'emploi inscrits en catégories A, B, C.</p></div>`
}
