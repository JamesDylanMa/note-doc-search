<template>
  <aside class="detail-panel">
    <div class="panel-header">
      <span class="panel-title">{{ title }}</span>
      <button class="close-btn" @click="ui.closePanel()">✕</button>
    </div>
    <div class="panel-body">
      <GraphView v-if="ui.panelContent?.type === 'graph'" :doc-id="ui.panelContent.docId" />
      <div v-else-if="ui.panelContent?.type === 'doc-detail'" class="doc-detail">
        <p>문서 ID: {{ ui.panelContent.docId }}</p>
      </div>
    </div>
  </aside>
</template>

<script setup>
import { computed } from 'vue'
import { useUiStore } from '../../stores/ui'
import GraphView from '../graph/GraphView.vue'

const ui = useUiStore()
const title = computed(() => {
  if (ui.panelContent?.type === 'graph') return '🔗 문서 관계 그래프'
  if (ui.panelContent?.type === 'doc-detail') return '📄 문서 상세'
  return ''
})
</script>

<style scoped>
.detail-panel {
  width: var(--panel-width); background: var(--bg-primary); border-left: 1px solid var(--border);
  display: flex; flex-direction: column; flex-shrink: 0;
}
.panel-header {
  padding: 10px 16px; border-bottom: 1px solid var(--border);
  display: flex; align-items: center; justify-content: space-between;
}
.panel-title { font-size: 12px; font-weight: 600; }
.close-btn {
  background: var(--bg-tertiary); border: none; border-radius: var(--radius-sm);
  padding: 2px 8px; cursor: pointer; color: var(--text-muted);
}
.panel-body { flex: 1; overflow: auto; }
</style>
