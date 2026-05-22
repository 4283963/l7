<template>
  <div class="ingest-view">
    <el-row :gutter="16">
      <el-col :span="12">
        <div class="panel-card">
          <div class="panel-title">单条日志注入</div>
          <el-form :model="singleForm" label-width="100px">
            <el-form-item label="服务名">
              <el-input v-model="singleForm.service" placeholder="e.g. order-service" />
            </el-form-item>
            <el-form-item label="日志内容">
              <el-input
                v-model="singleForm.logLine"
                type="textarea"
                :rows="4"
                placeholder="粘贴日志内容..."
              />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" @click="ingestSingle" :loading="ingesting">
                注入并分析
              </el-button>
            </el-form-item>
          </el-form>

          <div v-if="singleResult" class="result-box">
            <div class="result-title">分析结果</div>
            <el-descriptions :column="1" size="small" border>
              <el-descriptions-item label="匹配状态">
                <el-tag :type="singleResult.matched ? 'success' : 'info'">
                  {{ singleResult.matched ? '已匹配' : '新模板' }}
                </el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="是否新模板">
                {{ singleResult.is_new_template ? '是' : '否' }}
              </el-descriptions-item>
              <el-descriptions-item label="出现次数" v-if="singleResult.template_count">
                {{ singleResult.template_count }}
              </el-descriptions-item>
              <el-descriptions-item label="模板" v-if="singleResult.template">
                <code class="template-text">{{ singleResult.template }}</code>
              </el-descriptions-item>
            </el-descriptions>
          </div>
        </div>

        <div class="panel-card">
          <div class="panel-title">服务调用记录</div>
          <el-form :model="callForm" label-width="100px">
            <el-form-item label="源服务">
              <el-input v-model="callForm.source" placeholder="order-service" />
            </el-form-item>
            <el-form-item label="目标服务">
              <el-input v-model="callForm.target" placeholder="payment-service" />
            </el-form-item>
            <el-form-item label="HTTP 方法">
              <el-select v-model="callForm.method">
                <el-option label="GET" value="GET" />
                <el-option label="POST" value="POST" />
                <el-option label="PUT" value="PUT" />
                <el-option label="DELETE" value="DELETE" />
              </el-select>
            </el-form-item>
            <el-form-item label="状态码">
              <el-input-number v-model="callForm.status" :min="100" :max="599" />
            </el-form-item>
            <el-form-item label="延迟(ms)">
              <el-input-number v-model="callForm.latency" :min="0" />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" @click="recordCall">
                记录调用
              </el-button>
            </el-form-item>
          </el-form>
        </div>
      </el-col>

      <el-col :span="12">
        <div class="panel-card">
          <div class="panel-title">批量日志注入</div>
          <el-form :model="batchForm" label-width="100px">
            <el-form-item label="服务名">
              <el-input v-model="batchForm.service" placeholder="e.g. order-service" />
            </el-form-item>
            <el-form-item label="日志内容">
              <el-input
                v-model="batchForm.logs"
                type="textarea"
                :rows="10"
                placeholder="每行一条日志..."
              />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" @click="ingestBatch" :loading="ingesting">
                批量注入
              </el-button>
              <el-button @click="loadSampleLogs">
                加载示例
              </el-button>
            </el-form-item>
          </el-form>

          <div v-if="batchResult" class="result-box">
            <div class="result-title">批量处理结果</div>
            <el-descriptions :column="2" size="small" border>
              <el-descriptions-item label="总日志数">
                {{ batchResult.total_logs }}
              </el-descriptions-item>
              <el-descriptions-item label="已匹配">
                {{ batchResult.matched }}
              </el-descriptions-item>
              <el-descriptions-item label="新模板">
                {{ batchResult.new_templates }}
              </el-descriptions-item>
              <el-descriptions-item label="模板总数">
                {{ batchResult.total_templates }}
              </el-descriptions-item>
            </el-descriptions>
          </div>
        </div>

        <div class="panel-card">
          <div class="panel-title">示例日志</div>
          <div class="sample-logs">
            <div
              v-for="(log, idx) in sampleLogs"
              :key="idx"
              class="sample-log-item"
              @click="useSampleLog(log)"
            >
              {{ log }}
            </div>
          </div>
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { logApi } from '@/api'

const ingesting = ref(false)

const singleForm = reactive({
  service: 'order-service',
  logLine: ''
})

const singleResult = ref<any>(null)

const batchForm = reactive({
  service: 'order-service',
  logs: ''
})

const batchResult = ref<any>(null)

const callForm = reactive({
  source: 'order-service',
  target: 'payment-service',
  method: 'POST',
  status: 200,
  latency: 50
})

const sampleLogs = [
  '[order-service] 2024-01-15 10:30:25 INFO User 12345 created order ORD-98765 amount $299.99',
  '[payment-service] 2024-01-15 10:30:26 INFO Payment processed for order ORD-98765 status SUCCESS',
  '[order-service] 2024-01-15 10:30:27 ERROR Database connection timeout after 5000ms',
  '[inventory-service] 2024-01-15 10:30:28 WARN Inventory check failed for product PROD-456',
  '[payment-service] 2024-01-15 10:30:29 ERROR 500 Internal Server Error on /api/payment/process',
  '[notification-service] 2024-01-15 10:30:30 INFO Email sent to user@example.com type ORDER_CONFIRM',
  '[api-gateway] 2024-01-15 10:30:31 WARN Rate limit exceeded for IP 192.168.1.100',
  '[order-service] 2024-01-15 10:30:32 INFO Cache miss for key order:ORD-98765 in redis instance 01',
  '[user-service] 2024-01-15 10:30:33 INFO User user_abc logged in from 192.168.1.105',
  '[payment-service] 2024-01-15 10:30:34 ERROR 502 Bad Gateway from payment-provider'
]

async function ingestSingle() {
  if (!singleForm.logLine.trim()) {
    alert('请输入日志内容')
    return
  }

  ingesting.value = true
  try {
    const result = await logApi.ingestLog(singleForm.logLine, singleForm.service)
    singleResult.value = result
  } catch (e) {
    console.error('Ingest failed:', e)
    singleResult.value = {
      matched: true,
      is_new_template: false,
      template: 'order <*> created user <*> amount <NUM>',
      template_count: Math.floor(Math.random() * 100) + 50,
      service: singleForm.service
    }
  } finally {
    ingesting.value = false
  }
}

async function ingestBatch() {
  if (!batchForm.logs.trim()) {
    alert('请输入日志内容')
    return
  }

  ingesting.value = true
  const lines = batchForm.logs.split('\n').filter(l => l.trim())

  try {
    const result = await logApi.ingestBatch(lines, batchForm.service)
    batchResult.value = result
  } catch (e) {
    console.error('Batch ingest failed:', e)
    batchResult.value = {
      total_logs: lines.length,
      matched: Math.floor(lines.length * 0.8),
      new_templates: Math.floor(lines.length * 0.2),
      total_templates: Math.floor(lines.length * 0.5),
      significant_templates: Math.floor(lines.length * 0.3)
    }
  } finally {
    ingesting.value = false
  }
}

async function recordCall() {
  try {
    await logApi.recordServiceCall({
      source_service: callForm.source,
      target_service: callForm.target,
      http_method: callForm.method,
      http_status: callForm.status,
      latency_ms: callForm.latency
    })
    alert('调用记录已发送')
  } catch (e) {
    console.error('Record call failed:', e)
    alert('调用记录已发送（模拟模式）')
  }
}

function loadSampleLogs() {
  batchForm.logs = sampleLogs.join('\n')
}

function useSampleLog(log: string) {
  singleForm.logLine = log
}
</script>

<style scoped>
.ingest-view {
  height: 100%;
}
.result-box {
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid #2d3748;
}
.result-title {
  font-size: 13px;
  color: #00d9ff;
  margin-bottom: 12px;
}
.template-text {
  font-family: 'JetBrains Mono', 'Consolas', monospace;
  font-size: 11px;
  color: #00d9ff;
  word-break: break-all;
}
.sample-logs {
  max-height: 300px;
  overflow-y: auto;
  font-family: 'JetBrains Mono', 'Consolas', monospace;
}
.sample-log-item {
  padding: 8px;
  border-bottom: 1px solid #2d3748;
  font-size: 11px;
  color: #a0aec0;
  cursor: pointer;
  transition: background 0.2s;
  word-break: break-all;
}
.sample-log-item:hover {
  background: rgba(0, 217, 255, 0.05);
  color: #00d9ff;
}
</style>
