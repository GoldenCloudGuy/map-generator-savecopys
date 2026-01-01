import React, { useState, useCallback, useRef } from 'react'
import { GoogleMap, LoadScript, Autocomplete, DrawingManager } from '@react-google-maps/api'
import './MapSelector.css'

const GOOGLE_API_KEY = import.meta.env.VITE_GOOGLE_API_KEY || 'AIzaSyBn7BTGcxZuTWkiBDuWDlVCJezpAU7ax28'

const libraries = ['places', 'drawing']

const defaultCenter = {
  lat: 47.3769,
  lng: 8.5417
}

const defaultZoom = 15

export default function MapSelector({ onAreaSelected, onAddressSelected }) {
  const [map, setMap] = useState(null)
  const [autocomplete, setAutocomplete] = useState(null)
  const [selectedArea, setSelectedArea] = useState(null)
  const [address, setAddress] = useState('')
  const drawingManagerRef = useRef(null)

  const onMapLoad = useCallback((map) => {
    setMap(map)
  }, [])

  const onAutocompleteLoad = useCallback((autocomplete) => {
    setAutocomplete(autocomplete)
  }, [])

  const onPlaceChanged = useCallback(() => {
    if (autocomplete) {
      const place = autocomplete.getPlace()
      if (place.geometry) {
        const location = place.geometry.location
        const lat = location.lat()
        const lng = location.lng()
        
        setAddress(place.formatted_address || place.name)
        
        // Center map on selected place
        if (map) {
          map.setCenter({ lat, lng })
          map.setZoom(16)
        }
        
        // Calculate default area (500m x 500m)
        const degreesLon = 0.005 // ~500m at equator
        const degreesLat = 0.005
        
        const effectiveArea = {
          lonMin: lng - degreesLon,
          lonMax: lng + degreesLon,
          latMin: lat - degreesLat,
          latMax: lat + degreesLat
        }
        
        setSelectedArea(effectiveArea)
        if (onAddressSelected) {
          onAddressSelected({ address: place.formatted_address || place.name, location: { lat, lng } })
        }
        if (onAreaSelected) {
          onAreaSelected(effectiveArea)
        }
      }
    }
  }, [autocomplete, map, onAddressSelected, onAreaSelected])

  const onDrawingManagerLoad = useCallback((drawingManager) => {
    drawingManagerRef.current = drawingManager
  }, [])

  const onOverlayComplete = useCallback((e) => {
    if (e.type === 'rectangle') {
      const bounds = e.overlay.getBounds()
      const ne = bounds.getNorthEast()
      const sw = bounds.getSouthWest()
      
      const effectiveArea = {
        lonMin: sw.lng(),
        latMin: sw.lat(),
        lonMax: ne.lng(),
        latMax: ne.lat()
      }
      
      setSelectedArea(effectiveArea)
      if (onAreaSelected) {
        onAreaSelected(effectiveArea)
      }
      
      // Clear other overlays
      if (drawingManagerRef.current) {
        drawingManagerRef.current.setDrawingMode(null)
      }
    }
  }, [onAreaSelected])

  const clearSelection = useCallback(() => {
    setSelectedArea(null)
    setAddress('')
    if (drawingManagerRef.current) {
      drawingManagerRef.current.setDrawingMode(null)
    }
    // Clear all overlays
    if (map) {
      // This would require storing overlay references, simplified for now
    }
  }, [map])

  return (
    <LoadScript
      googleMapsApiKey={GOOGLE_API_KEY}
      libraries={libraries}
    >
      <div className="map-selector">
        <div className="map-controls">
          <Autocomplete
            onLoad={onAutocompleteLoad}
            onPlaceChanged={onPlaceChanged}
          >
            <input
              type="text"
              placeholder="Search for an address..."
              className="address-input"
              value={address}
              onChange={(e) => setAddress(e.target.value)}
            />
          </Autocomplete>
          {selectedArea && (
            <button onClick={clearSelection} className="clear-button">
              Clear Selection
            </button>
          )}
        </div>
        <div className="map-container">
          <GoogleMap
            mapContainerStyle={{ width: '100%', height: '100%' }}
            center={defaultCenter}
            zoom={defaultZoom}
            onLoad={onMapLoad}
            options={{
              disableDefaultUI: false,
              zoomControl: true,
              streetViewControl: false,
              mapTypeControl: true,
              fullscreenControl: true
            }}
          >
            <DrawingManager
              onLoad={onDrawingManagerLoad}
              onOverlayComplete={onOverlayComplete}
              options={{
                drawingMode: null,
                drawingControl: true,
                drawingControlOptions: {
                  position: window.google?.maps?.ControlPosition?.TOP_CENTER || 12,
                  drawingModes: [window.google?.maps?.drawing?.OverlayType?.RECTANGLE || 'rectangle']
                },
                rectangleOptions: {
                  fillColor: '#FF0000',
                  fillOpacity: 0.2,
                  strokeWeight: 2,
                  clickable: false,
                  editable: true,
                  zIndex: 1
                }
              }}
            />
          </GoogleMap>
        </div>
        {selectedArea && (
          <div className="area-info">
            <p>Selected Area:</p>
            <p>Lat: {selectedArea.latMin.toFixed(6)} to {selectedArea.latMax.toFixed(6)}</p>
            <p>Lon: {selectedArea.lonMin.toFixed(6)} to {selectedArea.lonMax.toFixed(6)}</p>
          </div>
        )}
      </div>
    </LoadScript>
  )
}

