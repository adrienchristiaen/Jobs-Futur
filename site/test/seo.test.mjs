import { test } from 'node:test'
import assert from 'node:assert/strict'
import { slugOf, describe, jsonLd, sitemapXml, staticPage } from '../src/seo.js'

test('readable, stable URL per job', () => {
  assert.equal(slugOf('Data engineer', 'M1811'), 'data-engineer-m1811')
  assert.equal(slugOf("Masseur-kinésithérapeute / Masseuse-kinésithérapeute", 'J1404'), 'masseur-kinesitherapeute-masseuse-kinesitherapeute-j1404')
})

test('meta description gives the key numbers in one sentence', () => {
  const fiche = { label: 'Data engineer', estimate: { mid: 19800 }, quality: { stay: 0.856, salary: 3200 }, market: { periods: ['2021T4', '2026T2'], offers: [5320, 9840] } }
  const text = describe(fiche, { year: 2030, change: 0.08 })
  assert.match(text, /^Data engineer : environ 19\D?800 personnes/)
  assert.match(text, /86 % ne veulent pas changer d'emploi/)
  assert.match(text, /3\D?200 €/)
  assert.ok(text.length <= 300)
})

test('structured data and sitemap', () => {
  const ld = JSON.parse(jsonLd({ label: 'Data engineer', definition: ['Collecte.'] }, 'https://x.fr/metier/data-engineer-m1811/'))
  assert.equal(ld['@type'], 'Occupation')
  assert.equal(ld.name, 'Data engineer')
  const xml = sitemapXml(['https://x.fr/', 'https://x.fr/metier/a/'], '2026-11-28')
  assert.match(xml, /<loc>https:\/\/x\.fr\/metier\/a\/<\/loc>/)
  assert.equal((xml.match(/<url>/g) || []).length, 2)
})

test('static page: title, canonical, social preview, link to the full site, escaped text', () => {
  const html = staticPage({ title: 'A & B', description: 'd "q"', url: 'https://x.fr/metier/a/', body: '<p>corps</p>', root: '../../', app: '../../#metier-rome-a' })
  assert.match(html, /<title>A &amp; B<\/title>/)
  assert.match(html, /<link rel="canonical" href="https:\/\/x\.fr\/metier\/a\/">/)
  assert.match(html, /property="og:title" content="A &amp; B"/)
  assert.match(html, /content="d &quot;q&quot;"/)
  assert.match(html, /href="\.\.\/\.\.\/#metier-rome-a"/)
  assert.match(html, /<p>corps<\/p>/)
})
