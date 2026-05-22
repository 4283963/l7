<template>
  <div ref="chartRef" class="chart-container" :style="{ height: height }"></div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, watch, shallowRef } from 'vue'
import * as echarts from 'echarts'
import type { ECharts, EChartsOption } from 'echarts'

interface Props {
  option: EChartsOption
  height?: string
}

const props = withDefaults(defineProps<Props>(), {
  height: '350px'
})

const chartRef = ref<HTMLDivElement | null>(null)
const chartInstance = shallowRef<ECharts | null>(null)

function initChart() {
  if (!chartRef.value) return
  chartInstance.value = echarts.init(chartRef.value, 'dark')
  chartInstance.value.setOption(props.option)
}

function handleResize() {
  chartInstance.value?.resize()
}

onMounted(() => {
  initChart()
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
  chartInstance.value?.dispose()
})

watch(() => props.option, (newOption) => {
  chartInstance.value?.setOption(newOption, true)
}, { deep: true })

defineExpose({
  resize: handleResize
})
</script>

<style scoped>
.chart-container {
  width: 100%;
}
</style>
