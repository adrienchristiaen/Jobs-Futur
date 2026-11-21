import { test } from 'node:test'
import assert from 'node:assert/strict'
import { fmtInt, fmtChange, verdict } from '../src/format.js'

const fam = (now, central, lo, hi) => ({ history: [[2024, now]], outlook: [[2025, now, now, now], [2030, central, lo, hi]] })

test('french number formatting with narrow spaces', () => {
  assert.equal(fmtInt(906100).replace(/\s/g, ' '), '906 100')
})

test('signed percentage change', () => {
  assert.equal(fmtChange(100, 112.4), '+12\u202f%')
  assert.equal(fmtChange(100, 90), '−10\u202f%')
  assert.equal(fmtChange(100, 100.4), '0\u202f%')
})

test('whole band above today means probable rise', () => {
  assert.equal(verdict(fam(100, 120, 105, 140)).kind, 'up')
})

test('whole band below today means probable fall', () => {
  assert.equal(verdict(fam(100, 80, 70, 95)).kind, 'down')
})

test('band straddling today stays uncertain, with a lean', () => {
  const v = verdict(fam(100, 110, 90, 130))
  assert.equal(v.kind, 'uncertain')
  assert.match(v.lean, /hausse/)
  assert.match(verdict(fam(100, 100.5, 90, 110)).lean, /stable/)
})

test('verdict can target an intermediate year', () => {
  const f = { history: [[2024, 100]], outlook: [[2030, 120, 105, 140], [2040, 110, 80, 150]] }
  assert.equal(verdict(f, 2030).kind, 'up')
  assert.equal(verdict(f, 2040).kind, 'uncertain')
  assert.equal(verdict(f).year, 2040)
})

test('fragile families get no up or down verdict', () => {
  const f = { history: [[2024, 100]], outlook: [[2030, 50, 40, 60]], fragile: ['petite famille'] }
  assert.equal(verdict(f).kind, 'fragile')
})
