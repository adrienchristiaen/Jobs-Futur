import { test } from 'node:test'
import assert from 'node:assert/strict'
import { normalize, tokens } from '../src/text.js'
import { searchFamilies, wordMatches } from '../src/search.js'

const families = [
  { code: 'M2X', label: "Ingénieurs de l'informatique", keywords: ['Chefs de projet et directeurs de service informatique'], history: [[2024, 906100]] },
  { code: 'V1X', label: 'Infirmiers, sages-femmes', keywords: [], history: [[2024, 724400]] },
  { code: 'L0X', label: 'Secrétaires', keywords: ['Secrétaires médicaux et assistants médicaux'], history: [[2024, 825800]] },
  { code: 'V2X', label: 'Médecins, dentistes, vétérinaires et pharmaciens', keywords: ['Médecins'], history: [[2024, 400000]] },
]

test('normalize removes accents, case and punctuation', () => {
  assert.equal(normalize("Ingénieurs de l'Informatique"), 'ingenieurs de l informatique')
  assert.deepEqual(tokens('  Sages-Femmes '), ['sages', 'femmes'])
})

test('feminine and singular forms match the plural label', () => {
  assert.ok(wordMatches('infirmiere', 'infirmiers'))
  assert.ok(wordMatches('ingenieur', 'ingenieurs'))
  assert.ok(!wordMatches('info', 'infirmiers'))
})

test('search finds by label with tolerant spelling', () => {
  assert.equal(searchFamilies(families, 'infirmière')[0].family.code, 'V1X')
  assert.equal(searchFamilies(families, 'médecin')[0].family.code, 'V2X')
})

test('label matches rank above keyword matches', () => {
  const r = searchFamilies(families, 'secrétaire médical')
  assert.equal(r[0].family.code, 'L0X')
  assert.equal(searchFamilies(families, 'médical')[0].family.code, 'L0X')
})

test('aliases cover common job names absent from official labels', () => {
  const r = searchFamilies(families, 'data engineer')
  assert.equal(r[0].family.code, 'M2X')
  assert.equal(r[0].via, 'alias')
})

test('empty or unknown queries give no result', () => {
  assert.deepEqual(searchFamilies(families, '   '), [])
  assert.deepEqual(searchFamilies(families, 'zzzz'), [])
})
