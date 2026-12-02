import assert from 'node:assert/strict'
import { test } from 'node:test'
import { isAlternativeAtStep, parseRouteResult, routeNumbers, type RouteRequest, type RouteResult } from './routes.ts'

const request: RouteRequest = {
  holds: [
    { id: 'start', color: 'blue', x: 0.1, y: 0.4, width: 0.04, height: 0.04 },
    { id: 'finish', color: 'blue', x: 0.3, y: 0.4, width: 0.04, height: 0.04 },
  ],
  start_ids: ['start'], finish_id: 'finish', max_reach: 0.35,
}
const solution: RouteResult = {
  status: 'solved', message: 'Complete sequence.',
  initial_hands: { left_hand: 'start', right_hand: 'start' },
  moves: [{
    limb: 'right_hand', from_hold_id: 'start', to_hold_id: 'finish',
    description: 'Right hand to finish.', positioning_tip: 'Keep your body below the supporting hand.',
  }],
  elapsed_ms: 0.5, explored_states: 2, model: 'two-hand image-space reach model',
}

test('accepts a complete response and numbers starts and movements separately from IDs', () => {
  assert.deepEqual(parseRouteResult(solution, request), solution)
  assert.deepEqual({ ...routeNumbers(solution) }, { start: [0], finish: [1] })
})

test('does not display a partial, off-route, or inconsistent sequence', () => {
  const invalid = [
    { ...solution, moves: [] },
    { ...solution, initial_hands: { left_hand: 'finish', right_hand: 'start' } },
    { ...solution, moves: [{ ...solution.moves[0], to_hold_id: 'missing' }] },
    { ...solution, moves: [{ ...solution.moves[0], from_hold_id: 'wrong' }] },
    { ...solution, moves: [{ ...solution.moves[0], limb: 'left_foot' }] },
    { ...solution, moves: [{ ...solution.moves[0], positioning_tip: '' }] },
    { ...solution, moves: [...solution.moves, ...solution.moves] },
    { ...solution, elapsed_ms: Infinity },
    { ...solution, status: 'unknown' },
  ]
  for (const result of invalid) assert.equal(parseRouteResult(result, request), null)
})

test('accepts empty no-solution and no-alternative results but rejects partial moves', () => {
  for (const status of ['no_solution', 'no_alternative', 'limit_reached']) {
    const result = { ...solution, status, moves: [] }
    assert.ok(parseRouteResult(result, request))
    assert.equal(parseRouteResult({ ...result, moves: solution.moves }, request), null)
  }
})

test('collects every visit number when both hands use the same hold', () => {
  const repeated = { ...solution, moves: [...solution.moves, { ...solution.moves[0], limb: 'left_hand' as const }] }
  assert.deepEqual(routeNumbers(repeated).finish, [1, 2])
})

test('hold IDs cannot interfere with object property names', () => {
  const numbers = routeNumbers({
    ...solution,
    initial_hands: { left_hand: '__proto__', right_hand: '__proto__' },
    moves: [{ ...solution.moves[0], to_hold_id: 'constructor' }],
  })
  assert.deepEqual(numbers['__proto__'], [0])
  assert.deepEqual(numbers['constructor'], [1])
})

test('an alternative must preserve earlier moves and change the requested move', () => {
  const original = [solution.moves[0], { ...solution.moves[0], limb: 'left_hand' as const }]
  const replacement = [original[0], { ...original[1], to_hold_id: 'another' }]
  assert.equal(isAlternativeAtStep(original, replacement, 1), true)
  assert.equal(isAlternativeAtStep(original, original, 1), false)
  assert.equal(isAlternativeAtStep(original, replacement, 0), false)
  assert.equal(isAlternativeAtStep(original, replacement, 2), false)
  assert.equal(isAlternativeAtStep(original, [], 0), false)
})
