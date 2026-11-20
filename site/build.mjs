// Assemble la page en un seul fichier : CSS, modules JS (dans l'ordre des dépendances) et données.
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'

const ORDER = ['text', 'format', 'search', 'chart', 'curve', 'scene', 'app']
const read = (p) => readFileSync(new URL(p, import.meta.url), 'utf8')

const script = ORDER.map((name) =>
  read(`src/${name}.js`)
    .replace(/^import .*$/gm, '')
    .replace(/^export (?=(async )?(function|const|let|class))/gm, ''),
).join('\n')

const data = read('data/site-data.json').replace(/</g, '\\u003c')
const html = read('src/index.html')
  .replace('/*STYLE*/', () => read('src/styles.css'))
  .replace('/*DATA*/', () => data)
  .replace('/*SCRIPT*/', () => `(() => {\n'use strict'\n${script}\n})()`)

mkdirSync(new URL('dist/', import.meta.url), { recursive: true })
writeFileSync(new URL('dist/index.html', import.meta.url), html)
console.log(`dist/index.html : ${(html.length / 1024).toFixed(0)} Ko`)
