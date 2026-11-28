// Assemble la page en un seul fichier : CSS + JS (modules ES regroupés par esbuild) ; les données
// restent à côté (JSON chargés par la page, fiches métiers à la demande).
import { readFileSync, writeFileSync, mkdirSync, cpSync, existsSync } from 'node:fs'
import { build } from 'esbuild'
import { buildPages } from './pages.mjs'

const here = (p) => new URL(p, import.meta.url)
const read = (p) => readFileSync(here(p), 'utf8')

const { outputFiles } = await build({
  entryPoints: [here('src/app.js').pathname],
  bundle: true,
  format: 'esm',
  target: 'es2022',
  minify: true,
  write: false,
  logLevel: 'warning',
})
const script = outputFiles[0].text.replaceAll('</script', '<\\/script')

const html = read('src/index.html')
  .replace('<script>', '<script type="module">')
  .replace('/*STYLE*/', () => read('src/styles.css'))
  .replace('/*SCRIPT*/', () => script)

mkdirSync(here('dist/'), { recursive: true })
writeFileSync(here('dist/index.html'), html)
for (const f of ['site-data.json', 'search-index.json', 'orientation.json']) cpSync(here(`data/${f}`), here(`dist/${f}`))
if (existsSync(here('data/metiers/'))) cpSync(here('data/metiers/'), here('dist/metiers/'), { recursive: true })
console.log(`dist/index.html : ${(html.length / 1024).toFixed(0)} Ko`)
const FONTS = {
  'pixelify-sans.woff2': '@fontsource-variable/pixelify-sans/files/pixelify-sans-latin-wght-normal.woff2',
  'rubik-400.woff2': '@fontsource/rubik/files/rubik-latin-400-normal.woff2',
  'rubik-500.woff2': '@fontsource/rubik/files/rubik-latin-500-normal.woff2',
  'rubik-700.woff2': '@fontsource/rubik/files/rubik-latin-700-normal.woff2',
  'press-start-2p.woff2': '@fontsource/press-start-2p/files/press-start-2p-latin-400-normal.woff2',
}
mkdirSync(here('dist/fonts/'), { recursive: true })
for (const [name, from] of Object.entries(FONTS)) cpSync(here(`node_modules/${from}`), here(`dist/fonts/${name}`))
console.log(`${buildPages()} pages statiques et plan du site`)
