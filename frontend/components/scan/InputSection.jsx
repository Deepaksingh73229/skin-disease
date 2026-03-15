'use client'

import React, { useRef, useState, useCallback, useEffect } from 'react'
import { useSession } from 'next-auth/react'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Separator } from '@/components/ui/separator'
import {
  UploadCloud, Camera, FileImage, X, ScanSearch,
  FlipHorizontal, Loader2, AlertCircle, CheckCircle2,
  RefreshCw, ShieldCheck,
} from 'lucide-react'

import { predictSkinDisease } from '@/services/operations/predictAPI'
import { searchNearbyHospitals } from '@/services/operations/hospitalAPI'

// ---------------------------------------------------------------------------
// Types (JSDoc for IDE support without TypeScript)
// ---------------------------------------------------------------------------
/**
 * @typedef {Object} AnalysisResult  – shape returned by /api/v1/predict
 * @property {{ condition: string, confidence: number }} top_prediction
 * @property {{ condition: string, confidence: number }[]} alternatives
 * @property {Record<string, number>} raw_scores
 * @property {string} message
 */

/**
 * @typedef {Object} HospitalsResult – shape returned by /api/v1/hospitals
 * @property {string} disease
 * @property {number} total
 * @property {Array}  hospitals
 */

// ---------------------------------------------------------------------------
// Constants
// ---------------------------------------------------------------------------
const ACCEPTED_MIME = 'image/jpeg,image/png,image/webp'
const MAX_BYTES = 20 * 1024 * 1024   // 20 MB

/** Fake scan steps — purely cosmetic while the real request is in-flight */
const SCAN_STEPS = [
  { progress: 12, text: 'Preparing image…' },
  { progress: 30, text: 'Isolating visual features…' },
  { progress: 55, text: 'Running convolutional neural network…' },
  { progress: 75, text: 'Matching dermatological patterns…' },
  { progress: 90, text: 'Finalising diagnosis…' },
]

// ---------------------------------------------------------------------------
// Tiny helpers
// ---------------------------------------------------------------------------

/** Convert a canvas data-URL → File object */
function dataUrlToFile(dataUrl, filename = 'capture.jpg') {
  const [header, b64] = dataUrl.split(',')
  const mime = header.match(/:(.*?);/)[1]
  const binary = atob(b64)
  const bytes = new Uint8Array(binary.length)
  for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i)
  return new File([bytes], filename, { type: mime })
}

/** Validate a File before sending */
function validateImage(file) {
  if (!file) return 'No file selected.'
  const allowed = ['image/jpeg', 'image/png', 'image/webp']
  if (!allowed.includes(file.type))
    return 'Unsupported file type. Please use JPEG, PNG, or WEBP.'
  if (file.size > MAX_BYTES)
    return `File is too large (${(file.size / 1024 / 1024).toFixed(1)} MB). Maximum is 20 MB.`
  return null
}

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------

/**
 * InputSection
 *
 * Handles everything on the input side:
 *   1. File upload (click or drag-and-drop)
 *   2. Live camera capture (with front/back toggle)
 *   3. Client-side image validation
 *   4. Calls /predict → passes PredictResponse to `setAnalysisResult`
 *   5. Calls /hospitals (with geolocation) → also packed into result if desired
 *   6. Forwards the preview URL to `setUploadedImg` so parent can show the photo
 *
 * Props
 * ──────────────────────────────────────────────────────────────────────────
 * @param {{ condition: string, confidence: number }} setAnalysisResult
 *   Setter for the full PredictResponse from the backend.
 * @param {Function} setUploadedImg
 *   Setter for the object-URL preview string so the Analysis panel can
 *   display the submitted image alongside results.
 * @param {Function} [setHospitals]
 *   Optional setter for nearby-hospitals results.  The component will
 *   attempt a geolocation lookup and hospital search after a successful
 *   prediction even when this prop is omitted (it simply won't propagate).
 * @param {number} [hospitalRadius=5000]
 *   Search radius passed to /hospitals (metres, 500–50 000).
 * @param {number} [hospitalLimit=5]
 *   Max hospitals returned.
 */
export default function InputSection({
  setAnalysisResult,
  setUploadedImg,
  setHospitals,
  hospitalRadius = 5000,
  hospitalLimit = 5,
}) {
  // ── Auth (next-auth) ──────────────────────────────────────────────────────
  const { data: session } = useSession()

  // ── File / preview state ──────────────────────────────────────────────────
  const fileInputRef = useRef(null)
  const [selectedFile, setSelectedFile] = useState(null)
  const [previewUrl, setPreviewUrl] = useState(null)

  // ── Camera state ──────────────────────────────────────────────────────────
  const videoRef = useRef(null)
  const streamRef = useRef(null)
  const [isCameraActive, setIsCameraActive] = useState(false)
  const [facingMode, setFacingMode] = useState('environment')
  const [hasTwocameras, setHasTwocameras] = useState(false)

  // ── Analysis / progress state ─────────────────────────────────────────────
  const progressTimerRef = useRef(null)
  const [isAnalyzing, setIsAnalyzing] = useState(false)
  const [progress, setProgress] = useState(0)
  const [progressText, setProgressText] = useState('')
  const [isDone, setIsDone] = useState(false)

  // ── Error / drag state ────────────────────────────────────────────────────
  const [error, setError] = useState(null)
  const [isDragging, setIsDragging] = useState(false)

  // ── Detect if device has a second camera (for flip button) ────────────────
  useEffect(() => {
    navigator.mediaDevices?.enumerateDevices().then((devices) => {
      const cams = devices.filter((d) => d.kind === 'videoinput')
      setHasTwocameras(cams.length >= 2)
    }).catch(() => { })
  }, [])

  // ── Cleanup object URL on unmount ─────────────────────────────────────────
  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl)
    }
  }, [previewUrl])

  // ── Cleanup camera stream on unmount ─────────────────────────────────────
  useEffect(() => {
    return () => stopCameraStream()
  }, [])

  // =========================================================================
  // File handling
  // =========================================================================

  const applyFile = useCallback((file) => {
    const validationError = validateImage(file)
    if (validationError) { setError(validationError); return }
    if (previewUrl) URL.revokeObjectURL(previewUrl)
    setSelectedFile(file)
    setPreviewUrl(URL.createObjectURL(file))
    setError(null)
    setIsDone(false)
  }, [previewUrl])

  const handleFileChange = (e) => {
    const file = e.target.files?.[0]
    if (file) applyFile(file)
    // Reset input so same file can be re-selected
    e.target.value = ''
  }

  const triggerFileInput = () => fileInputRef.current?.click()

  const clearSelection = useCallback(() => {
    if (previewUrl) URL.revokeObjectURL(previewUrl)
    setSelectedFile(null)
    setPreviewUrl(null)
    setError(null)
    setIsDone(false)
    setProgress(0)
    setProgressText('')
  }, [previewUrl])

  // =========================================================================
  // Drag-and-drop
  // =========================================================================

  const handleDrop = (e) => {
    e.preventDefault()
    setIsDragging(false)
    const file = e.dataTransfer.files?.[0]
    if (file) applyFile(file)
  }

  const handleDragOver = (e) => { e.preventDefault(); setIsDragging(true) }
  const handleDragLeave = () => setIsDragging(false)

  // =========================================================================
  // Camera
  // =========================================================================

  const stopCameraStream = useCallback(() => {
    streamRef.current?.getTracks().forEach((t) => t.stop())
    streamRef.current = null
    setIsCameraActive(false)
  }, [])

  const startCamera = async (facing = facingMode) => {
    setError(null)
    clearSelection()
    setIsCameraActive(true)
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: facing, width: { ideal: 1920 }, height: { ideal: 1080 } },
        audio: false,
      })
      if (videoRef.current) {
        videoRef.current.srcObject = stream
        await videoRef.current.play()
      }
      streamRef.current = stream
    } catch {
      setIsCameraActive(false)
      setError('Camera access was denied or is unavailable on this device.')
    }
  }

  const flipCamera = () => {
    const next = facingMode === 'environment' ? 'user' : 'environment'
    setFacingMode(next)
    stopCameraStream()
    startCamera(next)
  }

  const capturePhoto = () => {
    if (!videoRef.current) return
    const canvas = document.createElement('canvas')
    canvas.width = videoRef.current.videoWidth
    canvas.height = videoRef.current.videoHeight
    canvas.getContext('2d').drawImage(videoRef.current, 0, 0)
    const dataUrl = canvas.toDataURL('image/jpeg', 0.92)
    stopCameraStream()
    applyFile(dataUrlToFile(dataUrl))
  }

  // =========================================================================
  // Progress animation (cosmetic — advances while real request is pending)
  // =========================================================================

  const startProgressAnimation = () => {
    setProgress(0)
    setProgressText(SCAN_STEPS[0].text)
    let step = 0
    progressTimerRef.current = setInterval(() => {
      step++
      if (step < SCAN_STEPS.length) {
        setProgress(SCAN_STEPS[step].progress)
        setProgressText(SCAN_STEPS[step].text)
      } else {
        clearInterval(progressTimerRef.current)
      }
    }, 800)
  }

  const stopProgressAnimation = () => {
    clearInterval(progressTimerRef.current)
    progressTimerRef.current = null
  }

  // =========================================================================
  // Geolocation helper
  // =========================================================================

  const getCurrentPosition = () =>
    new Promise((resolve) => {
      if (!navigator.geolocation) { resolve(null); return }
      navigator.geolocation.getCurrentPosition(
        (pos) => resolve({ lat: pos.coords.latitude, lon: pos.coords.longitude }),
        () => resolve(null),
        { timeout: 6000, maximumAge: 60000 },
      )
    })

  // =========================================================================
  // Core: run prediction + optional hospital search
  // =========================================================================

  const runAnalysis = async () => {
    if (!selectedFile || isAnalyzing) return

    // Re-validate before sending (e.g. user may have navigated away & back)
    const validationError = validateImage(selectedFile)
    if (validationError) { setError(validationError); return }

    stopCameraStream()
    setIsAnalyzing(true)
    setIsDone(false)
    setError(null)
    startProgressAnimation()

    try {
      // ── 1. Predict ────────────────────────────────────────────────────────
      const accessToken = session?.backendAccessToken ?? null
      /** @type {AnalysisResult} */
      const prediction = await predictSkinDisease(selectedFile, accessToken)()

      // ── 2. Advance progress to 100 % ─────────────────────────────────────
      stopProgressAnimation()
      setProgress(100)
      setProgressText('Analysis complete!')

      // ── 3. Forward results upstream ───────────────────────────────────────
      console.log("Result: ", prediction)
      setAnalysisResult(prediction)
      setUploadedImg?.(previewUrl)

      setIsDone(true)

      // ── 4. Hospital search (best-effort, non-blocking) ───────────────────
      const geo = await getCurrentPosition()
      if (geo) {
        try {
          const hospitals = await searchNearbyHospitals(
            prediction.top_prediction.condition,
            geo.lat,
            geo.lon,
            accessToken,
            hospitalRadius,
            hospitalLimit,
          )()
          setHospitals?.(hospitals)
        } catch (hospErr) {
          // Non-fatal — analysis result is already shown
          console.warn('Hospital search failed:', hospErr.message)
        }
      }

    } catch (err) {
      stopProgressAnimation()
      setProgress(0)
      setProgressText('')
      setError(err.message || 'Prediction failed. Please try again.')
    } finally {
      setIsAnalyzing(false)
    }
  }

  // =========================================================================
  // Render helpers
  // =========================================================================

  const ProgressBar = () => (
    <div className="w-full space-y-2">
      <div className="flex justify-between text-xs text-neutral-500 dark:text-neutral-400 mb-1">
        <span className="animate-pulse">{progressText}</span>
        <span className="font-mono tabular-nums">{progress}%</span>
      </div>
      <div className="h-1.5 w-full rounded-full bg-neutral-200 dark:bg-neutral-800 overflow-hidden">
        <div
          className="h-full rounded-full bg-gradient-to-r from-sky-400 to-sky-600 transition-all duration-700 ease-out"
          style={{ width: `${progress}%` }}
        />
      </div>
    </div>
  )

  // =========================================================================
  // Render
  // =========================================================================

  return (
    <Card className="border-neutral-200/50 dark:border-neutral-800/50 bg-white/60 dark:bg-neutral-900/40 backdrop-blur-xl shadow-xl flex flex-col">

      {/* ── Header ────────────────────────────────────────────────────────── */}
      <CardHeader className="bg-white/40 dark:bg-neutral-900/20">
        <CardTitle className="text-xl font-bold text-neutral-900 dark:text-neutral-100">
          Upload Skin Image
        </CardTitle>
        <CardDescription>
          Select a clear photo from your device or take one with your camera to begin the AI analysis.
        </CardDescription>
      </CardHeader>

      <Separator />

      <CardContent className="flex flex-col items-center justify-center pt-6 gap-5">

        {/* Hidden file input */}
        <input
          ref={fileInputRef}
          type="file"
          accept={ACCEPTED_MIME}
          onChange={handleFileChange}
          className="hidden"
          aria-hidden="true"
        />

        {/* ── Error banner ─────────────────────────────────────────────────── */}
        {error && (
          <div
            role="alert"
            className="w-full flex items-start gap-3 rounded-xl border border-red-200 bg-red-50 dark:border-red-900/50 dark:bg-red-950/30 p-3 text-sm text-red-700 dark:text-red-400"
          >
            <AlertCircle className="w-4 h-4 mt-0.5 shrink-0" aria-hidden />
            <span>{error}</span>
          </div>
        )}

        {/* ── Success banner (shown after analysis completes) ───────────────── */}
        {isDone && !isAnalyzing && (
          <div className="w-full flex items-center gap-3 rounded-xl border border-emerald-200 bg-emerald-50 dark:border-emerald-900/50 dark:bg-emerald-950/30 p-3 text-sm text-emerald-700 dark:text-emerald-400">
            <CheckCircle2 className="w-4 h-4 shrink-0" aria-hidden />
            <span>Analysis complete — see results below.</span>
          </div>
        )}

        {/* ================================================================= */}
        {/* STATE A — Camera active                                            */}
        {/* ================================================================= */}
        {isCameraActive && (
          <div className="w-full space-y-3 animate-in fade-in duration-200">
            <div className="relative w-full rounded-2xl overflow-hidden bg-black aspect-video shadow-inner">
              <video
                ref={videoRef}
                autoPlay
                playsInline
                muted
                className="w-full h-full object-cover"
              />

              {/* Flip camera */}
              {hasTwocameras && (
                <Button
                  variant="ghost"
                  size="icon"
                  onClick={flipCamera}
                  title="Flip camera"
                  aria-label="Flip camera"
                  className="absolute top-2 left-2 h-9 w-9 rounded-full bg-black/40 text-white hover:bg-black/60 focus-visible:ring-2 focus-visible:ring-white"
                >
                  <FlipHorizontal className="w-4 h-4" />
                </Button>
              )}

              {/* Close camera */}
              <Button
                variant="ghost"
                size="icon"
                onClick={stopCameraStream}
                title="Close camera"
                aria-label="Close camera"
                className="absolute top-2 right-2 h-9 w-9 rounded-full bg-black/40 text-white hover:bg-black/60 focus-visible:ring-2 focus-visible:ring-white"
              >
                <X className="w-4 h-4" />
              </Button>

              {/* Viewfinder guide */}
              <div className="absolute inset-0 pointer-events-none flex items-center justify-center">
                <div className="w-40 h-40 rounded-2xl border-2 border-white/40 shadow-[0_0_0_9999px_rgba(0,0,0,0.25)]" />
              </div>
            </div>

            <Button
              onClick={capturePhoto}
              size="lg"
              className="w-full h-12 bg-sky-600 hover:bg-sky-700 active:scale-95 text-white rounded-xl shadow-md transition-transform duration-100"
            >
              <Camera className="w-5 h-5 mr-2" />
              Capture Photo
            </Button>
          </div>
        )}

        {/* ================================================================= */}
        {/* STATE B — Preview selected / captured image                        */}
        {/* ================================================================= */}
        {!isCameraActive && previewUrl && (
          <div className="w-full space-y-4 animate-in fade-in zoom-in-95 duration-300">

            {/* Image preview */}
            <div className="relative w-full h-56 rounded-2xl overflow-hidden border border-neutral-200 dark:border-neutral-800 bg-black/5 dark:bg-black/40 shadow-inner">
              <img
                src={previewUrl}
                alt="Selected skin area preview"
                className="w-full h-full object-contain"
              />
              {!isAnalyzing && (
                <Button
                  variant="destructive"
                  size="icon"
                  onClick={clearSelection}
                  aria-label="Remove selected image"
                  className="absolute top-2 right-2 h-8 w-8 rounded-full shadow-md"
                >
                  <X className="w-4 h-4" />
                </Button>
              )}

              {/* Filename badge */}
              {selectedFile && !isAnalyzing && (
                <div className="absolute bottom-2 left-2 flex items-center gap-1.5 rounded-lg bg-black/50 backdrop-blur-sm px-2.5 py-1 text-xs text-white/90 max-w-[70%]">
                  <FileImage className="w-3 h-3 shrink-0" />
                  <span className="truncate">{selectedFile.name}</span>
                  <span className="shrink-0 text-white/60">
                    · {(selectedFile.size / 1024).toFixed(0)} KB
                  </span>
                </div>
              )}
            </div>

            {/* Progress bar (only while analysing) */}
            {isAnalyzing && <ProgressBar />}

            {/* Action row */}
            <div className="flex gap-3 w-full">
              {/* Change image */}
              <Button
                variant="outline"
                className="flex-1 h-12 rounded-xl gap-2 disabled:opacity-50"
                onClick={isDone ? clearSelection : triggerFileInput}
                disabled={isAnalyzing}
                aria-label={isDone ? 'Analyse a new image' : 'Choose a different image'}
              >
                {isDone ? (
                  <><RefreshCw className="w-4 h-4" />New Image</>
                ) : (
                  <>Change</>
                )}
              </Button>

              {/* Analyse / re-analyse */}
              <Button
                className="flex-[2] h-12 bg-sky-600 hover:bg-sky-700 active:scale-[0.98] text-white rounded-xl shadow-md disabled:opacity-60 transition-transform duration-100"
                onClick={runAnalysis}
                disabled={isAnalyzing || isDone}
                aria-busy={isAnalyzing}
                aria-label={isAnalyzing ? 'Analysing image…' : 'Run AI analysis'}
              >
                {isAnalyzing ? (
                  <>
                    <Loader2 className="w-5 h-5 mr-2 animate-spin" aria-hidden />
                    Analysing…
                  </>
                ) : isDone ? (
                  <>
                    <CheckCircle2 className="w-5 h-5 mr-2" aria-hidden />
                    Done
                  </>
                ) : (
                  <>
                    <ScanSearch className="w-5 h-5 mr-2" aria-hidden />
                    Run AI Analysis
                  </>
                )}
              </Button>
            </div>
          </div>
        )}

        {/* ================================================================= */}
        {/* STATE C — Idle: no image, no camera                                */}
        {/* ================================================================= */}
        {!isCameraActive && !previewUrl && (
          <div className="w-full space-y-5 animate-in fade-in duration-300">

            {/* Drop zone */}
            <button
              type="button"
              onClick={triggerFileInput}
              onDrop={handleDrop}
              onDragOver={handleDragOver}
              onDragLeave={handleDragLeave}
              aria-label="Click or drag and drop to upload a skin image"
              className={[
                'w-full relative group flex flex-col items-center justify-center h-48',
                'border-2 border-dashed rounded-2xl transition-all duration-200 cursor-pointer',
                isDragging
                  ? 'border-sky-500 bg-sky-50 dark:bg-sky-950/30 scale-[1.01]'
                  : 'border-neutral-300 dark:border-neutral-700 bg-neutral-50/50 dark:bg-neutral-800/20 hover:bg-neutral-100 dark:hover:bg-neutral-800/50 hover:border-sky-500/50',
              ].join(' ')}
            >
              <div className={[
                'p-4 bg-white dark:bg-neutral-900 rounded-full shadow-sm mb-3 transition-transform duration-200',
                isDragging ? 'scale-110' : 'group-hover:scale-110',
              ].join(' ')}>
                <UploadCloud className={['w-8 h-8 transition-colors', isDragging ? 'text-sky-600' : 'text-sky-500'].join(' ')} />
              </div>
              <span className="text-base font-semibold text-neutral-700 dark:text-neutral-300">
                {isDragging ? 'Drop to upload' : 'Click or drag & drop to upload'}
              </span>
              <span className="text-sm text-neutral-500 mt-1">
                JPG, PNG, WEBP — max 20 MB
              </span>
            </button>

            {/* Divider */}
            <div className="w-full flex items-center gap-4 text-neutral-400">
              <div className="flex-1 h-px bg-neutral-200 dark:bg-neutral-800" />
              <span className="text-xs uppercase font-semibold tracking-wider">or</span>
              <div className="flex-1 h-px bg-neutral-200 dark:bg-neutral-800" />
            </div>

            {/* Camera button */}
            <Button
              type="button"
              size="lg"
              onClick={() => startCamera()}
              className="w-full h-14 bg-neutral-900 hover:bg-neutral-800 dark:bg-white dark:text-neutral-900 dark:hover:bg-neutral-200 text-white rounded-xl text-base flex items-center gap-3 shadow-md active:scale-[0.98] transition-transform duration-100"
            >
              <Camera className="w-5 h-5" aria-hidden />
              Use Device Camera
            </Button>

            {/* Privacy note */}
            <div className="w-full flex items-center justify-center gap-2 text-xs text-neutral-500">
              <ShieldCheck className="w-4 h-4 shrink-0 text-emerald-500" aria-hidden />
              <span>Images are processed securely and never stored on our servers.</span>
            </div>
          </div>
        )}

      </CardContent>
    </Card>
  )
}