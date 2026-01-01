import React, { useEffect, useRef, useState } from 'react'
import * as THREE from 'three'
import { STLLoader } from 'three/examples/jsm/loaders/STLLoader.js'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import './STLViewer.css'

export default function STLViewer({ stlUrl, onLoad }) {
  const mountRef = useRef(null)
  const sceneRef = useRef(null)
  const rendererRef = useRef(null)
  const controlsRef = useRef(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    if (!mountRef.current || !stlUrl) return

    // Scene setup
    const scene = new THREE.Scene()
    scene.background = new THREE.Color(0xf0f0f0)
    sceneRef.current = scene

    // Camera
    const camera = new THREE.PerspectiveCamera(
      75,
      mountRef.current.clientWidth / mountRef.current.clientHeight,
      0.1,
      1000
    )
    camera.position.set(0, 0, 5)

    // Renderer
    const renderer = new THREE.WebGLRenderer({ antialias: true })
    renderer.setSize(mountRef.current.clientWidth, mountRef.current.clientHeight)
    mountRef.current.appendChild(renderer.domElement)
    rendererRef.current = renderer

    // Controls
    const controls = new OrbitControls(camera, renderer.domElement)
    controls.enableDamping = true
    controls.dampingFactor = 0.05
    controlsRef.current = controls

    // Lighting
    const ambientLight = new THREE.AmbientLight(0xffffff, 0.6)
    scene.add(ambientLight)

    const directionalLight1 = new THREE.DirectionalLight(0xffffff, 0.8)
    directionalLight1.position.set(1, 1, 1)
    scene.add(directionalLight1)

    const directionalLight2 = new THREE.DirectionalLight(0xffffff, 0.4)
    directionalLight2.position.set(-1, -1, -1)
    scene.add(directionalLight2)

    // Load STL
    setLoading(true)
    setError(null)

    const loader = new STLLoader()
    loader.load(
      stlUrl,
      (geometry) => {
        // Center geometry
        geometry.center()
        
        // Compute bounding box for camera positioning
        const box = new THREE.Box3().setFromObject(new THREE.Mesh(geometry))
        const size = box.getSize(new THREE.Vector3())
        const center = box.getCenter(new THREE.Vector3())
        
        // Material
        const material = new THREE.MeshStandardMaterial({
          color: 0x888888,
          metalness: 0.3,
          roughness: 0.7
        })

        // Mesh
        const mesh = new THREE.Mesh(geometry, material)
        scene.add(mesh)

        // Position camera to view entire model
        const maxDim = Math.max(size.x, size.y, size.z)
        const distance = maxDim * 2
        camera.position.set(
          center.x + distance * 0.7,
          center.y + distance * 0.7,
          center.z + distance * 0.7
        )
        camera.lookAt(center)
        controls.target.copy(center)
        controls.update()

        setLoading(false)
        if (onLoad) {
          onLoad()
        }
      },
      (progress) => {
        // Progress callback
        if (progress.total > 0) {
          const percent = (progress.loaded / progress.total) * 100
          console.log(`Loading: ${percent.toFixed(2)}%`)
        }
      },
      (err) => {
        console.error('Error loading STL:', err)
        setError('Failed to load STL file')
        setLoading(false)
      }
    )

    // Animation loop
    const animate = () => {
      requestAnimationFrame(animate)
      controls.update()
      renderer.render(scene, camera)
    }
    animate()

    // Handle resize
    const handleResize = () => {
      if (!mountRef.current) return
      camera.aspect = mountRef.current.clientWidth / mountRef.current.clientHeight
      camera.updateProjectionMatrix()
      renderer.setSize(mountRef.current.clientWidth, mountRef.current.clientHeight)
    }
    window.addEventListener('resize', handleResize)

    // Cleanup
    return () => {
      window.removeEventListener('resize', handleResize)
      if (mountRef.current && renderer.domElement && mountRef.current.contains(renderer.domElement)) {
        mountRef.current.removeChild(renderer.domElement)
      }
      renderer.dispose()
      // Clean up scene
      scene.traverse((object) => {
        if (object instanceof THREE.Mesh) {
          object.geometry?.dispose()
          if (Array.isArray(object.material)) {
            object.material.forEach(m => m.dispose())
          } else {
            object.material?.dispose()
          }
        }
      })
    }
  }, [stlUrl, onLoad])

  if (!stlUrl) {
    return (
      <div className="stl-viewer">
        <div className="stl-viewer-placeholder">
          <p>No STL file to display</p>
        </div>
      </div>
    )
  }

  return (
    <div className="stl-viewer">
      {loading && (
        <div className="stl-viewer-loading">
          <p>Loading STL file...</p>
        </div>
      )}
      {error && (
        <div className="stl-viewer-error">
          <p>{error}</p>
        </div>
      )}
      <div ref={mountRef} className="stl-viewer-canvas" />
      <div className="stl-viewer-controls">
        <p>Use mouse to rotate, zoom, and pan</p>
      </div>
    </div>
  )
}

