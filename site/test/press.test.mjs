import { test } from 'node:test'
import assert from 'node:assert/strict'
import { HEARD, MEASURED, pressStep, pressHtml } from '../src/press.js'

test('items appear one by one and all are shown before the chapter ends', () => {
  assert.equal(pressStep(0, 6), 0)
  assert.equal(pressStep(0.01, 6), 1)
  assert.equal(pressStep(0.75, 6), 6)
  assert.equal(pressStep(1, 6), 6)
})

test('every item is dated and links to its source', () => {
  for (const x of [...HEARD, ...MEASURED]) {
    assert.match(x.url, /^https:\/\//)
    assert.match(x.when, /20\d\d/)
    assert.ok(x.what.length < 200)
  }
  const html = pressHtml(String)
  assert.equal(html.match(/<li>/g).length, HEARD.length + MEASURED.length)
})
