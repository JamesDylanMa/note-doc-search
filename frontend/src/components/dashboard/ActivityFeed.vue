<template>
  <div class="activity-card">
    <h3>최근 활동</h3>
    <div class="activity-list">
      <div v-for="(a, i) in activities" :key="i" class="activity-item">
        <span class="dot" :style="{ color: dotColor(a.type) }">●</span>
        <span class="msg">{{ a.message }}</span>
        <span class="time">{{ timeAgo(a.timestamp) }}</span>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({ activities: { type: Array, default: () => [] } })

const dotColors = { upload: '#16a34a', classify: '#3b82f6', llm: '#f59e0b', alert: '#ef4444', graph: '#8b5cf6' }
function dotColor(type) { return dotColors[type] || '#6b7280' }
function timeAgo(ts) {
  const diff = Math.floor((Date.now() - new Date(ts).getTime()) / 1000)
  if (diff < 60) return `${diff}초 전`
  if (diff < 3600) return `${Math.floor(diff / 60)}분 전`
  if (diff < 86400) return `${Math.floor(diff / 3600)}시간 전`
  return `${Math.floor(diff / 86400)}일 전`
}
</script>

<style scoped>
.activity-card { background: var(--bg-primary); border: 1px solid var(--border); border-radius: var(--radius-md); padding: 16px; }
.activity-card h3 { font-size: 14px; font-weight: 600; margin-bottom: 12px; }
.activity-item { display: flex; align-items: center; gap: 6px; padding: 6px 0; border-bottom: 1px solid var(--bg-tertiary); font-size: 12px; }
.activity-item:last-child { border-bottom: none; }
.msg { flex: 1; color: var(--text-secondary); }
.time { color: var(--text-placeholder); font-size: 11px; }
</style>
