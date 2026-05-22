<template>
  <div class="templates-view">
    <div class="stat-grid">
      <div class="stat-item">
        <div class="label">模板总数</div>
        <div class="value">{{ store.templates.length }}</div>
      </div>
      <div class="stat-item warning">
        <div class="label">高频模板</div>
        <div class="value">{{ highFrequencyCount }}</div>
      </div>
      <div class="stat-item success">
        <div class="label">覆盖日志数</div>
        <div class="value">{{ totalCoveredLogs }}</div>
      </div>
    </div>

    <div class="panel-card">
      <div class="panel-title">
        日志模板列表
        <el-input
          v-model="searchQuery"
          placeholder="搜索模板..."
          style="width: 250px; float: right; font-size: 13px;"
          clearable
        />
      </div>
      <el-table
        :data="filteredTemplates"
        size="small"
        max-height="600"
        stripe
      >
        <el-table-column type="index" label="#" width="50" />
        <el-table-column label="模板" min-width="400">
          <template #default="{ row }">
            <code class="template-text">{{ row.template }}</code>
          </template>
        </el-table-column>
        <el-table-column label="服务" width="140">
          <template #default="{ row }">
            <el-tag v-if="row.service" size="small" type="info">
              {{ row.service }}
            </el-tag>
            <span v-else style="color: #4a5568;">-</span>
          </template>
        </el-table-column>
        <el-table-column prop="count" label="出现次数" width="100">
          <template #default="{ row }">
            <el-tag
              :type="row.count >= 100 ? 'danger' : row.count >= 50 ? 'warning' : 'info'"
              size="small"
            >
              {{ row.count }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="示例" min-width="300">
          <template #default="{ row }">
            <div v-if="row.examples && row.examples.length">
              <div
                v-for="(ex, i) in row.examples.slice(0, 2)"
                :key="i"
                class="example-text"
              >
                {{ ex }}
              </div>
            </div>
            <span v-else style="color: #4a5568;">-</span>
          </template>
        </el-table-column>
      </el-table>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useLogStore } from '@/stores/log'
import { logApi } from '@/api'

const store = useLogStore()
const searchQuery = ref('')

const filteredTemplates = computed(() => {
  if (!searchQuery.value) return store.templates
  const query = searchQuery.value.toLowerCase()
  return store.templates.filter(t =>
    t.template.toLowerCase().includes(query) ||
    (t.service && t.service.toLowerCase().includes(query))
  )
})

const highFrequencyCount = computed(() =>
  store.templates.filter(t => t.count >= 50).length
)

const totalCoveredLogs = computed(() =>
  store.templates.reduce((sum, t) => sum + t.count, 0)
)

async function loadTemplates() {
  try {
    const data = await logApi.getTemplates(undefined, 200) as any
    store.setTemplates(data.templates || [])
  } catch (e) {
    console.error('Load templates failed:', e)
    useMockTemplates()
  }
}

function useMockTemplates() {
  const mockTemplates = [
    { template: 'user <*> logged in from <IP>', count: 2340, service: 'user-service', examples: [], updated_at: '2024-01-15 10:30:00' },
    { template: 'order <*> created for user <*> amount <NUM>', count: 1520, service: 'order-service', examples: [], updated_at: '2024-01-15 10:30:00' },
    { template: 'payment processed for order <*> status <*>', count: 890, service: 'payment-service', examples: [], updated_at: '2024-01-15 10:30:00' },
    { template: 'ERROR: database connection timeout after <NUM>ms', count: 156, service: 'order-service', examples: [], updated_at: '2024-01-15 10:30:00' },
    { template: 'inventory check failed for product <*>', count: 89, service: 'inventory-service', examples: [], updated_at: '2024-01-15 10:30:00' },
    { template: 'notification sent to <*> type <*>', count: 680, service: 'notification-service', examples: [], updated_at: '2024-01-15 10:30:00' },
    { template: 'cache miss for key <*> in redis instance <*>', count: 2340, service: 'order-service', examples: [], updated_at: '2024-01-15 10:30:00' },
    { template: 'rate limit exceeded for IP <IP> endpoint <*>', count: 45, service: 'api-gateway', examples: [], updated_at: '2024-01-15 10:30:00' }
  ]
  store.setTemplates(mockTemplates)
}

onMounted(() => {
  loadTemplates()
})
</script>

<style scoped>
.templates-view {
  height: 100%;
}
.template-text {
  font-family: 'JetBrains Mono', 'Consolas', monospace;
  font-size: 12px;
  color: #00d9ff;
  background: rgba(0, 217, 255, 0.05);
  padding: 2px 6px;
  border-radius: 3px;
  word-break: break-all;
}
.example-text {
  font-family: 'JetBrains Mono', 'Consolas', monospace;
  font-size: 11px;
  color: #a0aec0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 280px;
}
</style>
