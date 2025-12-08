export type VideoMetadata = {
  id: string
  filename: string
  path: string
  duration_sec?: number | null
  width?: number | null
  height?: number | null
  fps?: number | null
  frame_count?: number | null
  detections_cached?: boolean
}

export type ModelClass = {
  id: number
  name: string
}

export type ModelInfo = {
  model_name: string
  classes: ModelClass[]
}

export type SessionInfo = {
  session_id: string
  video_id: string
  status: 'starting' | 'running' | 'finished' | 'error'
  model_name: string
  created_at: string
  current_frame?: number | null
  confidence_threshold?: number | null
}

export type BoundingBox = {
  x_min: number
  y_min: number
  x_max: number
  y_max: number
}

export type Detection = {
  id: string
  class_id: number
  class_name: string
  score: number
  bbox: BoundingBox
}

export type InferenceFrame = {
  session_id: string
  frame_index: number
  timestamp_ms: number
  fps_infer: number
  video_time_sec: number
  detections: Detection[]
}
