import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'
import {
  EMPTY_MARKERS,
  hasStartAndFinish,
  parseHolds,
  reconcileMarkers,
  toggleFinishHold,
  toggleHoldSelection,
  toggleStartHold,
} from './holds.ts'

const inside = {
  id: 'h1',
  color: 'yellow',
  x: 0.42,
  y: 0.83,
  width: 0.09,
  height: 0.06,
}

test('keeps a hold whose box stays inside the photo', () => {
  assert.deepEqual(parseHolds({ holds: [inside] }), [inside])
})

test('keeps an empty hold list so the page can ask for a retake', () => {
  assert.deepEqual(parseHolds({ holds: [] }), [])
})

test('rejects a box that starts past the right edge', () => {
  const holds = parseHolds({
    holds: [{ ...inside, id: 'bad', x: 1.2 }],
  })
  assert.equal(holds, null)
})

test('rejects a box that extends past the photo', () => {
  const holds = parseHolds({
    holds: [{ ...inside, id: 'bad', x: 0.95, width: 0.1 }],
  })
  assert.equal(holds, null)
})

test('rejects a negative coordinate', () => {
  const holds = parseHolds({
    holds: [{ ...inside, id: 'bad', y: -0.1 }],
  })
  assert.equal(holds, null)
})

test('reads the checked-in sample wall', () => {
  const body = JSON.parse(
    readFileSync(new URL('../public/fixtures/sample-holds.json', import.meta.url), 'utf8'),
  )
  const holds = parseHolds(body)
  assert.ok(holds)
  assert.equal(holds.length, 10)
})

const routeHolds = [
  { ...inside, id: 'yellow-1' },
  { ...inside, id: 'yellow-2' },
  { ...inside, id: 'blue-1', color: 'blue' },
  { ...inside, id: 'blue-2', color: 'blue' },
]

test('the first click selects all holds of the clicked color', () => {
  assert.deepEqual(toggleHoldSelection(routeHolds, null, 'yellow-1'), ['yellow-1', 'yellow-2'])
  assert.deepEqual(toggleHoldSelection(routeHolds, null, 'blue-1'), ['blue-1', 'blue-2'])
})

test('clicking a selected hold removes only that hold', () => {
  const selected = ['yellow-1', 'yellow-2']
  assert.deepEqual(toggleHoldSelection(routeHolds, selected, 'yellow-1'), ['yellow-2'])
  assert.deepEqual(selected, ['yellow-1', 'yellow-2'])
})

test('manual corrections can add just one hold of another color', () => {
  const selected = ['yellow-1', 'yellow-2']
  assert.deepEqual(toggleHoldSelection(routeHolds, selected, 'blue-1'), [
    'yellow-1', 'yellow-2', 'blue-1',
  ])
  assert.deepEqual(selected, ['yellow-1', 'yellow-2'])
})

test('removing every hold keeps individual selection active', () => {
  const selected = toggleHoldSelection(routeHolds, ['yellow-1'], 'yellow-1')
  assert.deepEqual(selected, [])
  assert.deepEqual(toggleHoldSelection(routeHolds, selected, 'blue-1'), ['blue-1'])
})

test('unknown IDs and empty detection results leave the selection unchanged', () => {
  const selected = ['yellow-1']
  assert.equal(toggleHoldSelection(routeHolds, selected, 'missing'), selected)
  assert.equal(toggleHoldSelection(routeHolds, null, 'missing'), null)
  assert.equal(toggleHoldSelection([], null, 'missing'), null)
})

const route = ['a', 'b', 'c', 'd']

test('marks up to two start holds and ignores a third', () => {
  let markers = toggleStartHold(EMPTY_MARKERS, route, 'a')
  markers = toggleStartHold(markers, route, 'b')
  markers = toggleStartHold(markers, route, 'c')
  assert.deepEqual(markers.startIds, ['a', 'b'])
})

test('tapping a start hold again unmarks it', () => {
  const markers = toggleStartHold({ startIds: ['a', 'b'], finishId: null }, route, 'a')
  assert.deepEqual(markers.startIds, ['b'])
})

test('only holds in the selected route can be marked', () => {
  assert.equal(toggleStartHold(EMPTY_MARKERS, route, 'z'), EMPTY_MARKERS)
  assert.equal(toggleFinishHold(EMPTY_MARKERS, null, 'a'), EMPTY_MARKERS)
})

test('there is one finish hold that moves or clears', () => {
  let markers = toggleFinishHold(EMPTY_MARKERS, route, 'c')
  markers = toggleFinishHold(markers, route, 'd')
  assert.equal(markers.finishId, 'd')
  markers = toggleFinishHold(markers, route, 'd')
  assert.equal(markers.finishId, null)
})

test('a hold cannot be both start and finish', () => {
  const asFinish = toggleFinishHold({ startIds: ['a'], finishId: null }, route, 'a')
  assert.deepEqual(asFinish, { startIds: [], finishId: 'a' })
  const asStart = toggleStartHold({ startIds: [], finishId: 'a' }, route, 'a')
  assert.deepEqual(asStart, { startIds: ['a'], finishId: null })
})

test('markers are dropped when their hold leaves the selection', () => {
  const markers = { startIds: ['a', 'b'], finishId: 'c' }
  assert.deepEqual(reconcileMarkers(markers, ['a', 'c']), { startIds: ['a'], finishId: 'c' })
  assert.deepEqual(reconcileMarkers(markers, null), EMPTY_MARKERS)
  assert.equal(reconcileMarkers(markers, route), markers)
})

test('a route needs a start hold and a finish hold', () => {
  assert.equal(hasStartAndFinish(EMPTY_MARKERS), false)
  assert.equal(hasStartAndFinish({ startIds: ['a'], finishId: null }), false)
  assert.equal(hasStartAndFinish({ startIds: [], finishId: 'c' }), false)
  assert.equal(hasStartAndFinish({ startIds: ['a'], finishId: 'c' }), true)
})
