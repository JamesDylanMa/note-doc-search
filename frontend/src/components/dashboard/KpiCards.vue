<template>
  <div class="kpi-row">
    <div class="kpi-card" v-for="kpi in kpis" :key="kpi.label">
      <div class="kpi-label">{{ kpi.label }}</div>
      <div class="kpi-value" :style="{ color: kpi.color }">{{ kpi.value.toLocaleString() }}</div>
      <div class="kpi-sub" :style="{ color: kpi.subColor || '#6b7280' }">{{ kpi.sub }}</div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
const props = defineProps({ stats: Object })
const kpis = computed(() => [
  { label: '전체 문서', value: props.stats.total_docs, sub: `↑ 127 (오늘)`, color: '#111827', subColor: '#16a34a' },
  { label: '분류 완료', value: props.stats.classified, sub: `${((props.stats.classified / props.stats.total_docs) * 100).toFixed(1)}%`, color: '#16a34a' },
  { label: '미분류', value: props.stats.unclassified, sub: `LLM 대기 ${Math.min(props.stats.unclassified, 23)}건`, color: '#f59e0b', subColor: '#f59e0b' },
  { label: 'AI 사용량', value: props.stats.ai_usage.daily_count, sub: `/ ${props.stats.ai_usage.daily_limit.toLocaleString()} 일일한도`, color: '#3b82f6' },
])
</script>

<style scoped>
.kpi-row { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-bottom: 20px; }
.kpi-card { background: var(--bg-primary); border: 1px solid var(--border); border-radius: var(--radius-md); padding: 16px; }
.kpi-label { font-size: 12px; color: var(--text-muted); margin-bottom: 4px; }
.kpi-value { font-size: 28px; font-weight: 700; }
.kpi-sub { font-size: 11px; margin-top: 2px; }
</style>
