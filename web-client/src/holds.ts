export type Hold = {
  id: string
  color: string
  x: number
  y: number
  width: number
  height: number
}

// A null selection means the next click chooses a color group. An empty array
// means the user removed every hold and can keep adjusting individual holds.
export function toggleHoldSelection(
  holds: Hold[],
  selectedIds: string[] | null,
  holdId: string,
): string[] | null {
  const clickedHold = holds.find((hold) => hold.id === holdId)
  if (!clickedHold) {
    return selectedIds
  }
  if (selectedIds === null) {
    return holds.filter((hold) => hold.color === clickedHold.color).map((hold) => hold.id)
  }
  if (selectedIds.includes(holdId)) {
    return selectedIds.filter((id) => id !== holdId)
  }
  return [...selectedIds, holdId]
}

export type RouteMarkers = {
  startIds: string[]
  finishId: string | null
}

export const EMPTY_MARKERS: RouteMarkers = { startIds: [], finishId: null }
export const MAX_START_HOLDS = 2

// Markers only make sense on holds that are part of the selected route.
export function reconcileMarkers(
  markers: RouteMarkers,
  selectedIds: string[] | null,
): RouteMarkers {
  const selected = new Set(selectedIds ?? [])
  const startIds = markers.startIds.filter((id) => selected.has(id))
  const finishId = markers.finishId !== null && selected.has(markers.finishId) ? markers.finishId : null
  if (startIds.length === markers.startIds.length && finishId === markers.finishId) {
    return markers
  }
  return { startIds, finishId }
}

// Tapping a start hold again unmarks it. A third start hold is ignored, and a
// hold that was the finish becomes a start instead of being both.
export function toggleStartHold(
  markers: RouteMarkers,
  selectedIds: string[] | null,
  holdId: string,
): RouteMarkers {
  if (!selectedIds?.includes(holdId)) {
    return markers
  }
  if (markers.startIds.includes(holdId)) {
    return { ...markers, startIds: markers.startIds.filter((id) => id !== holdId) }
  }
  if (markers.startIds.length >= MAX_START_HOLDS) {
    return markers
  }
  return {
    startIds: [...markers.startIds, holdId],
    finishId: markers.finishId === holdId ? null : markers.finishId,
  }
}

// There is one finish hold: tapping another moves it, tapping it again clears it.
export function toggleFinishHold(
  markers: RouteMarkers,
  selectedIds: string[] | null,
  holdId: string,
): RouteMarkers {
  if (!selectedIds?.includes(holdId)) {
    return markers
  }
  if (markers.finishId === holdId) {
    return { ...markers, finishId: null }
  }
  return {
    startIds: markers.startIds.filter((id) => id !== holdId),
    finishId: holdId,
  }
}

export function hasStartAndFinish(markers: RouteMarkers): boolean {
  return markers.startIds.length > 0 && markers.finishId !== null
}

function isFraction(value: unknown): value is number {
  return typeof value === 'number' && Number.isFinite(value) && value >= 0 && value <= 1
}

function isHold(value: unknown): value is Hold {
  if (typeof value !== 'object' || value === null) {
    return false
  }
  const hold = value as Record<string, unknown>
  if (
    typeof hold.id !== 'string' ||
    typeof hold.color !== 'string' ||
    !isFraction(hold.x) ||
    !isFraction(hold.y) ||
    !isFraction(hold.width) ||
    !isFraction(hold.height)
  ) {
    return false
  }
  return hold.x + hold.width <= 1 && hold.y + hold.height <= 1
}

export function parseHolds(value: unknown): Hold[] | null {
  if (typeof value !== 'object' || value === null) {
    return null
  }
  const body = value as Record<string, unknown>
  if (!Array.isArray(body.holds) || !body.holds.every(isHold)) {
    return null
  }
  return body.holds
}
