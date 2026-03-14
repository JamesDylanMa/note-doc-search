<template>
  <div class="dashboard">
    <div class="dashboard-header">
      <h2>대시보드</h2>
    </div>
    <div v-if="store.stats" class="dashboard-content">
      <KpiCards :stats="store.stats" />
      <div class="charts-row">
        <TypeChart :distribution="store.stats.type_distribution" />
        <ActivityFeed :activities="store.stats.recent_activities" />
      </div>
      <AlertCards :alerts="store.stats.alerts" />
    </div>
    <div v-else class="loading">데이터 로딩 중...</div>
  </div>
</template>

<script setup>
import { onMounted } from 'vue'
import { useDashboardStore } from '../../stores/dashboard'
import { useUiStore } from '../../stores/ui'
import KpiCards from './KpiCards.vue'
import TypeChart from './TypeChart.vue'
import ActivityFeed from './ActivityFeed.vue'
import AlertCards from './AlertCards.vue'

const store = useDashboardStore()
const ui = useUiStore()
onMounted(() => { ui.setMode('dashboard'); store.fetchStats() })
</script>

<style scoped>
.dashboard { padding: 24px; overflow-y: auto; height: 100%; }
.dashboard-header { margin-bottom: 20px; }
.dashboard-header h2 { font-size: 20px; font-weight: 700; }
.charts-row { display: grid; grid-template-columns: 2fr 1fr; gap: 16px; margin-bottom: 16px; }
.loading { display: flex; align-items: center; justify-content: center; height: 200px; color: var(--text-muted); }
</style>
