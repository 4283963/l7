import axios from 'axios'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE || '/api',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json'
  }
})

api.interceptors.response.use(
  (response) => response.data,
  (error) => {
    console.error('API Error:', error)
    return Promise.reject(error)
  }
)

export const logApi = {
  health: () => api.get('/health'),
  ingestLog: (logLine: string, service?: string) =>
    api.post('/logs/ingest', { log_line: logLine, service }),
  ingestBatch: (logs: string[], service?: string) =>
    api.post('/logs/batch', { logs, service }),
  recordServiceCall: (data: any) =>
    api.post('/service-calls', data),
  getTopology: (timeRange?: string) =>
    api.get('/topology', { params: timeRange ? { time_range: timeRange } : {} }),
  getErrorTrend: (service?: string, timeRange?: string, granularity?: string) =>
    api.get('/error-trend', {
      params: { service, time_range: timeRange, granularity }
    }),
  getTemplates: (service?: string, limit?: number) =>
    api.get('/templates', { params: { service, limit } }),
  getStats: () => api.get('/stats')
}

export default api
