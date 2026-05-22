<template>
  <div class="topology-view">
    <div class="stat-grid">
      <div class="stat-item">
        <div class="label">服务总数</div>
        <div class="value">{{ store.nodes.length }}</div>
      </div>
      <div class="stat-item">
        <div class="label">调用链路</div>
        <div class="value">{{ store.edges.length }}</div>
      </div>
      <div class="stat-item error">
        <div class="label">错误总数</div>
        <div class="value">{{ store.totalErrors }}</div>
      </div>
      <div class="stat-item warning">
        <div class="label">错误率</div>
        <div class="value">{{ store.errorRate.toFixed(1) }}%</div>
      </div>
      <div class="stat-item success">
        <div class="label">已处理日志</div>
        <div class="value">{{ store.totalLogsProcessed }}</div>
      </div>
      <div class="stat-item">
        <div class="label">日志模板</div>
        <div class="value">{{ store.totalTemplates }}</div>
      </div>
    </div>

    <el-row :gutter="16">
      <el-col :span="16">
        <div class="panel-card">
          <div class="panel-title">
            服务调用拓扑图
            <div style="float: right; font-size: 12px; color: #a0aec0;">
              <span style="color: #4a5568;">━━ 正常</span>
              <span style="color: #f44336; margin-left: 12px;">━━ 错误</span>
            </div>
          </div>
          <ServiceTopologyGraph
            :nodes="store.nodes"
            :edges="store.edges"
            :error-edges="errorEdgeSet"
            height="550px"
            @node-click="onNodeClick"
          />
        </div>
      </el-col>

      <el-col :span="8">
        <div class="panel-card" v-if="selectedNode">
          <div class="panel-title">服务详情</div>
          <el-descriptions :column="1" size="small" border>
            <el-descriptions-item label="服务ID">
              {{ selectedNode.id }}
            </el-descriptions-item>
            <el-descriptions-item label="服务名称">
              {{ selectedNode.name }}
            </el-descriptions-item>
          </el-descriptions>
        </div>

        <div class="panel-card">
          <div class="panel-title">错误链路列表</div>
          <el-table
            :data="errorEdges"
            size="small"
            max-height="300"
            empty-text="暂无错误链路"
          >
            <el-table-column label="调用" width="160">
              <template #default="{ row }">
                <span style="color: #00d9ff;">{{ row.source }}</span>
                <span style="color: #4a5568;"> → </span>
                <span style="color: #00d9ff;">{{ row.target }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="error_calls" label="错误数" width="80">
              <template #default="{ row }">
                <el-tag type="danger" size="small">{{ row.error_calls }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="total_calls" label="总调用" width="80" />
          </el-table>
        </div>

        <div class="panel-card">
          <div class="panel-title">实时消息</div>
          <div class="ws-messages">
            <div
              v-for="(msg, idx) in recentMessages"
              :key="idx"
              class="ws-message"
              :class="msg.type"
            >
              <span class="msg-time">{{ formatTime(msg.timestamp) }}</span>
              <span class="msg-type">{{ msg.type }}</span>
            </div>
            <div v-if="recentMessages.length === 0" class="empty-messages">
              等待消息...
            </div>
          </div>
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useLogStore } from '@/stores/log'
import { logApi } from '@/api'
import ServiceTopologyGraph from '@/components/ServiceTopologyGraph.vue'

const store = useLogStore()
const selectedNode = ref<any>(null)

const errorEdgeSet = computed(() => {
  const set = new Set<string>()
  for (const edge of store.edges) {
    if (edge.has_errors || edge.error_calls > 0) {
      set.add(`${edge.source}_${edge.target}`)
    }
  }
  return set
})

const errorEdges = computed(() =>
  store.edges.filter(e => e.has_errors || e.error_calls > 0)
)

const recentMessages = computed(() =>
  store.wsMessages.slice(-10).reverse()
)

function onNodeClick(node: any) {
  selectedNode.value = node
}

function formatTime(ts: number): string {
  return new Date(ts).toLocaleTimeString('zh-CN', { hour12: false })
}

async function loadTopology() {
  try {
    const data = await logApi.getTopology() as any
    store.setTopology(data.nodes || [], data.edges || [])
  } catch (e) {
    console.error('Load topology failed:', e)
    useMockData()
  }
}

function useMockData() {
  const nodes = [
    { id: 'order-service', name: 'order-service' },
    { id: 'payment-service', name: 'payment-service' },
    { id: 'inventory-service', name: 'inventory-service' },
    { id: 'notification-service', name: 'notification-service' },
    { id: 'api-gateway', name: 'api-gateway' },
    { id: 'user-service', name: 'user-service' }
  ]

  const edges = [
    { source: 'api-gateway', target: 'order-service', total_calls: 1520, error_calls: 0, avg_latency: 45, has_errors: false },
    { source: 'api-gateway', target: 'user-service', total_calls: 2340, error_calls: 0, avg_latency: 23, has_errors: false },
    { source: 'order-service', target: 'payment-service', total_calls: 890, error_calls: 12, avg_latency: 120, has_errors: true },
    { source: 'order-service', target: 'inventory-service', total_calls: 780, error_calls: 5, avg_latency: 67, has_errors: true },
    { source: 'payment-service', target: 'notification-service', total_calls: 450, error_calls: 0, avg_latency: 89, has_errors: false },
    { source: 'inventory-service', target: 'notification-service', total_calls: 230, error_calls: 0, avg_latency: 56, has_errors: false }
  ]

  store.setTopology(nodes, edges)
}

onMounted(() => {
  loadTopology()
})
</script>

<style scoped>
.topology-view {
  height: 100%;
}
.ws-messages {
  max-height: 200px;
  overflow-y: auto;
  font-family: 'JetBrains Mono', 'Consolas', monospace;
  font-size: 11px;
}
.ws-message {
  padding: 4px 8px;
  border-bottom: 1px solid #2d3748;
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.ws-message.error_call {
  background: rgba(244, 67, 54, 0.1);
}
.ws-message.new_log {
  background: rgba(0, 217, 255, 0.05);
}
.msg-time {
  color: #4a5568;
}
.msg-type {
  color: #00d9ff;
}
.empty-messages {
  text-align: center;
  color: #4a5568;
  padding: 20px;
  font-size: 12px;
}
</style>
