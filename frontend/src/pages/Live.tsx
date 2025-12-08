import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { API_BASE, DEMO_MODE, WS_BASE } from '../config'
import type { Detection, InferenceFrame, ModelInfo, SessionInfo } from '../types'

const palette = ['#1fb6ff', '#13ce66', '#ff7849', '#ffa8a8', '#a36df0', '#f7b731', '#2d98da']

// VisDrone VID 클래스(백엔드와 동일 순서)
const fallbackClasses = [
  { id: 0, name: 'pedestrian' },
  { id: 1, name: 'people' },
  { id: 2, name: 'bicycle' },
  { id: 3, name: 'car' },
  { id: 4, name: 'van' },
  { id: 5, name: 'truck' },
  { id: 6, name: 'tricycle' },
  { id: 7, name: 'awning-tricycle' },
  { id: 8, name: 'bus' },
  { id: 9, name: 'motor' },
]

const LivePage = () => {
  const { sessionId } = useParams<{ sessionId: string }>()
  const [session, setSession] = useState<SessionInfo | null>(null)
  const [modelInfo, setModelInfo] = useState<ModelInfo | null>(null)
  const [frame, setFrame] = useState<InferenceFrame | null>(null)
  const [liveMode, setLiveModeState] = useState(true)
  const [selectedClasses, setSelectedClasses] = useState<number[]>([])
  const [threshold, setThreshold] = useState(0.3)
  const [videoBox, setVideoBox] = useState({ width: 0, height: 0, offsetX: 0, offsetY: 0 })
  const containerRef = useRef<HTMLDivElement | null>(null)
  const videoRef = useRef<HTMLVideoElement | null>(null)
  const frameHistoryRef = useRef<InferenceFrame[]>([])
  const isSeekingRef = useRef(false)
  const liveModeRef = useRef(true)
  const pendingLoopSyncRef = useRef(false)
  const setLiveMode = useCallback(
    (value: boolean) => {
      liveModeRef.current = value
      setLiveModeState(value)
    },
    [setLiveModeState],
  )

  const isDemo = DEMO_MODE || sessionId === 'demo'

  useEffect(() => {
    const fetchMeta = async () => {
      if (!sessionId || isDemo) {
        const modelData: ModelInfo = { model_name: 'demo_model', classes: fallbackClasses }
        setModelInfo(modelData)
        setSelectedClasses(modelData.classes.map((c) => c.id))
        setSession({
          session_id: 'demo',
          video_id: 'demo_video',
          status: 'running',
          model_name: 'demo_model',
          created_at: new Date().toISOString(),
          current_frame: 0,
        })
        return
      }
      const [sessionRes, modelRes] = await Promise.all([
        fetch(`${API_BASE}/api/sessions/${sessionId}`),
        fetch(`${API_BASE}/api/models/classes`),
      ])
      if (sessionRes.ok) {
        const sessionData: SessionInfo = await sessionRes.json()
        setSession(sessionData)
      }
      if (modelRes.ok) {
        const modelData: ModelInfo = await modelRes.json()
        setModelInfo(modelData)
        setSelectedClasses(modelData.classes.map((c) => c.id))
      }
    }
    fetchMeta()
  }, [sessionId, isDemo])

  useEffect(() => {
    if (!sessionId || isDemo) return
    const ws = new WebSocket(`${WS_BASE}/ws/inference/${sessionId}`)
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data) as InferenceFrame
      const history = frameHistoryRef.current
      const last = history[history.length - 1]
      if (last && data.video_time_sec < last.video_time_sec - 1e-3) {
        history.length = 0
        pendingLoopSyncRef.current = true
      }
      history.push(data)
      const maxHistory = 3600
      if (history.length > maxHistory) {
        history.splice(0, history.length - maxHistory)
      }
      if (pendingLoopSyncRef.current) {
        const video = videoRef.current
        if (video) {
          pendingLoopSyncRef.current = false
          video.currentTime = 0
          video.play().catch(() => {})
        }
      }
      if (!isSeekingRef.current && liveModeRef.current) {
        setFrame(data)
      }
    }
    return () => ws.close()
  }, [sessionId, isDemo])

  useEffect(() => {
    if (!isDemo) return
    let frameIdx = 0
    const interval = setInterval(() => {
      frameIdx += 1
      const detections: Detection[] = Array.from({ length: Math.floor(Math.random() * 3) + 1 }).map(
        (_, i) => {
          const xMin = Math.random() * 0.7
          const yMin = Math.random() * 0.7
          const w = 0.15 + Math.random() * 0.2
          const h = 0.1 + Math.random() * 0.2
          return {
            id: `demo_${frameIdx}_${i}`,
            class_id: i % fallbackClasses.length,
            class_name: fallbackClasses[i % fallbackClasses.length].name,
            score: 0.4 + Math.random() * 0.5,
            bbox: {
              x_min: Math.min(0.85, xMin),
              y_min: Math.min(0.85, yMin),
              x_max: Math.min(0.98, xMin + w),
              y_max: Math.min(0.98, yMin + h),
            },
          }
        },
      )
      setFrame({
        session_id: 'demo',
        frame_index: frameIdx,
        timestamp_ms: frameIdx * 40,
        fps_infer: 25 + Math.random() * 5,
        video_time_sec: frameIdx * 0.04,
        detections,
      })
    }, 500)
    return () => clearInterval(interval)
  }, [isDemo])

  const updateOverlayBox = useCallback(() => {
    const containerRect = containerRef.current?.getBoundingClientRect()
    const videoRect = videoRef.current?.getBoundingClientRect()
    if (!containerRect || !videoRect) return
    setVideoBox({
      width: videoRect.width,
      height: videoRect.height,
      offsetX: videoRect.left - containerRect.left,
      offsetY: videoRect.top - containerRect.top,
    })
  }, [])

  useEffect(() => {
    updateOverlayBox()
    window.addEventListener('resize', updateOverlayBox)
    return () => window.removeEventListener('resize', updateOverlayBox)
  }, [updateOverlayBox])

  useEffect(() => {
    const video = videoRef.current
    if (!video) return
    const handleLoaded = () => updateOverlayBox()
    video.addEventListener('loadedmetadata', handleLoaded)
    return () => video.removeEventListener('loadedmetadata', handleLoaded)
  }, [updateOverlayBox])

  useEffect(() => {
    updateOverlayBox()
  }, [frame, updateOverlayBox])

  const findFrameForTime = useCallback((timeSec: number): InferenceFrame | null => {
    const history = frameHistoryRef.current
    if (!history.length) return null
    for (let idx = history.length - 1; idx >= 0; idx -= 1) {
      const item = history[idx]
      if (item.video_time_sec <= timeSec + 1e-3) {
        return item
      }
    }
    return history[0]
  }, [])

  useEffect(() => {
    if (isDemo) return
    const video = videoRef.current
    if (!video) return

    const handleSeeking = () => {
      isSeekingRef.current = true
      setLiveMode(false)
    }
    const handleSeeked = () => {
      isSeekingRef.current = false
      const matched = findFrameForTime(video.currentTime)
      if (matched) {
        setFrame(matched)
      }
    }

    video.addEventListener('seeking', handleSeeking)
    video.addEventListener('seeked', handleSeeked)
    return () => {
      video.removeEventListener('seeking', handleSeeking)
      video.removeEventListener('seeked', handleSeeked)
    }
  }, [findFrameForTime, isDemo, setLiveMode])

  const resumeLive = useCallback(() => {
    const latest = frameHistoryRef.current[frameHistoryRef.current.length - 1]
    if (latest) {
      const video = videoRef.current
      if (video) {
        video.currentTime = Math.max(0, latest.video_time_sec)
        video.play().catch(() => {})
      }
      setFrame(latest)
    }
    setLiveMode(true)
    isSeekingRef.current = false
  }, [setLiveMode])

  const filteredDetections = useMemo(() => {
    if (!frame) return []
    return frame.detections.filter(
      (d) => selectedClasses.includes(d.class_id) && d.score >= threshold,
    )
  }, [frame, selectedClasses, threshold])

  const toggleClass = (id: number) => {
    setSelectedClasses((prev) =>
      prev.includes(id) ? prev.filter((c) => c !== id) : [...prev, id],
    )
  }

  const selectOnly = (id: number) => setSelectedClasses([id])
  const selectAll = () => modelInfo && setSelectedClasses(modelInfo.classes.map((c) => c.id))
  const clearAll = () => setSelectedClasses([])

  const boxStyle = (det: Detection) => {
    const { width, height } = videoBox
    if (!width || !height) return {}
    const color = palette[det.class_id % palette.length]
    return {
      left: `${det.bbox.x_min * width}px`,
      top: `${det.bbox.y_min * height}px`,
      width: `${(det.bbox.x_max - det.bbox.x_min) * width}px`,
      height: `${(det.bbox.y_max - det.bbox.y_min) * height}px`,
      borderColor: color,
      boxShadow: `0 0 12px ${color}55`,
    }
  }

  return (
    <div className="page live-layout">
      <div className="page-header">
        <div>
          <p className="eyebrow">Live Inference</p>
          <h1>{sessionId}</h1>
          {session && <p className="muted">video: {session.video_id}</p>}
          {isDemo && <p className="muted">데모 모드 (WS/영상 없이 프론트에서 생성)</p>}
        </div>
        <Link to="/" className="ghost-btn">
          ← Dashboard
        </Link>
      </div>

      <div className="live-grid">
        <div className="video-panel">
          <div className="video-shell" ref={containerRef}>
            {session && !isDemo ? (
              <video
                ref={videoRef}
                src={`${API_BASE}/videos/${session.video_id}`}
                controls
                muted
                playsInline
                loop
                autoPlay
              />
            ) : (
              <div className="video-placeholder">
                <p>Demo Overlay</p>
                <span className="muted small">영상 없이 박스만 표시됩니다.</span>
              </div>
            )}
              <div className="overlay">
                <div className="fps-chip">
                  Infer FPS: {frame?.fps_infer?.toFixed(1) ?? '--'} | Frame:{' '}
                  {frame?.frame_index ?? '--'} | Video {frame?.video_time_sec?.toFixed(2) ?? '--'}s
                </div>
                {!liveMode && (
                  <button className="resume-btn" onClick={resumeLive}>
                    라이브로 돌아가기
                  </button>
                )}
                <div
                  className="bbox-layer"
                  style={{
                    left: `${videoBox.offsetX}px`,
                  top: `${videoBox.offsetY}px`,
                  width: `${videoBox.width}px`,
                  height: `${videoBox.height}px`,
                }}
              >
                {filteredDetections.map((det) => (
                  <div key={det.id} className="bbox" style={boxStyle(det)}>
                    <span className="label">
                      {det.class_name} ({Math.round(det.score * 100)}%)
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>

        <aside className="side-panel">
          <div className="panel-section">
            <div className="panel-head">
              <strong>클래스 필터</strong>
              <div className="chip-row">
                <button onClick={selectAll} className="chip">
                  전체
                </button>
                <button onClick={clearAll} className="chip">
                  해제
                </button>
              </div>
            </div>
            <div className="class-list">
              {modelInfo?.classes.map((cls) => {
                const active = selectedClasses.includes(cls.id)
                const color = palette[cls.id % palette.length]
                return (
                  <label
                    key={cls.id}
                    className={`class-row ${active ? 'active' : ''}`}
                    style={{ borderColor: `${color}55` }}
                  >
                    <input
                      type="checkbox"
                      checked={active}
                      onChange={() => toggleClass(cls.id)}
                    />
                    <span className="dot" style={{ backgroundColor: color }} />
                    <span>{cls.name}</span>
                    <button className="mini" onClick={() => selectOnly(cls.id)}>
                      단일
                    </button>
                  </label>
                )
              })}
            </div>
          </div>

          <div className="panel-section">
            <div className="panel-head">
              <strong>Threshold</strong>
              <span className="muted">{threshold.toFixed(2)}</span>
            </div>
            <input
              type="range"
              min={0}
              max={1}
              step={0.05}
              value={threshold}
              onChange={(e) => setThreshold(parseFloat(e.target.value))}
            />
          </div>

          <div className="panel-section">
            <p className="muted small">
              지금 스트림은 사전 추론 결과(있을 경우) 또는 실시간 LEAF-YOLO 추론을 그대로 전달합니다. 데모
              모드가 필요하면 Dashboard에서 데모 카드를 선택하세요.
            </p>
          </div>
        </aside>
      </div>
    </div>
  )
}

export default LivePage
