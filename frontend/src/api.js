import axios from 'axios'

const API_BASE = 'http://localhost:8080'

export async function submitMapRequest(data) {
  try {
    const response = await axios.post(`${API_BASE}/api/submit`, data, {
      headers: {
        'Content-Type': 'application/json'
      }
    })
    return response.data
  } catch (error) {
    console.error('Error submitting map request:', error)
    throw error
  }
}

export async function checkStatus(requestId) {
  try {
    const safeRequestId = requestId.replace('/', '_')
    const response = await axios.get(`${API_BASE}/api/status/${safeRequestId}`)
    return response.data
  } catch (error) {
    if (error.response && error.response.status === 404) {
      return null
    }
    console.error('Error checking status:', error)
    throw error
  }
}

export async function pollForCompletion(requestId, filename = 'map.stl', maxAttempts = 120, interval = 2000) {
  const safeRequestId = requestId.replace('/', '_')
  const url = `${API_BASE}/map/data/${encodeURIComponent(requestId)}/${encodeURIComponent(filename)}`

  for (let attempt = 0; attempt < maxAttempts; attempt++) {
    try {
      // Use GET instead of HEAD to ensure headers are read properly
      const response = await axios.get(url, {
        validateStatus: (status) => status < 500 // Don't throw on 404
      })

      if (response.status === 200) {
        const errorMsg = response.headers['x-amz-meta-error-msg']
        const stage = response.headers['x-amz-meta-processing-stage']

        if (errorMsg) {
          throw new Error(errorMsg)
        }

        // Only consider completed if no stage header (server only sets it during processing)
        if (!stage) {
          return { completed: true, url }
        }

        // Update UI with current stage
        return { completed: false, stage, url }
      }
    } catch (error) {
      if (error.message && error.message.includes('error')) {
        throw error
      }
      // 404 means still processing
    }

    await new Promise(resolve => setTimeout(resolve, interval))
  }

  throw new Error('Timeout waiting for map generation')
}

export function getSTLUrl(requestId, filename = 'map.stl') {
  return `${API_BASE}/map/data/${encodeURIComponent(requestId)}/${encodeURIComponent(filename)}`
}

