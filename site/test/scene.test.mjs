import { test } from 'node:test'
import assert from 'node:assert/strict'
import { HERO_FRAMES, SAGE } from '../src/scene.js'

test('sprites are rectangular and use only known colours', () => {
  for (const sprite of [...HERO_FRAMES, SAGE]) {
    const width = sprite[0].length
    assert.ok(sprite.every((row) => row.length === width), sprite.join('\n'))
    assert.match(sprite.join(''), /^[.krswbygpv]+$/)
  }
})

test('walking frames have the same height so the hero does not jump', () => {
  assert.equal(HERO_FRAMES[0].length, HERO_FRAMES[1].length)
})
