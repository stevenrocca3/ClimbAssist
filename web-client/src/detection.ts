export const DETECTION_UNAVAILABLE = 'Hold detection is unavailable right now. Your photo is still selected. Try again after the detection service starts, or choose Use sample wall.'
export const DETECTION_CONNECTION_ERROR = 'Could not connect to hold detection. Your photo is still selected. Check the connection and try again, or choose Use sample wall.'
export const DETECTION_TIMEOUT = 'Hold detection timed out. Your photo is still selected. Please try again.'
export const DETECTION_INVALID_RESPONSE = 'The detection service returned invalid hold data. Your photo is still selected. Please try again.'

export async function detectionError(response: Response): Promise<string> {
  if (response.status === 503) return DETECTION_UNAVAILABLE
  // Keep infrastructure failures separate from file-validation messages.
  if (response.status >= 500) return `Hold detection failed (HTTP ${response.status}). Your photo is still selected. Please try again.`
  try {
    const payload: unknown = await response.json()
    if (typeof payload === 'object' && payload !== null) {
      const body = payload as Record<string, unknown>
      if (typeof body.detail === 'string' && body.detail.trim()) return body.detail
      if (typeof body.error === 'string' && body.error.trim()) return body.error
    }
  } catch { /* A proxy can return a non-JSON error page. */ }
  return `Hold detection failed (HTTP ${response.status}). Your photo is still selected. Please try again.`
}
