// Pages statiques pour les moteurs de recherche et les aperçus sur les réseaux : une page par
// métier, générée à chaque mise à jour, avec les chiffres clés écrits en clair.
import { fmtApprox } from './extras.js'

export const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c])

export function slugOf(label, code) {
  const base = label.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')
  return `${base}-${code.toLowerCase()}`
}

const pct = (x) => `${Math.round(x * 100)} %`
const signed = (x) => `${x > 0 ? '+' : x < 0 ? '−' : ''}${Math.abs(Math.round(x * 100))} %`

export function describe(fiche, trend, registryCount) {
  const parts = []
  const n = registryCount ?? fiche.estimate?.mid ?? fiche.group?.people
  parts.push(n ? `${fiche.label} : environ ${fmtApprox(n)} personnes en France` : `${fiche.label} : chiffres et avenir du métier`)
  if (fiche.quality?.stay != null) parts.push(`${pct(fiche.quality.stay)} ne veulent pas changer d'emploi`)
  if (fiche.quality?.salary) parts.push(`salaire net médian ${fmtApprox(fiche.quality.salary)} €`)
  if (trend && trend.change != null) parts.push(`tendance de sa famille d'ici ${trend.year} : ${signed(trend.change)}`)
  return `${parts.join(', ')}. Sources publiques, méthode testée.`.slice(0, 300)
}

export function jsonLd(fiche, url) {
  return JSON.stringify({
    '@context': 'https://schema.org', '@type': 'Occupation', name: fiche.label, url,
    description: (fiche.definition || []).join(' ').slice(0, 500),
    ...(fiche.quality?.salary ? { estimatedSalary: { '@type': 'MonetaryAmountDistribution', name: 'salaire net mensuel médian', currency: 'EUR', duration: 'P1M', median: fiche.quality.salary } } : {}),
    occupationLocation: { '@type': 'Country', name: 'France' },
  }).replaceAll('<', '\\u003c')
}

export function sitemapXml(urls, lastmod) {
  return `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls.map((u) => `<url><loc>${esc(u)}</loc><lastmod>${lastmod}</lastmod></url>`).join('\n')}\n</urlset>\n`
}

export function staticPage({ title, description, url, body, root, app, ld = '' }) {
  return `<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>${esc(title)}</title><meta name="description" content="${esc(description)}"><link rel="canonical" href="${esc(url)}">
<meta property="og:type" content="article"><meta property="og:title" content="${esc(title)}"><meta property="og:description" content="${esc(description)}"><meta property="og:url" content="${esc(url)}"><meta property="og:locale" content="fr_FR"><meta name="twitter:card" content="summary">
<link rel="stylesheet" href="${root}static.css">${ld ? `<script type="application/ld+json">${ld}</script>` : ''}</head>
<body class="static"><header class="top"><div class="wrap"><a class="brand" href="${root}">Futurs des métiers</a><span class="pill">Projet indépendant · chiffres publics</span></div></header>
<main class="wrap narrow">${body}<p class="cta"><a class="door-btn" href="${app}">Voir la fiche complète et les scénarios →</a></p></main>
<footer class="wrap narrow small"><a href="${root}mentions-legales/">Mentions légales</a> · <a href="${root}confidentialite/">Confidentialité</a> · <a href="${root}enseignants/">Enseignants</a></footer></body></html>`
}
