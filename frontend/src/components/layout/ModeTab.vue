<template>
  <div class="mode-tabs">
    <button v-for="tab in tabs" :key="tab.key" :class="{ active: ui.currentMode === tab.key }"
      @click="switchMode(tab.key)">
      {{ tab.icon }} {{ tab.label }}
    </button>
  </div>
</template>

<script setup>
import { useRouter } from 'vue-router'
import { useUiStore } from '../../stores/ui'

const router = useRouter()
const ui = useUiStore()
const tabs = [
  { key: 'chat', icon: '💬', label: '대화' },
  { key: 'workspace', icon: '📁', label: '워크스페이스' },
  { key: 'dashboard', icon: '📊', label: '대시보드' },
]

function switchMode(mode) {
  ui.setMode(mode)
  if (mode === 'chat') router.push('/chat')
  else if (mode === 'dashboard') router.push('/dashboard')
}
</script>

<style scoped>
.mode-tabs { display: flex; gap: 2px; }
.mode-tabs button {
  flex: 1; padding: 8px 4px; border: none; background: none; border-radius: var(--radius-sm);
  font-size: 10px; color: var(--text-muted); cursor: pointer; font-family: var(--font-family);
}
.mode-tabs button.active { background: var(--accent-light); color: var(--accent); font-weight: 600; }
</style>
