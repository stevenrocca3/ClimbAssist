import { useEffect, useState } from 'react'
import { hasStartAndFinish, type Hold, type RouteMarkers } from './holds'
import { createLatestOperation } from './latestOperation'
import { isAlternativeAtStep, parseRouteResult, routeError, type RouteRequest, type RouteView } from './routes'

type Props = {
  holds: Hold[]
  markers: RouteMarkers
  apiUrl: string
  disabled: boolean
  view: RouteView | null
  onViewChange: (view: RouteView | null) => void
}

export function RoutePlanner({ holds, markers, apiUrl, disabled, view, onViewChange }: Props) {
  const [operations] = useState(createLatestOperation)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [message, setMessage] = useState<string | null>(null)

  useEffect(() => () => operations.cancel(), [operations])

  async function generate(alternative: boolean) {
    if (!markers.finishId || !hasStartAndFinish(markers)) return
    const request: RouteRequest = {
      holds, start_ids: markers.startIds, finish_id: markers.finishId, max_reach: 0.35,
    }
    const signal = operations.start()
    const timeout = AbortSignal.timeout(8000)
    setBusy(true)
    setError(null)
    setMessage(null)
    if (!alternative) onViewChange(null)
    try {
      const response = await fetch(`${apiUrl}/api/routes/${alternative ? 'alternative' : 'solve'}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        signal: AbortSignal.any([signal, timeout]),
        body: JSON.stringify(alternative && view ? {
          ...request,
          moves: view.solution.moves.map(({ limb, to_hold_id }) => ({ limb, to_hold_id })),
          step_index: view.stepIndex,
        } : request),
      })
      if (!response.ok) {
        const message = await routeError(response)
        signal.throwIfAborted()
        setError(message)
        return
      }
      const result = parseRouteResult(await response.json(), request)
      signal.throwIfAborted()
      if (!result) {
        setError('The route service returned an incomplete or invalid sequence. Please try again.')
        return
      }
      if (alternative && view && result.status === 'solved'
        && !isAlternativeAtStep(view.solution.moves, result.moves, view.stepIndex)) {
        setError('The alternative did not preserve the earlier steps or change this move. Your original route is unchanged.')
        return
      }
      setMessage(result.message)
      if (result.status === 'solved') {
        onViewChange({ solution: result, stepIndex: alternative && view ? view.stepIndex : 0 })
      }
    } catch {
      if (!signal.aborted) setError(timeout.aborted
        ? 'The request timed out. Try again with fewer selected holds.'
        : 'Could not reach the route service. Check the server connection and try again.')
    } finally {
      if (!signal.aborted) setBusy(false)
    }
  }

  const move = view?.solution.moves[view.stepIndex]
  return (
    <section className="route-planner" aria-label="Route solution">
      <h2>Suggested route</h2>
      <p className="hint">Plans hand placements from this photo using a simple distance model. Feet and personal reach are not modeled.</p>
      <button type="button" onClick={() => generate(false)} disabled={disabled || busy || holds.length > 80 || !hasStartAndFinish(markers)}>
        {busy ? 'Planning…' : 'Generate route'}
      </button>
      {holds.length > 80 ? <p className="hint">Select at most 80 holds for route generation.</p> : null}
      {error ? <p className="error" role="alert">{error}</p> : null}
      {message ? <p className="notice" role="status">{message}</p> : null}
      {view && move ? (
        <>
          <p className="hint">Start: left hand on {view.solution.initial_hands.left_hand}; right hand on {view.solution.initial_hands.right_hand}. Start holds are numbered 0.</p>
          <div className="current-move" role="status" aria-live="polite">
            <strong>Step {view.stepIndex + 1} of {view.solution.moves.length}: {move.description}</strong>
            <p>{move.positioning_tip}</p>
          </div>
          <div className="actions" aria-label="Step navigation">
            <button type="button" className="secondary" disabled={busy || view.stepIndex === 0}
              onClick={() => onViewChange({ ...view, stepIndex: view.stepIndex - 1 })}>Previous step</button>
            <button type="button" className="secondary" disabled={busy || view.stepIndex === view.solution.moves.length - 1}
              onClick={() => onViewChange({ ...view, stepIndex: view.stepIndex + 1 })}>Next step</button>
            <button type="button" className="secondary" disabled={busy || disabled}
              onClick={() => generate(true)}>Try another move</button>
          </div>
          <p className="hint">Server planning time: {view.solution.elapsed_ms.toFixed(1)} ms.</p>
          <details>
            <summary>All steps</summary>
            <ol className="route-steps">
              {view.solution.moves.map((step, index) => (
                <li key={index}>
                  <button type="button" className="secondary" aria-current={index === view.stepIndex ? 'step' : undefined}
                    disabled={busy} onClick={() => onViewChange({ ...view, stepIndex: index })}>
                    Step {index + 1}: {step.description}
                  </button>
                </li>
              ))}
            </ol>
          </details>
        </>
      ) : null}
    </section>
  )
}
