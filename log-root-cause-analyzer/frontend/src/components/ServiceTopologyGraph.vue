<template>
  <div ref="graphContainer" class="g6-container" :style="{ height: height }"></div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, watch, shallowRef, nextTick } from 'vue'
import G6, { Graph, NodeConfig, EdgeConfig } from '@antv/g6'

interface Props {
  nodes: NodeConfig[]
  edges: EdgeConfig[]
  height?: string
  errorEdges?: Set<string>
  onNodeClick?: (node: NodeConfig) => void
}

const props = withDefaults(defineProps<Props>(), {
  height: '550px',
  errorEdges: () => new Set()
})

const emit = defineEmits<{
  (e: 'node-click', node: NodeConfig): void
}>()

const graphContainer = ref<HTMLDivElement | null>(null)
const graph = shallowRef<Graph | null>(null)

function initGraph() {
  if (!graphContainer.value) return

  const width = graphContainer.value.scrollWidth
  const height = graphContainer.value.scrollHeight

  graph.value = new G6.Graph({
    container: graphContainer.value,
    width,
    height,
    fitView: true,
    fitViewPadding: 60,
    modes: {
      default: ['drag-canvas', 'zoom-canvas', 'drag-node', 'click-select']
    },
    layout: {
      type: 'force',
      preventOverlap: true,
      nodeStrength: -50,
      edgeStrength: 0.3,
      linkDistance: 150,
      center: [width / 2, height / 2]
    },
    defaultNode: {
      size: 40,
      style: {
        fill: '#1e3a5f',
        stroke: '#00d9ff',
        lineWidth: 2,
        shadowColor: '#00d9ff',
        shadowBlur: 10
      },
      labelCfg: {
        style: {
          fill: '#00d9ff',
          fontSize: 12,
          fontWeight: 'bold'
        },
        position: 'bottom'
      }
    },
    defaultEdge: {
      size: 2,
      style: {
        stroke: '#4a5568',
        lineWidth: 2,
        endArrow: {
          path: G6.Arrow.triangle(8, 10, 0),
          fill: '#4a5568'
        }
      }
    },
    nodeStateStyles: {
      selected: {
        stroke: '#ff9800',
        lineWidth: 4,
        shadowColor: '#ff9800',
        shadowBlur: 20
      }
    },
    edgeStateStyles: {
      error: {
        stroke: '#f44336',
        lineWidth: 4,
        shadowColor: '#f44336',
        shadowBlur: 15,
        endArrow: {
          path: G6.Arrow.triangle(10, 12, 0),
          fill: '#f44336'
        }
      }
    }
  })

  graph.value.on('node:click', (evt: any) => {
    emit('node-click', evt.item.getModel() as NodeConfig)
  })
}

function renderGraph() {
  if (!graph.value) return

  const errorSet = props.errorEdges

  const nodes: NodeConfig[] = props.nodes.map((n: any) => ({
    ...n,
    label: n.name || n.id
  }))

  const edges: EdgeConfig[] = props.edges.map((e: any) => {
    const edgeKey = `${e.source}_${e.target}`
    const isError = errorSet.has(edgeKey) || e.has_errors
    return {
      ...e,
      source: e.source,
      target: e.target,
      style: {
        stroke: isError ? '#f44336' : '#4a5568',
        lineWidth: isError ? 4 : 2,
        shadowColor: isError ? '#f44336' : 'transparent',
        shadowBlur: isError ? 15 : 0,
        endArrow: {
          path: G6.Arrow.triangle(isError ? 10 : 8, isError ? 12 : 10, 0),
          fill: isError ? '#f44336' : '#4a5568'
        }
      },
      label: isError ? '⚠ ERROR' : undefined,
      labelCfg: isError ? {
        style: {
          fill: '#f44336',
          fontSize: 11,
          fontWeight: 'bold'
        }
      } : undefined
    }
  })

  graph.value.data({ nodes, edges })
  graph.value.render()
}

function handleResize() {
  if (!graph.value || !graphContainer.value) return
  const width = graphContainer.value.scrollWidth
  const height = graphContainer.value.scrollHeight
  graph.value.changeSize(width, height)
  graph.value.fitView(60)
}

onMounted(() => {
  nextTick(() => {
    initGraph()
    renderGraph()
  })
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
  if (graph.value) {
    graph.value.destroy()
  }
})

watch(() => [props.nodes, props.edges, props.errorEdges], () => {
  renderGraph()
}, { deep: true })

defineExpose({
  refresh: () => renderGraph()
})
</script>

<style scoped>
.g6-container {
  width: 100%;
  background: #0a0a14;
  border: 1px solid #2d3748;
  border-radius: 6px;
}
</style>
