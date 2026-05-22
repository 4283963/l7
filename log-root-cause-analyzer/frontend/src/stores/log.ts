import { defineStore } from 'pinia'

interface ServiceNode {
  id: string
  name: string
}

interface ServiceEdge {
  source: string
  target: string
  total_calls: number
  error_calls: number
  avg_latency: number
  has_errors: boolean
}

interface LogTemplate {
  template: string
  count: number
  service: string
  examples: string[]
  updated_at: string
}

interface ErrorTrendPoint {
  time: string
  service: string
  total_calls: number
  error_calls: number
}

interface WsMessage {
  type: string
  data: any
  timestamp: number
}

export const useLogStore = defineStore('log', {
  state: () => ({
    nodes: [] as ServiceNode[],
    edges: [] as ServiceEdge[],
    templates: [] as LogTemplate[],
    errorTrend: [] as ErrorTrendPoint[],
    wsConnected: false,
    wsMessages: [] as WsMessage[],
    totalLogsProcessed: 0,
    totalTemplates: 0,
    totalErrors: 0,
    errorRate: 0,
    selectedService: null as string | null,
    wsClient: null as WebSocket | null,
    reconnectTimer: null as number | null
  }),

  actions: {
    connectWebSocket() {
      if (this.wsClient && this.wsClient.readyState === WebSocket.OPEN) {
        return
      }

      const wsProtocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
      const wsHost = window.location.hostname
      const wsUrl = import.meta.env.VITE_WS_URL || `${wsProtocol}//${wsHost}:8000/ws`

      try {
        this.wsClient = new WebSocket(wsUrl)

        this.wsClient.onopen = () => {
          this.wsConnected = true
          console.log('[WS] Connected')
        }

        this.wsClient.onmessage = (event) => {
          try {
            const msg = JSON.parse(event.data)
            this.handleWsMessage(msg)
          } catch (e) {
            console.error('[WS] Parse error:', e)
          }
        }

        this.wsClient.onclose = () => {
          this.wsConnected = false
          console.log('[WS] Disconnected, retrying...')
          this.scheduleReconnect()
        }

        this.wsClient.onerror = (error) => {
          console.error('[WS] Error:', error)
        }
      } catch (e) {
        console.error('[WS] Connection failed:', e)
        this.scheduleReconnect()
      }
    },

    disconnectWebSocket() {
      if (this.reconnectTimer) {
        clearTimeout(this.reconnectTimer)
        this.reconnectTimer = null
      }
      if (this.wsClient) {
        this.wsClient.close()
        this.wsClient = null
      }
      this.wsConnected = false
    },

    scheduleReconnect() {
      if (this.reconnectTimer) return
      this.reconnectTimer = window.setTimeout(() => {
        this.reconnectTimer = null
        this.connectWebSocket()
      }, 3000)
    },

    handleWsMessage(msg: WsMessage) {
      this.wsMessages.push({ ...msg, timestamp: Date.now() })
      if (this.wsMessages.length > 100) {
        this.wsMessages = this.wsMessages.slice(-100)
      }

      switch (msg.type) {
        case 'new_log':
          this.totalLogsProcessed++
          if (msg.data.is_new_template) {
            this.totalTemplates++
          }
          break

        case 'batch_stats':
          this.totalLogsProcessed += msg.data.total_logs || 0
          this.totalTemplates = msg.data.total_templates || this.totalTemplates
          break

        case 'error_call':
          this.totalErrors++
          this.highlightErrorEdge(msg.data)
          break
      }
    },

    highlightErrorEdge(data: any) {
      const edge = this.edges.find(
        e => e.source === data.source && e.target === data.target
      )
      if (edge) {
        edge.error_calls++
        edge.has_errors = true
      }
    },

    setTopology(nodes: ServiceNode[], edges: ServiceEdge[]) {
      this.nodes = nodes
      this.edges = edges
      this.totalErrors = edges.reduce((sum, e) => sum + e.error_calls, 0)
      const totalCalls = edges.reduce((sum, e) => sum + e.total_calls, 0)
      this.errorRate = totalCalls > 0 ? (this.totalErrors / totalCalls) * 100 : 0
    },

    setTemplates(templates: LogTemplate[]) {
      this.templates = templates
    },

    setErrorTrend(trend: ErrorTrendPoint[]) {
      this.errorTrend = trend
    },

    selectService(serviceId: string | null) {
      this.selectedService = serviceId
    }
  }
})
