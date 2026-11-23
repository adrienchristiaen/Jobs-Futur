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
