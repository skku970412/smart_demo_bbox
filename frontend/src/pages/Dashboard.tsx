import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { API_BASE, DEMO_MODE } from '../config'
import type { VideoMetadata } from '../types'

const formatDuration = (sec?: number | null) => {
  if (!sec || sec <= 0) return '--'
  const minutes = Math.floor(sec / 60)
  const seconds = Math.round(sec % 60)
  return `${minutes}:${seconds.toString().padStart(2, '0')}`
}

const DashboardPage = () => {
  const [videos, setVideos] = useState<VideoMetadata[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const navigate = useNavigate()

  useEffect(() => {
    const load = async () => {
      try {
        setLoading(true)
        const res = await fetch(`${API_BASE}/api/videos`)
        if (!res.ok) throw new Error('fail')
        const data = await res.json()
        setVideos(data)
      } catch (err) {
        setError('영상 목록을 불러오지 못했습니다. (데모 모드인지 확인하세요)')
      } finally {
        setLoading(false)
      }
    }
    if (!DEMO_MODE) {
      load()
    }
  }, [])

  const startSession = async (videoId: string) => {
    try {
      setLoading(true)
      const res = await fetch(`${API_BASE}/api/sessions`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          video_id: videoId,
          model_name: 'small_obj_det_v1',
          confidence_threshold: 0.3,
        }),
      })
      if (!res.ok) throw new Error('failed to start')
      const data = await res.json()
      navigate(`/live/${data.session_id}`)
    } catch (err) {
      setError('세션 생성에 실패했습니다.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <p className="eyebrow">Video Selection</p>
          <h1>Dashboard</h1>
          <p className="muted">로컬 /data/videos 디렉토리에서 영상을 선택하거나 데모를 실행하세요.</p>
        </div>
        <button className="ghost-btn" onClick={() => window.location.reload()}>
          새로 고침
        </button>
      </div>

      {error && <div className="banner error">{error}</div>}

      {loading && <div className="banner">로딩 중...</div>}

      <div className="card-grid">
        {DEMO_MODE && (
          <div className="card accent">
            <div className="card-head">
              <div className="dot" />
              <strong>데모 모드</strong>
            </div>
            <div className="card-body">
              <p className="muted">백엔드/영상 없이도 랜덤 박스 오버레이를 볼 수 있습니다.</p>
            </div>
            <div className="card-footer">
              <button className="primary" onClick={() => navigate('/live/demo')}>
                데모 실행
              </button>
              <span className="muted small">WS 없이 프론트에서 랜덤 박스 생성</span>
            </div>
          </div>
        )}

        {videos.map((video) => (
          <div key={video.id} className="card">
            <div className="card-head">
              <div className="dot" />
              <strong>{video.filename}</strong>
            </div>
            <div className="card-body">
              <p className="muted">id: {video.id}</p>
              <p className="muted">
                해상도: {video.width ?? '--'} x {video.height ?? '--'} @{' '}
                {video.fps ? `${video.fps.toFixed(1)}fps` : '--'}
              </p>
              <p className="muted">길이: {formatDuration(video.duration_sec)}</p>
              <p className="muted small">
                {video.detections_cached ? '사전 추론 캐시 준비 완료' : '사전 추론 캐시 없음 (자동 생성 대기)'}
              </p>
            </div>
            <div className="card-footer">
              <button className="primary" disabled={loading} onClick={() => startSession(video.id)}>
                세션 시작
              </button>
              <a className="muted small" href={`${API_BASE}/videos/${video.id}`} target="_blank" rel="noreferrer">
                원본 보기
              </a>
            </div>
          </div>
        ))}

        {!loading && videos.length === 0 && (
          <div className="empty">
            <p>영상이 없습니다. /data/videos 폴더에 mp4 파일을 넣어주세요.</p>
          </div>
        )}
      </div>
    </div>
  )
}

export default DashboardPage
