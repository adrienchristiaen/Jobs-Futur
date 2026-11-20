import { test } from 'node:test'
import assert from 'node:assert/strict'
import { CHAPTERS, chapterOpacity, yearAt, introFacts, irisAt } from '../src/intro.js'

test('chapters cover the whole scroll without gaps', () => {
  assert.equal(CHAPTERS[0].from, 0)
  assert.equal(CHAPTERS.at(-1).to, 1)
  for (let i = 1; i < CHAPTERS.length; i++) assert.equal(CHAPTERS[i].from, CHAPTERS[i - 1].to)
})

test('a chapter is fully visible inside its range and gone far from it', () => {
  const c = { from: 0.2, to: 0.4 }
  assert.equal(chapterOpacity(c, 0.3), 1)
  assert.equal(chapterOpacity(c, 0.6), 0)
  assert.ok(chapterOpacity(c, 0.19) > 0 && chapterOpacity(c, 0.19) < 1)
})

test('first chapter is visible at the very top, last at the very end', () => {
  assert.equal(chapterOpacity(CHAPTERS[0], 0), 1)
  assert.equal(chapterOpacity(CHAPTERS.at(-1), 1), 1)
})

test('year walks from the first to the last year', () => {
  assert.equal(yearAt(0, 2004, 2024, 2040), 2004)
  assert.equal(yearAt(1, 2004, 2024, 2040), 2040)
  assert.equal(yearAt(0.5, 2004, 2024, 2040), 2024)
})

test('iris closes only at the very end', () => {
  assert.equal(irisAt(0.5), 1)
  assert.equal(irisAt(1), 0)
})

test('facts pick totals, the biggest riser and the biggest faller among large solid families', () => {
  const fam = (code, label, a, b, fragile = []) => ({ code, label, fragile, history: [[2004, a], [2024, b]] })
  const f = introFacts([fam('A', 'Alpha', 300000, 600000), fam('B', 'Beta', 400000, 200000), fam('C', 'Petit', 10000, 90000, ['petite'])])
  assert.equal(f.total0, 710000)
  assert.equal(f.total1, 890000)
  assert.equal(f.riser.label, 'Alpha')
  assert.equal(f.faller.label, 'Beta')
})
