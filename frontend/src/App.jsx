import React, { useState, useCallback, useEffect } from 'react'
import MapSelector from './components/MapSelector'
import STLViewer from './components/STLViewer'
import { submitMapRequest, pollForCompletion, getSTLUrl } from './api'
import './App.css'

function generateRequestId(address) {
  const timestamp = Date.now().toString(36)
  const random = Math.random().toString(36).substring(2, 9)
  return `${timestamp}${random}/${address}`
}

export default function App() {
  const [selectedArea, setSelectedArea] = useState(null)
  const [address, setAddress] = useState('')
  const [requestId, setRequestId] = useState(null)
  const [status, setStatus] = useState(null) // 'idle', 'submitting', 'processing', 'completed', 'error'
  const [stlUrl, setStlUrl] = useState(null)
  const [error, setError] = useState(null)
  const [processingStage, setProcessingStage] = useState(null)

  const handleAreaSelected = useCallback((area) => {
    setSelectedArea(area)
  }, [])

  const handleAddressSelected = useCallback((data) => {
    setAddress(data.address)
  }, [])

  const handleGenerateMap = useCallback(async () => {
    if (!selectedArea || !address) {
      setError('Please select an area on the map')
      return
    }

    setError(null)
    setStatus('submitting')
    setStlUrl(null)

    try {
      // Generate request ID
      const newRequestId = generateRequestId(address)
      setRequestId(newRequestId)

      // Calculate diameter (approximate)
      const latDiff = selectedArea.latMax - selectedArea.latMin
      const lonDiff = selectedArea.lonMax - selectedArea.lonMin
      // Rough conversion: 1 degree ≈ 111km
      const latMeters = latDiff * 111000
      const lonMeters = lonDiff * 111000 * Math.cos((selectedArea.latMin + selectedArea.latMax) / 2 * Math.PI / 180)
      const diameter = Math.max(latMeters, lonMeters)

      // Default settings
      const requestData = {
        requestId: newRequestId,
        effectiveArea: selectedArea,
        scale: 2400,
        diameter: Math.round(diameter),
        size: 17.0
      }

      // Submit request
      await submitMapRequest(requestData)
      setStatus('processing')

      // Poll for completion
      try {
        while (true) {
          const result = await pollForCompletion(newRequestId, 'map.stl')
          if (result.completed) {
            setStlUrl(result.url)
            setStatus('completed')
            setProcessingStage(null)
            break
          } else {
            setProcessingStage(result.stage || 'Processing...')
          }
        }
      } catch (pollError) {
        console.error('Polling error:', pollError)
        setError(pollError.message || 'Failed to generate map')
        setStatus('error')
        setProcessingStage(null)
      }
    } catch (err) {
      console.error('Submission error:', err)
      setError(err.response?.data?.error || err.message || 'Failed to submit map request')
      setStatus('error')
    }
  }, [selectedArea, address])

  return (
    <div className="app">
      <header className="app-header">
        <h1>Touch Mapper</h1>
        <p>Generate 3D tactile maps from OpenStreetMap data</p>
      </header>
      
      <div className="app-content">
        <div className="app-left">
          <MapSelector
            onAreaSelected={handleAreaSelected}
            onAddressSelected={handleAddressSelected}
          />
          <div className="action-panel">
            <button
              onClick={handleGenerateMap}
              disabled={!selectedArea || !address || status === 'submitting' || status === 'processing'}
              className="generate-button"
            >
              {status === 'submitting' && 'Submitting...'}
              {status === 'processing' && 'Processing...'}
              {status !== 'submitting' && status !== 'processing' && 'Generate Map'}
            </button>
            {error && (
              <div className="error-message">
                {error}
              </div>
            )}
            {status === 'processing' && processingStage && (
              <div className="status-message">
                Stage: {processingStage}
              </div>
            )}
          </div>
        </div>
        
        <div className="app-right">
          {stlUrl ? (
            <STLViewer stlUrl={stlUrl} />
          ) : (
            <div className="viewer-placeholder">
              <p>Generated map will appear here</p>
              {status === 'processing' && (
                <p className="processing-hint">Processing map... This may take a few minutes.</p>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

