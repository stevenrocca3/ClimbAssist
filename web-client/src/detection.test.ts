import assert from 'node:assert/strict'
import { test } from 'node:test'
import { DETECTION_UNAVAILABLE, detectionError } from './detection.ts'

test('a detector outage has a service message rather than a file-format message', async () => {
  const response = new Response(JSON.stringify({ detail: 'Local Roboflow worker unavailable' }), { status: 503 })
  assert.equal(await detectionError(response), DETECTION_UNAVAILABLE)
})

test('file validation errors keep the explanation returned by the API', async () => {
  for (const status of [400, 413, 415, 422]) {
    const response = new Response(JSON.stringify({ detail: 'Please upload a smaller PNG.' }), { status })
    assert.equal(await detectionError(response), 'Please upload a smaller PNG.')
  }
})

test('non-JSON infrastructure errors are readable and preserve the photo', async () => {
  const message = await detectionError(new Response('<html>Bad gateway</html>', { status: 502 }))
  assert.match(message, /HTTP 502/)
  assert.match(message, /photo is still selected/)
  assert.doesNotMatch(message, /JPEG|PNG/)
})
