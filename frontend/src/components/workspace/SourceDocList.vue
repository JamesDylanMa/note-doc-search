<template>
  <div class="source-list">
    <div class="source-header">
      <span class="title">📁 소스 문서</span>
    </div>
    <div v-for="doc in documents" :key="doc" class="source-item">
      <span class="doc-icon">📄</span>
      <span class="doc-name">{{ doc }}</span>
      <button class="remove-btn" @click="$emit('remove', doc)">✕</button>
    </div>
    <div v-if="documents.length === 0" class="no-docs">문서가 없습니다</div>
  </div>
</template>

<script setup>
defineProps({ documents: { type: Array, default: () => [] } })
defineEmits(['remove'])
</script>

<style scoped>
.source-list { width: 220px; border-right: 1px solid var(--border); padding: 12px; flex-shrink: 0; overflow-y: auto; }
.source-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
.title { font-weight: 600; font-size: 12px; color: var(--text-secondary); }
.source-item {
  display: flex; align-items: center; gap: 4px; padding: 8px; background: var(--accent-light);
  border: 1px solid var(--accent-border); border-radius: var(--radius-md); margin-bottom: 6px; font-size: 11px;
}
.doc-icon { font-size: 10px; }
.doc-name { flex: 1; color: var(--accent); font-weight: 500; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.remove-btn { background: none; border: none; color: var(--accent-border); cursor: pointer; font-size: 10px; }
.no-docs { color: var(--text-placeholder); font-size: 11px; text-align: center; padding: 16px; }
</style>
