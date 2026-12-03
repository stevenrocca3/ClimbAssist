import { useEffect, useRef, useState, type ChangeEvent, type CSSProperties } from 'react'
import {
  EMPTY_MARKERS,
  parseHolds,
  reconcileMarkers,
  toggleFinishHold,
  toggleHoldSelection,
  toggleStartHold,
  type Hold,
  type RouteMarkers,
} from './holds'

import { createLatestOperation } from './latestOperation'
import { RoutePlanner } from './RoutePlanner'
import { routeNumbers, type RouteView } from './routes'
import {
  DETECTION_CONNECTION_ERROR,
  DETECTION_INVALID_RESPONSE,
  DETECTION_TIMEOUT,
  detectionError,
} from './detection'

type RouteSetupStep = 'select' | 'start' | 'finish'

const DEFAULT_API_URL = 'http://localhost:8000'
const SAMPLE_IMAGE = '/fixtures/sample-wall.png'
const SAMPLE_HOLDS = '/fixtures/sample-holds.json'
const MAX_BYTES = 10 * 1024 * 1024

function apiBaseUrl(): string {
  const configured = import.meta.env.VITE_API_URL?.trim()
  const base = configured ? configured : DEFAULT_API_URL
  return base.replace(/\/$/, '')
}

function isJpegOrPng(file: File): boolean {
  return file.type === 'image/jpeg' || file.type === 'image/png'
}

async function loadSampleHolds(signal: AbortSignal): Promise<Hold[]> {
  const response = await fetch(SAMPLE_HOLDS, { signal })
  if (!response.ok) {
    throw new Error('Sample holds are missing')
  }
  const holds = parseHolds(await response.json())
  if (!holds) {
    throw new Error('Sample holds are invalid')
  }
  return holds
}

function App() {
  const [file, setFile] = useState<File | null>(null)
  const [previewUrl, setPreviewUrl] = useState<string | null>(null)
  const [imageSrc, setImageSrc] = useState<string | null>(null)
  const [photoRatio, setPhotoRatio] = useState(1)
  const [holds, setHolds] = useState<Hold[] | null>(null)
  const [selectedHoldIds, setSelectedHoldIds] = useState<string[] | null>(null)
  const [showAllHolds, setShowAllHolds] = useState(false)
  const [markers, setMarkers] = useState<RouteMarkers>(EMPTY_MARKERS)
  const [setupStep, setSetupStep] = useState<RouteSetupStep>('select')
  const [routeView, setRouteView] = useState<RouteView | null>(null)
  const mainRef = useRef<HTMLElement>(null)
  const viewingRoute = routeView !== null
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  // Only the operation started most recently may change what the page shows.
  const [operations] = useState(createLatestOperation)

  useEffect(
    () => () => {
      operations.cancel()
      // Also covers React StrictMode's simulated unmount in development, where the state survives.
      setBusy(false)
    },
    [operations],
  )

  useEffect(() => {
    if (!previewUrl) {
      return
    }
    return () => URL.revokeObjectURL(previewUrl)
  }, [previewUrl])

  useEffect(() => {
    if (viewingRoute) mainRef.current?.scrollIntoView({ block: 'start' })
  }, [viewingRoute])

  function resetResult() {
    setShowAllHolds(false)
    setRouteView(null)
    setHolds(null)
    setSelectedHoldIds(null)
    setMarkers(EMPTY_MARKERS)
    setSetupStep('select')
    setImageSrc(null)
    setNotice(null)
  }

  function onFile(event: ChangeEvent<HTMLInputElement>) {
    const selected = event.target.files?.[0]
    if (!selected) {
      return
    }
    if (!isJpegOrPng(selected)) {
      setError('Only JPEG and PNG files are accepted.')
      event.target.value = ''
      return
    }
    if (selected.size > MAX_BYTES) {
      setError('Images must be 10 MB or smaller.')
      event.target.value = ''
      return
    }
    operations.cancel()
    setBusy(false)
    setError(null)
    setFile(selected)
    setPreviewUrl(URL.createObjectURL(selected))
    resetResult()
  }

  async function showSample(message: string, signal: AbortSignal) {
    const sample = await loadSampleHolds(signal)
    signal.throwIfAborted()
    setShowAllHolds(false)
    setRouteView(null)
    setSelectedHoldIds(null)
    setMarkers(EMPTY_MARKERS)
    setSetupStep('select')
    setHolds(sample)
    setImageSrc(SAMPLE_IMAGE)
    setNotice(message)
  }

  async function onAnalyze() {
    if (!file || !previewUrl) {
      setError('Choose a JPEG or PNG first.')
      return
    }
    const signal = operations.start()
    const timeout = AbortSignal.timeout(30000)
    const requestSignal = AbortSignal.any([signal, timeout])
    resetResult()
    setBusy(true)
    setError(null)
    try {
      const body = new FormData()
      body.append('file', file)
      const response = await fetch(`${apiBaseUrl()}/api/holds/detect`, {
        method: 'POST',
        body,
        signal: requestSignal,
      })
      if (!response.ok) {
        const message = await detectionError(response)
        requestSignal.throwIfAborted()
        setError(message)
        return
      }
      let payload: unknown
      try {
        payload = await response.json()
      } catch (failure) {
        requestSignal.throwIfAborted()
        if (!(failure instanceof SyntaxError)) throw failure
        setError(DETECTION_INVALID_RESPONSE)
        return
      }
      const detected = parseHolds(payload)
      requestSignal.throwIfAborted()
      if (!detected) {
        setError(DETECTION_INVALID_RESPONSE)
        return
      }
      setHolds(detected)
      setImageSrc(previewUrl)
      setNotice(
        detected.length === 0
          ? 'No holds found. Retake the photo.'
          : null,
      )
    } catch {
      // Replacing the photo or starting over cancels the request without an error.
      if (signal.aborted) {
        return
      }
      setError(timeout.aborted ? DETECTION_TIMEOUT : DETECTION_CONNECTION_ERROR)
    } finally {
      if (!signal.aborted) {
        setBusy(false)
      }
    }
  }

  async function onUseSample() {
    const signal = operations.start()
    setRouteView(null)
    setSelectedHoldIds(null)
    setBusy(true)
    setError(null)
    try {
      await showSample('Sample holds. These boxes are demo data, not detected from a photo.', signal)
    } catch {
      if (!signal.aborted) {
        setError('The sample holds could not be loaded.')
      }
    } finally {
      if (!signal.aborted) {
        setBusy(false)
      }
    }
  }

  function changeSelection(next: string[] | null) {
    setRouteView(null)
    setSelectedHoldIds(next)
    setMarkers((current) => reconcileMarkers(current, next))
    if (!next?.length) {
      setShowAllHolds(false)
      setSetupStep('select')
    }
  }

  function onHoldClick(holds: Hold[], holdId: string) {
    if (setupStep === 'start') {
      setMarkers((current) => toggleStartHold(current, selectedHoldIds, holdId))
    } else if (setupStep === 'finish') {
      setMarkers((current) => toggleFinishHold(current, selectedHoldIds, holdId))
    } else {
      changeSelection(toggleHoldSelection(holds, selectedHoldIds, holdId))
    }
  }

  function onStartOver() {
    operations.cancel()
    setBusy(false)
    setFile(null)
    setPreviewUrl(null)
    setError(null)
    resetResult()
    const input = document.getElementById('wall-photo')
    if (input instanceof HTMLInputElement) {
      input.value = ''
    }
  }

  const numbers = routeView ? routeNumbers(routeView.solution) : null
  const currentHold = routeView?.solution.moves[routeView.stepIndex]?.to_hold_id
  const selectedHolds = holds?.filter((hold) => selectedHoldIds?.includes(hold.id)) ?? []
  const canFilterHolds = selectedHolds.length > 0 && selectedHolds.length < (holds?.length ?? 0)
  const visibleHolds = routeView
    ? selectedHolds.filter(hold => numbers?.[hold.id])
    : setupStep !== 'select' || (canFilterHolds && !showAllHolds)
      ? selectedHolds
      : holds

  return (
    <main ref={mainRef} className={viewingRoute ? 'route-screen' : undefined}>
      <h1>ClimbAssist</h1>
      <section className="card">
        <details className="photo-source" open={!holds?.length}>
          <summary>{holds?.length ? 'Change photo' : 'Wall photo'}</summary>
          <div className="photo-controls">
            <input
              id="wall-photo"
              aria-label="Wall photo"
              aria-describedby="photo-format"
              type="file"
              accept="image/jpeg,image/png"
              capture="environment"
              onChange={onFile}
            />
            <p className="hint" id="photo-format">JPEG or PNG · Up to 10 MB</p>
            <div className="actions">
              <button type="button" onClick={onAnalyze} disabled={busy || !file}>
                {busy ? 'Working…' : 'Detect holds'}
              </button>
              <button type="button" className="text-button" onClick={onUseSample} disabled={busy}>
                Use sample wall
              </button>
            </div>
          </div>
        </details>
        {error ? <p className="error" role="alert">{error}</p> : null}

        {previewUrl && !holds ? (
          <img className="preview" src={previewUrl} alt="Selected wall" />
        ) : null}

        {holds && imageSrc ? (
          <div className="result">
            {notice ? <p className={viewingRoute ? 'hint' : 'notice'}>{viewingRoute && imageSrc === SAMPLE_IMAGE ? 'Sample wall' : notice}</p> : null}
            {holds.length > 0 && !routeView ? (
              <div className="hold-toolbar">
                <div className="setup-prompt">
                  <h2>{setupStep === 'select' ? 'Choose route holds' : setupStep === 'start' ? 'Mark the start' : 'Mark the finish'}</h2>
                  <p className="hint" id="hold-selection-help">
                    {setupStep === 'start'
                      ? 'Tap one or two holds.'
                      : setupStep === 'finish'
                        ? 'Tap one finish hold.'
                        : selectedHoldIds === null
                          ? 'Tap a hold to select its color group.'
                          : 'Tap to add or remove holds.'}
                  </p>
                </div>
                {setupStep === 'select' && canFilterHolds ? (
                  <button type="button" className="secondary" disabled={busy}
                    onClick={() => setShowAllHolds(!showAllHolds)}>
                    {showAllHolds ? 'Show selected holds' : 'Show all holds'}
                  </button>
                ) : null}
              </div>
            ) : null}
            <div className={routeView ? 'stage route-preview' : 'stage'}
              style={routeView ? { '--photo-ratio': photoRatio } as CSSProperties : undefined}>
              <img src={imageSrc} alt="Climbing wall with outlined holds"
                onLoad={({ currentTarget }) => setPhotoRatio(currentTarget.naturalWidth / currentTarget.naturalHeight)} />
              {visibleHolds?.map((hold) => (
                <button
                  type="button"
                  key={hold.id}
                  className={`hold${markers.startIds.includes(hold.id) ? ' hold-start' : ''}${markers.finishId === hold.id ? ' hold-finish' : ''}${currentHold === hold.id ? ' hold-current' : ''}`}
                  aria-label={`Hold ${hold.id}, ${hold.color}${markers.startIds.includes(hold.id) ? ', start' : ''}${markers.finishId === hold.id ? ', finish' : ''}${numbers?.[hold.id] ? `, steps ${numbers[hold.id].join(', ')}` : ''}${currentHold === hold.id ? ', current step' : ''}`}
                  aria-pressed={routeView ? undefined : setupStep === 'start'
                    ? markers.startIds.includes(hold.id)
                    : setupStep === 'finish'
                      ? markers.finishId === hold.id
                      : selectedHoldIds?.includes(hold.id) ?? false}
                  aria-describedby={routeView ? undefined : 'hold-selection-help'}
                  disabled={busy || Boolean(routeView) || (setupStep === 'finish' && markers.startIds.includes(hold.id))}
                  onClick={() => onHoldClick(holds, hold.id)}
                  style={{
                    left: `${hold.x * 100}%`,
                    top: `${hold.y * 100}%`,
                    width: `${hold.width * 100}%`,
                    height: `${hold.height * 100}%`,
                    borderColor: hold.color,
                  }}
                  title={`${hold.id} ${hold.color}`}
                >
                  <span className={hold.x > 0.6 ? 'hold-id hold-id-right' : 'hold-id'} aria-hidden="true">
                    {setupStep === 'select' && selectedHoldIds?.includes(hold.id) ? '✓ ' : ''}
                    {hold.id.replace(/^hold-/, '')}
                    {!routeView && (markers.startIds.includes(hold.id) ? ' · Start' : markers.finishId === hold.id ? ' · Finish' : '')}
                    {numbers?.[hold.id]?.some(step => step > 0) ? (
                      <span className="hold-steps">
                        {' · Step '}{numbers[hold.id].filter(step => step > 0).join(', ')}
                      </span>
                    ) : null}
                  </span>
                </button>
              ))}
            </div>
            {holds.length > 0 && setupStep === 'select' ? (
              <div className="setup-footer">
                <p className="summary" role="status">{selectedHolds.length} of {holds.length} holds selected.</p>
                {selectedHolds.length === 1 ? <p className="hint">Select another hold so the start and finish can be different.</p> : null}
                <div className="actions">
                  <button type="button" disabled={busy || selectedHolds.length < 2}
                    onClick={() => setSetupStep('start')}>Continue to start</button>
                  {selectedHoldIds !== null ? (
                    <button type="button" className="secondary" disabled={busy}
                      onClick={() => changeSelection(null)}>Clear selection</button>
                  ) : null}
                </div>
              </div>
            ) : null}
            {setupStep === 'start' ? (
              <div className="actions setup-footer">
                <button type="button" disabled={busy || markers.startIds.length === 0}
                  onClick={() => setSetupStep('finish')}>Continue to finish</button>
                <button type="button" className="secondary" disabled={busy}
                  onClick={() => setSetupStep('select')}>Back to holds</button>
              </div>
            ) : null}
            {setupStep === 'finish' ? (
              <>
                <RoutePlanner
                  key={JSON.stringify({ holds: selectedHolds, markers })}
                  holds={selectedHolds}
                  markers={markers}
                  apiUrl={apiBaseUrl()}
                  disabled={busy}
                  view={routeView}
                  onViewChange={setRouteView}
                />
                <button type="button" className={routeView ? 'text-button' : 'secondary'} disabled={busy}
                  onClick={() => {
                    setRouteView(null)
                    setSetupStep('start')
                  }}>{routeView ? 'Edit route' : 'Back to start'}</button>
              </>
            ) : null}
            <div className="actions reset-actions">
              <button type="button" className="text-button" onClick={onStartOver}>
                Start over
              </button>
            </div>
          </div>
        ) : null}
      </section>
    </main>
  )
}

export default App
