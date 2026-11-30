import { test } from 'node:test'
import assert from 'node:assert/strict'
import { profileOf, houseOf, rankJobs } from '../src/voie-score.js'

const columns = ['code', 'label', 'sub', 'riasec', 'riasec2', 'interests', 'cadre', 'salary', 'cdi', 'saturday', 'people', 'group']
const row = (code, label, r, r2, interests = [], cadre = 0, salary = null, cdi = null, saturday = null, people = null, group = null) => [code, label, 'X', r, r2, interests, cadre, salary, cdi, saturday, people, group ?? code]
const data = {
  columns,
  interests: [[9, "J'aime être au contact de la nature"], [15, "J'aime manier les chiffres"], [17, "J'aime m'occuper des animaux"]],
  jobs: [
    row('A1501', 'Soigneur animalier', 'R', 'S', [9, 17], 0, 1700, 0.7, 0.6),
    row('M1203', 'Comptable', 'C', 'I', [15], 0, 2100, 0.85, 0.05),
    row('M1811', 'Data engineer', 'I', 'C', [15], 1, 3200, 0.8, 0.2),
    row('E1205', 'Graphiste', 'A', '', [], 0, 1900, 0.5, 0.2),
  ],
}

test('the profile counts the chosen situations, letter by letter', () => {
  assert.deepEqual(profileOf(['R', 'R', 'S', 'I']), { R: 2, I: 1, A: 0, S: 1, E: 0, C: 0 })
})

test('house: main type, plus a second one when close', () => {
  assert.deepEqual(houseOf({ R: 4, I: 1, A: 0, S: 3, E: 0, C: 0 }), ['R', 'S'])
  assert.deepEqual(houseOf({ R: 4, I: 1, A: 0, S: 1, E: 0, C: 0 }), ['R'])
})

test('a nature and animals lover gets the animal keeper, not the accountant', () => {
  const ranked = rankJobs(data, { profile: profileOf(['R', 'R', 'S']), cards: { 9: 1, 17: 1, 15: -1 } })
  assert.equal(ranked[0].code, 'A1501')
  assert.equal(ranked.at(-1).code === 'A1501', false)
  assert.ok(ranked[0].reasons.some((r) => /animaux/.test(r)), ranked[0].reasons.join(' | '))
})

test('a numbers person gets accountant and data engineer first', () => {
  const ranked = rankJobs(data, { profile: profileOf(['C', 'I', 'C', 'I']) })
  assert.deepEqual(ranked.slice(0, 2).map((j) => j.code).sort(), ['M1203', 'M1811'])
})

test('priorities move jobs: short studies push cadre jobs down, pay pushes them up', () => {
  const profile = profileOf(['I', 'C'])
  const short = rankJobs(data, { profile, priorities: { studies: 'short' } }).map((j) => j.code)
  const pay = rankJobs(data, { profile, priorities: { salary: 2 } }).map((j) => j.code)
  assert.ok(short.indexOf('M1811') > short.indexOf('M1203'))
  assert.equal(pay[0], 'M1811')
  assert.ok(rankJobs(data, { profile, priorities: { salary: 2 } })[0].reasons.some((r) => /3\D?200 €/.test(r)))
})

test('the future priority uses the trend given for each job', () => {
  const profile = profileOf(['I', 'C'])
  const trend = (job) => (job.code === 'M1203' ? -0.2 : 0.1)
  const ranked = rankJobs(data, { profile, priorities: { future: 2 }, trend })
  assert.equal(ranked[0].code, 'M1811')
})

test('a two-type profile prefers jobs matching both types over single-type jobs', () => {
  const d = { columns, interests: [], jobs: [row('X1', 'Maçon', 'R', ''), row('X2', 'Moniteur d\'escalade', 'R', 'S')] }
  const ranked = rankJobs(d, { profile: profileOf(['R', 'R', 'S']) })
  assert.equal(ranked[0].code, 'X2')
})

test('ties go to jobs with more people, and at most two jobs per group', () => {
  const d = { columns, interests: [], jobs: [
    row('I1', 'Vulcanologue', 'I', '', [], 1, null, null, null, 300, 'G1'),
    row('I2', 'Glaciologue', 'I', '', [], 1, null, null, null, 200, 'G1'),
    row('I3', 'Sismologue', 'I', '', [], 1, null, null, null, 250, 'G1'),
    row('I4', 'Chargé d\'études', 'I', '', [], 1, null, null, null, 40000, 'G2'),
  ] }
  const ranked = rankJobs(d, { profile: profileOf(['I', 'I']) })
  assert.equal(ranked[0].code, 'I4')
  assert.equal(ranked.filter((j) => j.group === 'G1').length, 2)
})
