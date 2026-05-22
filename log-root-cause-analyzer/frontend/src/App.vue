<template>
  <el-container class="app-container">
    <el-header class="app-header">
      <div class="header-left">
        <el-icon :size="24"><Monitor /></el-icon>
        <h1>日志根因分析系统</h1>
      </div>
      <el-menu
        mode="horizontal"
        :default-active="activeMenu"
        @select="onMenuSelect"
        class="header-menu"
      >
        <el-menu-item index="topology">服务拓扑</el-menu-item>
        <el-menu-item index="templates">日志模板</el-menu-item>
        <el-menu-item index="trends">错误趋势</el-menu-item>
        <el-menu-item index="ingest">日志注入</el-menu-item>
      </el-menu>
      <div class="ws-status" :class="{ connected: wsConnected }">
        <el-dot :type="wsConnected ? 'success' : 'danger'" />
        {{ wsConnected ? 'WebSocket 已连接' : 'WebSocket 断开' }}
      </div>
    </el-header>

    <el-main class="app-main">
      <router-view />
    </el-main>

    <el-footer class="app-footer">
      Log Root Cause Analyzer &copy; 2024
    </el-footer>
  </el-container>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { Monitor } from '@element-plus/icons-vue'
import { ElDot } from 'element-plus'
import { useLogStore } from '@/stores/log'

const router = useRouter()
const logStore = useLogStore()

const activeMenu = ref('topology')
const wsConnected = computed(() => logStore.wsConnected)

function onMenuSelect(index: string) {
  activeMenu.value = index
  router.push(`/${index}`)
}

onMounted(() => {
  logStore.connectWebSocket()
})

onUnmounted(() => {
  logStore.disconnectWebSocket()
})
</script>

<style scoped>
.app-container {
  height: 100vh;
  display: flex;
  flex-direction: column;
}
.app-header {
  background: linear-gradient(135deg, #1a1a2e, #16213e);
  color: white;
  display: flex;
  align-items: center;
  padding: 0 24px;
  height: 64px !important;
  border-bottom: 3px solid #00d9ff;
}
.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-right: 40px;
}
.header-left h1 {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
  color: #00d9ff;
}
.header-menu {
  flex: 1;
  background: transparent;
  border-bottom: none;
}
.header-menu .el-menu-item {
  color: #a0aec0 !important;
  font-size: 14px;
}
.header-menu .el-menu-item:hover,
.header-menu .el-menu-item.is-active {
  background: rgba(0, 217, 255, 0.15) !important;
  color: #00d9ff !important;
}
.ws-status {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: #f44336;
  padding: 4px 12px;
  border-radius: 12px;
  background: rgba(244, 67, 54, 0.1);
}
.ws-status.connected {
  color: #4caf50;
  background: rgba(76, 175, 80, 0.1);
}
.app-main {
  flex: 1;
  padding: 16px;
  background: #0f0f1a;
  overflow: auto;
}
.app-footer {
  background: #1a1a2e;
  color: #4a5568;
  text-align: center;
  font-size: 12px;
  height: 32px !important;
  line-height: 32px !important;
}
</style>
