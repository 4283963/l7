<template>
  <div class="trends-view">
    <div class="stat-grid">
      <div class="stat-item error">
        <div class="label">5xx 错误总数</div>
        <div class="value">{{ total5xx }}</div>
      </div>
      <div class="stat-item warning">
        <div class="label">4xx 错误总数</div>
        <div class="value">{{ total4xx }}</div>
      </div>
      <div class="stat-item">
        <div class="label">错误趋势</div>
        <div class="value" :class="trendClass">{{ trendText }}</div>
      </div>
    </div>

    <el-row :gutter="16">
      <el-col :span="16">
        <div class="panel-card">
          <div class="panel-title">错误趋势图（按服务）</div>
          <DarkEChart :option="trendChartOption" height="400px" />
        </div>

        <div class="panel-card">
          <div class="panel-title">错误分布热力图</div>
          <DarkEChart :option="heatmapOption" height="350px" />
        </div>
      </el-col>

      <el-col :span="8">
        <div class="panel-card">
          <div class="panel-title">错误分布饼图</div>
          <DarkEChart :option="pieOption" height="300px" />
        </div>

        <div class="panel-card">
          <div class="panel-title">各服务错误统计</div>
          <DarkEChart :option="barOption" height="400px" />
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useLogStore } from '@/stores/log'
import { logApi } from '@/api'
import DarkEChart from '@/components/DarkEChart.vue'
import type { EChartsOption } from 'echarts'

const store = useLogStore()

const total5xx = ref(156)
const total4xx = ref(89)

const trendClass = computed(() => {
  return total5xx.value > 100 ? 'error' : 'warning'
})

const trendText = computed(() => {
  return total5xx.value > 100 ? '↑ 上升' : '→ 平稳'
})

const trendChartOption = computed<EChartsOption>(() => {
  const hours = Array.from({ length: 24 }, (_, i) => `${i}:00`)
  const services = ['order-service', 'payment-service', 'inventory-service', 'api-gateway']

  const series = services.map((svc, idx) => {
    const base = [0, 0, 0, 0, 0, 0, 0, 1, 3, 8, 15, 23, 28, 35, 42, 38, 30, 22, 15, 10, 6, 3, 1, 0]
    return {
      name: svc,
      type: 'line' as const,
      smooth: true,
      areaStyle: { opacity: 0.1 },
      data: base.map(v => v + idx * 3 + Math.floor(Math.random() * 5))
    }
  })

  return {
    tooltip: { trigger: 'axis' },
    legend: { data: services, textStyle: { color: '#a0aec0' }, bottom: 0 },
    grid: { left: 50, right: 20, top: 10, bottom: 50 },
    xAxis: {
      type: 'category' as const,
      data: hours,
      axisLabel: { color: '#a0aec0' },
      axisLine: { lineStyle: { color: '#2d3748' } }
    },
    yAxis: {
      type: 'value' as const,
      name: '错误数',
      axisLabel: { color: '#a0aec0' },
      axisLine: { lineStyle: { color: '#2d3748' } },
      splitLine: { lineStyle: { color: '#1a1a2e' } }
    },
    series
  }
})

const heatmapOption = computed<EChartsOption>(() => {
  const hours = Array.from({ length: 24 }, (_, i) => `${i}:00`)
  const services = ['api-gateway', 'order-service', 'payment-service', 'inventory-service', 'notification-service']

  const data: [number, number, number][] = []
  for (let i = 0; i < services.length; i++) {
    for (let j = 0; j < hours.length; j++) {
      const peak = j >= 8 && j <= 20 ? 1 : 0.2
      data.push([j, i, Math.floor(Math.random() * 30 * peak)])
    }
  }

  return {
    tooltip: { position: 'top' },
    grid: { left: 100, right: 20, top: 10, bottom: 50 },
    xAxis: {
      type: 'category' as const,
      data: hours,
      axisLabel: { color: '#a0aec0', fontSize: 10 },
      axisLine: { lineStyle: { color: '#2d3748' } }
    },
    yAxis: {
      type: 'category' as const,
      data: services,
      axisLabel: { color: '#a0aec0' },
      axisLine: { lineStyle: { color: '#2d3748' } }
    },
    visualMap: {
      min: 0,
      max: 30,
      calculable: true,
      orient: 'horizontal' as const,
      left: 'center',
      bottom: 0,
      textStyle: { color: '#a0aec0' },
      inRange: {
        color: ['#1a1a2e', '#1e3a5f', '#00d9ff', '#ff9800', '#f44336']
      }
    },
    series: [{
      name: '错误数',
      type: 'heatmap' as const,
      data,
      label: { show: false }
    }]
  }
})

const pieOption = computed<EChartsOption>(() => {
  return {
    tooltip: { trigger: 'item' },
    series: [{
      type: 'pie' as const,
      radius: ['40%', '70%'],
      data: [
        { value: 45, name: '500', itemStyle: { color: '#f44336' } },
        { value: 38, name: '502', itemStyle: { color: '#e91e63' } },
        { value: 32, name: '503', itemStyle: { color: '#9c27b0' } },
        { value: 41, name: '504', itemStyle: { color: '#673ab7' } }
      ],
      label: { show: true, color: '#a0aec0', formatter: '{b}: {d}%' }
    }]
  }
})

const barOption = computed<EChartsOption>(() => {
  const services = ['order-service', 'payment-service', 'inventory-service', 'api-gateway', 'notification-service']
  const errors5xx = [45, 38, 12, 41, 8]
  const errors4xx = [23, 15, 8, 34, 5]

  return {
    tooltip: { trigger: 'axis' },
    legend: { data: ['5xx', '4xx'], textStyle: { color: '#a0aec0' }, bottom: 0 },
    grid: { left: 100, right: 20, top: 10, bottom: 50 },
    xAxis: {
      type: 'value' as const,
      axisLabel: { color: '#a0aec0' },
      axisLine: { lineStyle: { color: '#2d3748' } }
    },
    yAxis: {
      type: 'category' as const,
      data: services,
      axisLabel: { color: '#a0aec0' },
      axisLine: { lineStyle: { color: '#2d3748' } }
    },
    series: [
      {
        name: '5xx',
        type: 'bar' as const,
        data: errors5xx.map(v => ({ value: v, itemStyle: { color: '#f44336' } })),
        label: { show: true, position: 'right', color: '#a0aec0' }
      },
      {
        name: '4xx',
        type: 'bar' as const,
        data: errors4xx.map(v => ({ value: v, itemStyle: { color: '#ff9800' } })),
        label: { show: true, position: 'right', color: '#a0aec0' }
      }
    ]
  }
})

async function loadTrendData() {
  try {
    const data = await logApi.getErrorTrend(undefined, undefined, 'hour') as any
    store.setErrorTrend(data.trend || [])
  } catch (e) {
    console.error('Load trend failed:', e)
  }
}

onMounted(() => {
  loadTrendData()
})
</script>

<style scoped>
.trends-view {
  height: 100%;
}
.error {
  color: #f44336 !important;
}
.warning {
  color: #ff9800 !important;
}
</style>
