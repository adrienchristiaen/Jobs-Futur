// Pages statiques : une par métier (pour Google et les aperçus sur les réseaux), la liste des
// métiers, les pages légales et enseignants, le plan du site. Lancé par build.mjs.
import { readFileSync, writeFileSync, mkdirSync, readdirSync, existsSync } from 'node:fs'
import { verdict } from './src/format.js'
import { metierHtml, keyFigures, nowHtml, layersHtml, qualityHtml, futureHtml, compareBlock } from './src/metier.js'
import { jobCurveHtml, marketHtml } from './src/job-curve.js'
import { slugOf, describe, jsonLd, sitemapXml, staticPage, esc } from './src/seo.js'

const here = (p) => new URL(p, import.meta.url)
const read = (p) => readFileSync(here(p), 'utf8')
const config = JSON.parse(read('site.config.json'))
const BASE = (process.env.SITE_URL || config.url).replace(/\/?$/, '/')

function write(rel, html) {
  mkdirSync(here(`dist/${rel}`), { recursive: true })
  writeFileSync(here(`dist/${rel}index.html`), html)
}

export function buildPages() {
  const data = JSON.parse(read('data/site-data.json'))
  const byCode = new Map(data.families.map((f) => [f.code, f]))
  const familyOf = (code = '') => byCode.get(code) || byCode.get(code.slice(0, 3))
  const subs = new Map(data.families.flatMap((f) => (f.subs || []).map((s) => [s.code, s])))
  const fiches = {}
  const dir = here('data/metiers/')
  if (existsSync(dir)) for (const f of readdirSync(dir)) Object.assign(fiches, JSON.parse(readFileSync(new URL(f, dir), 'utf8')))
  const urls = [BASE]
  const index = []
  for (const [code, fiche] of Object.entries(fiches)) {
    const slug = slugOf(fiche.label, code)
    const url = `${BASE}metier/${slug}/`
    const f = familyOf(fiche.sub)
    const v = f && verdict(f, 2030)
    const trend = v && v.kind !== 'fragile' ? { kind: v.kind, year: v.year, change: v.central / v.now - 1, lo: v.lower / v.now - 1, hi: v.upper / v.now - 1 } : null
    const prof = f && (f.professions || []).find((p) => p.slug === fiche.registry)
    const figures = keyFigures({ fiche, prof, trend }, esc) + nowHtml(fiche.market?.now, data.meta.dashboard) + jobCurveHtml({ fiche, prof, family: f }, esc) + marketHtml(fiche.market?.quarters) + compareBlock(layersHtml({ fiche, prof, sub: subs.get(fiche.sub), family: f, to: 2030 }, esc)) + futureHtml({ family: f, year: 2030, retireBy: data.meta.last_year + 11, dashboard: data.meta.dashboard }, esc) + qualityHtml(fiche.quality, data.meta.quality, fiche.group?.label, esc)
    const title = `${fiche.label} : combien sont-ils, quel avenir ? | Futurs des métiers`
    write(`metier/${slug}/`, staticPage({
      title, description: describe(fiche, trend, prof?.history?.at(-1)?.[1]), url, root: '../../', app: `../../#metier-rome-${code.toLowerCase()}`,
      body: metierHtml(fiche, { code, title: '', figures, esc }), ld: jsonLd(fiche, url),
    }))
    urls.push(url)
    index.push([fiche.label, slug])
  }
  index.sort((a, b) => a[0].localeCompare(b[0], 'fr'))
  write('metiers/', staticPage({
    title: 'Tous les métiers (A à Z) | Futurs des métiers', description: `${index.length} métiers : combien sont-ils, comment évolue leur marché du travail, ce qu'en disent ceux qui les exercent.`,
    url: `${BASE}metiers/`, root: '../', app: '../#explorer',
    body: `<h1>Tous les métiers</h1><ul class="az">${index.map(([l, s]) => `<li><a href="../metier/${s}/">${esc(l)}</a></li>`).join('')}</ul>`,
  }))
  urls.push(`${BASE}metiers/`)
  for (const page of ['mentions-legales', 'confidentialite', 'enseignants']) {
    const src = read(`src/pages/${page}.html`).replace(/\{\{([\w.]+)\}\}/g, (_, k) => esc(k.split('.').reduce((o, x) => o[x], config)))
    const title = /<h1>(.*?)<\/h1>/.exec(src)[1]
    write(`${page}/`, staticPage({ title: `${title} | Futurs des métiers`, description: /<p>(.*?)<\/p>/s.exec(src)[1].replace(/<[^>]+>/g, '').slice(0, 200), url: `${BASE}${page}/`, root: '../', app: '../', body: src }))
    urls.push(`${BASE}${page}/`)
  }
  writeFileSync(here('dist/sitemap.xml'), sitemapXml(urls, new Date().toISOString().slice(0, 10)))
  writeFileSync(here('dist/robots.txt'), `User-agent: *\nAllow: /\nSitemap: ${BASE}sitemap.xml\n`)
  writeFileSync(here('dist/static.css'), read('src/styles.css'))
  return urls.length
}
