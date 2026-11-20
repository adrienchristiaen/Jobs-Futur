import { test } from 'node:test'
import assert from 'node:assert/strict'
import { segments, worldAt, heroPos, WORLDS } from '../src/guide.js'

const SECTIONS = [
  { id: 'explorer', top: 0 },
  { id: 'registre', top: 1000 },
  { id: 'ia-aujourdhui', top: 2000 },
  { id: 'fiabilite', top: 2600 },
]

test('segments cover the whole journey in page order', () => {
  const s = segments(SECTIONS, 3000)
  assert.deepEqual(s.map((x) => x.world), ['plaine', 'ville', 'labo', 'archives'])
  assert.equal(s[0].from, 0)
  assert.equal(s.at(-1).to, 1)
  assert.equal(s[1].from, 1000 / 3000)
})

test('each section has its own world', () => {
  for (const id of ['explorer', 'registre', 'ia-aujourdhui', 'fiabilite']) assert.ok(WORLDS[id])
})

test('world at a progress point', () => {
  const s = segments(SECTIONS, 3000)
  assert.equal(worldAt(s, 0.1), 'plaine')
  assert.equal(worldAt(s, 0.7), 'labo')
  assert.equal(worldAt(s, 1), 'archives')
})

test('hero stays inside the strip', () => {
  assert.equal(heroPos(0, 320, 12), 4)
  assert.equal(heroPos(1, 320, 12), 304)
  assert.equal(heroPos(2, 320, 12), 304)
})
