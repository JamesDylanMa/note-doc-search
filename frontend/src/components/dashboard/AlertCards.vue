<template>
  <div class="alerts-row">
    <div v-for="(alert, i) in alerts" :key="i" :class="['alert-card', alert.severity]">
      <div class="alert-title">{{ severityIcon(alert.severity) }} {{ alert.title }}</div>
      <div class="alert-msg">{{ alert.message }}</div>
    </div>
  </div>
</template>

<script setup>
defineProps({ alerts: { type: Array, default: () => [] } })
function severityIcon(s) { return s === 'danger' ? '🔴' : s === 'warning' ? '🟡' : '🔵' }
</script>

<style scoped>
.alerts-row { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; }
.alert-card { border-radius: var(--radius-md); padding: 12px; font-size: 12px; }
.alert-card.danger { background: #fef2f2; border: 1px solid #fecaca; }
.alert-card.warning { background: #fffbeb; border: 1px solid #fef08a; }
.alert-card.info { background: #eff6ff; border: 1px solid #bfdbfe; }
.alert-title { font-weight: 600; margin-bottom: 4px; }
.alert-card.danger .alert-title { color: #dc2626; }
.alert-card.warning .alert-title { color: #d97706; }
.alert-card.info .alert-title { color: #2563eb; }
.alert-msg { color: var(--text-secondary); line-height: 1.4; }
</style>
