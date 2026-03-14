<template>
  <div class="search-card" @click="$emit('open-graph', result.doc_id)">
    <div class="card-header">
      <DocTypeBadge :type="result.doc_type" />
      <span class="confidence">{{ Math.round(result.confidence * 100) }}%</span>
    </div>
    <div class="card-title">{{ result.title || result.doc_id }}</div>
    <div class="card-snippet">{{ result.snippet }}</div>
  </div>
</template>

<script setup>
import DocTypeBadge from '../common/DocTypeBadge.vue'
defineProps({ result: Object })
defineEmits(['open-graph', 'add-to-workspace'])
</script>

<style scoped>
.search-card {
  background: var(--bg-primary); border: 1px solid var(--border); border-radius: var(--radius-md);
  padding: 10px; width: 220px; cursor: pointer; font-size: 12px;
}
.search-card:hover { border-color: var(--accent-border); }
.card-header { display: flex; align-items: center; gap: 6px; margin-bottom: 4px; }
.confidence { color: var(--success); font-size: 11px; }
.card-title { font-weight: 600; color: var(--text-primary); margin-bottom: 2px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.card-snippet { color: var(--text-muted); font-size: 10px; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
</style>
