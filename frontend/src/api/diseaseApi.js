import axios from 'axios'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000',
  timeout: 60_000,
})

export async function detectCropDisease(file) {
  const body = new FormData()
  body.append('file', file)
  const { data } = await api.post('/api/disease/detect', body)
  return data
}
