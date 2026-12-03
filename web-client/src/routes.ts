import type { Hold } from './holds'

export type Limb = 'left_hand' | 'right_hand'
export type RouteMove = {
  limb: Limb
  from_hold_id: string
  to_hold_id: string
  description: string
  positioning_tip: string
}
export type RouteRequest = {
  holds: Hold[]
  start_ids: string[]
  finish_id: string
  max_reach?: number
}
export type RouteResult = {
  status: 'solved' | 'no_solution' | 'no_alternative' | 'limit_reached'
  message: string
  initial_hands: Record<Limb, string>
  moves: RouteMove[]
  elapsed_ms: number
  explored_states: number
  model: string
}
export type RouteView = { solution: RouteResult; stepIndex: number }

function record(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null
}

// Refuse incomplete or inconsistent responses instead of displaying partial guidance.
export function parseRouteResult(value: unknown, request: RouteRequest): RouteResult | null {
  if (!record(value) || !record(value.initial_hands) || !Array.isArray(value.moves)) return null
  if (!['solved', 'no_solution', 'no_alternative', 'limit_reached'].includes(String(value.status))) return null
  if (typeof value.message !== 'string' || typeof value.model !== 'string') return null
  if (typeof value.elapsed_ms !== 'number' || !Number.isFinite(value.elapsed_ms) || value.elapsed_ms < 0) return null
  if (!Number.isInteger(value.explored_states) || Number(value.explored_states) < 0) return null

  const ids = new Set(request.holds.map((hold) => hold.id))
  const initialHands = value.initial_hands
  const starts = request.holds.filter((hold) => request.start_ids.includes(hold.id))
  if (starts.length === 0) return null
  const left = starts.find((hold) => hold.id === initialHands.left_hand)
  const right = starts.find((hold) => hold.id === initialHands.right_hand)
  if (!left || !right || (starts.length === 2 && left.id === right.id)) return null
  if (left.x + left.width / 2 > right.x + right.width / 2) return null
  const hands: Record<Limb, string> = { left_hand: left.id, right_hand: right.id }
  if (value.status !== 'solved') return value.moves.length === 0 ? value as RouteResult : null
  if (value.moves.length === 0 || value.moves.length > 200) return null

  for (const move of value.moves) {
    if (Object.values(hands).includes(request.finish_id)) return null
    if (!record(move) || (move.limb !== 'left_hand' && move.limb !== 'right_hand')) return null
    if (move.from_hold_id !== hands[move.limb] || typeof move.to_hold_id !== 'string') return null
    if (!ids.has(move.to_hold_id) || move.from_hold_id === move.to_hold_id) return null
    if (typeof move.description !== 'string' || !move.description.trim()) return null
    if (typeof move.positioning_tip !== 'string' || !move.positioning_tip.trim()) return null
    hands[move.limb] = move.to_hold_id
  }
  return Object.values(hands).includes(request.finish_id) ? value as RouteResult : null
}

export function routeNumbers(solution: RouteResult): Record<string, number[]> {
  const numbers: Record<string, number[]> = Object.create(null)
  for (const id of Object.values(solution.initial_hands)) numbers[id] = [0]
  solution.moves.forEach((move, index) => {
    (numbers[move.to_hold_id] ??= []).push(index + 1)
  })
  return numbers
}

export function isAlternativeAtStep(original: RouteMove[], replacement: RouteMove[], index: number): boolean {
  if (index < 0 || index >= original.length || index >= replacement.length) return false
  const same = (a: RouteMove, b: RouteMove) => a.limb === b.limb && a.to_hold_id === b.to_hold_id
  return original.slice(0, index).every((move, i) => same(move, replacement[i]))
    && !same(original[index], replacement[index])
}

export async function routeError(response: Response): Promise<string> {
  try {
    const body: unknown = await response.json()
    if (record(body)) {
      if (typeof body.detail === 'string') return body.detail
      if (Array.isArray(body.detail)) {
        const messages = body.detail.filter(record).map((item) => item.msg).filter((msg) => typeof msg === 'string')
        if (messages.length > 0) return messages.join(' ')
      }
    }
  } catch { /* An upstream error may not be JSON. */ }
  return `The route service returned an error (${response.status}). Please try again.`
}
