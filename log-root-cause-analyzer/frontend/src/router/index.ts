import { createRouter, createWebHistory, RouteRecordRaw } from 'vue-router'

const routes: RouteRecordRaw[] = [
  {
    path: '/',
    redirect: '/topology'
  },
  {
    path: '/topology',
    name: 'Topology',
    component: () => import('@/views/TopologyView.vue'),
    meta: { title: '服务拓扑' }
  },
  {
    path: '/templates',
    name: 'Templates',
    component: () => import('@/views/TemplatesView.vue'),
    meta: { title: '日志模板' }
  },
  {
    path: '/trends',
    name: 'Trends',
    component: () => import('@/views/TrendsView.vue'),
    meta: { title: '错误趋势' }
  },
  {
    path: '/ingest',
    name: 'Ingest',
    component: () => import('@/views/IngestView.vue'),
    meta: { title: '日志注入' }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

export default router
