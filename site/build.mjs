// Assemble la page en un seul fichier : CSS, modules JS (dans l'ordre des dépendances) et données.
import { readFileSync, writeFileSync, mkdirSync, readdirSync, existsSync } from 'node:fs'

const ORDER = ['text', 'format', 'search', 'chart', 'curve', 'scene', 'intro', 'press', 'guide', 'scenario', 'extras', 'subs', 'metier', 'app']
const read = (p) => readFileSync(new URL(p, import.meta.url), 'utf8')

const script = ORDER.map((name) =>
  read(`src/${name}.js`)
    .replace(/^import .*$/gm, '')
    .replace(/^export (?=(async )?(function|const|let|class))/gm, ''),
).join('\n')

// Les modules sont mis bout à bout : deux déclarations du même nom casseraient la page.
const declared = [...script.matchAll(/^(?:const|let|function|async function|class) ([A-Za-z_$][\w$]*)/gm)].map((m) => m[1])
const dupes = [...new Set(declared.filter((n, i) => declared.indexOf(n) !== i))]
if (dupes.length) throw new Error(`Noms déclarés deux fois entre modules : ${dupes.join(', ')}`)

// Données à part (fichier JSON chargé par la page) : la page reste légère et lisible.
const LOADER = `async function loadSiteData() {
  try {
    const r = await fetch('site-data.json')
    if (!r.ok) throw new Error(r.status)
    return await r.json()
  } catch (e) {
    const sheet = document.getElementById('sheet')
    sheet.removeAttribute('aria-busy')
    sheet.innerHTML = '<div class="load-error" role="alert"><p><b>Les données n’ont pas pu être chargées.</b> La connexion a peut-être coupé.</p><button type="button" onclick="location.reload()">Réessayer</button></div>'
    throw e
  }
}`
const html = read('src/index.html')
  .replace('/*STYLE*/', () => read('src/styles.css'))
  .replace('/*SCRIPT*/', () => `(async () => {\n'use strict'\n${LOADER}\n${script}\n})()`)

mkdirSync(new URL('dist/', import.meta.url), { recursive: true })
writeFileSync(new URL('dist/index.html', import.meta.url), html)
writeFileSync(new URL('dist/site-data.json', import.meta.url), read('data/site-data.json'))
writeFileSync(new URL('dist/search-index.json', import.meta.url), read('data/search-index.json'))
// Fiches métiers du ROME, une par grand domaine, chargées à la demande.
if (existsSync(new URL('data/metiers/', import.meta.url))) {
  mkdirSync(new URL('dist/metiers/', import.meta.url), { recursive: true })
  for (const f of readdirSync(new URL('data/metiers/', import.meta.url))) writeFileSync(new URL(`dist/metiers/${f}`, import.meta.url), read(`data/metiers/${f}`))
}
console.log(`dist/index.html : ${(html.length / 1024).toFixed(0)} Ko`)
