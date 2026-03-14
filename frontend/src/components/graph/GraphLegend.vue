<template>
  <div class="legend">
    <span v-for="item in items" :key="item.label" class="legend-item">
      <span class="dot" :style="{ background: item.color }"></span>
      {{ item.label }}
    </span>
  </div>
</template>

<script setup>
const items = [
  { label: '계약', color: '#3b82f6' }, { label: '시방', color: '#16a34a' },
  { label: '보고', color: '#eab308' }, { label: '설계', color: '#6366f1' },
  { label: '품질', color: '#8b5cf6' }, { label: '안전', color: '#a855f7' },
  { label: '시공', color: '#14b8a6' }, { label: '행정', color: '#10b981' },
]
</script>

<style scoped>
.legend {
  position: absolute; bottom: 0; left: 0; right: 0; padding: 8px 16px;
  display: flex; gap: 12px; flex-wrap: wrap; font-size: 10px; color: var(--text-muted);
  border-top: 1px solid var(--border); background: var(--bg-primary);
}
.legend-item { display: flex; align-items: center; gap: 4px; }
.dot { width: 8px; height: 8px; border-radius: 50%; }
</style>
