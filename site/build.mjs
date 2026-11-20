// Assemble la page en un seul fichier : CSS, modules JS (dans l'ordre des dépendances) et données.
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'

const ORDER = ['text', 'format', 'search', 'chart', 'curve', 'scene', 'scenario', 'extras', 'app']
const read = (p) => readFileSync(new URL(p, import.meta.url), 'utf8')

const script = ORDER.map((name) =>
  read(`src/${name}.js`)
    .replace(/^import .*$/gm, '')
    .replace(/^export (?=(async )?(function|const|let|class))/gm, ''),
).join('\n')

// Données à part (fichier JSON chargé par la page) : la page reste légère et lisible.
const LOADER = `async function loadSiteData() {
  try {
    const r = await fetch('site-data.json')
    if (!r.ok) throw new Error(r.status)
    return await r.json()
  } catch (e) {
    document.getElementById('sheet').innerHTML = '<p>Les données n’ont pas pu être chargées. Recharge la page.</p>'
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
console.log(`dist/index.html : ${(html.length / 1024).toFixed(0)} Ko`)
