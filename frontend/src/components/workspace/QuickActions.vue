<template>
  <div class="quick-actions">
    <button v-for="action in actions" :key="action.label" @click="$emit('action', action.prompt)">
      {{ action.icon }} {{ action.label }}
    </button>
  </div>
</template>

<script setup>
defineEmits(['action'])
const actions = [
  { icon: '📝', label: '요약', prompt: '이 문서들을 요약해줘' },
  { icon: '🔍', label: '비교', prompt: '이 문서들을 비교 분석해줘' },
  { icon: '✅', label: '체크리스트', prompt: '이 문서들에서 누락된 항목을 체크리스트로 확인해줘' },
  { icon: '⚠️', label: '이상치', prompt: '이 문서들에서 이상한 점이나 모순을 찾아줘' },
  { icon: '📊', label: '표 추출', prompt: '이 문서들에서 주요 데이터를 표로 정리해줘' },
]
</script>

<style scoped>
.quick-actions { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 16px; justify-content: center; }
.quick-actions button {
  background: var(--bg-tertiary); border: none; padding: 6px 12px; border-radius: var(--radius-sm);
  font-size: 12px; cursor: pointer; color: var(--text-secondary); font-family: var(--font-family);
}
.quick-actions button:hover { background: var(--accent-light); color: var(--accent); }
</style>
