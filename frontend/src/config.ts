export const API_BASE =
  import.meta.env.VITE_API_BASE?.toString().replace(/\/$/, '') || 'http://localhost:8000'

export const WS_BASE =
  import.meta.env.VITE_WS_BASE?.toString().replace(/\/$/, '') ||
  API_BASE.replace(/^http/, 'ws')

export const DEMO_MODE = (import.meta.env.VITE_DEMO ?? 'true') === 'true'
