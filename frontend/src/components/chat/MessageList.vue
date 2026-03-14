<template>
  <div class="message-list" ref="listRef">
    <div v-if="messages.length === 0" class="empty-state">
      <div class="empty-icon">🤖</div>
      <h2>DocuAI</h2>
      <p>건설 문서에 대해 무엇이든 물어보세요</p>
      <div class="suggestions">
        <button v-for="s in suggestions" :key="s" @click="$emit('send', s)">{{ s }}</button>
      </div>
    </div>
    <MessageBubble v-for="(msg, i) in messages" :key="i" :message="msg" :is-last="i === messages.length - 1" :is-streaming="isStreaming && i === messages.length - 1" @open-graph="$emit('open-graph', $event)" @add-to-workspace="$emit('add-to-workspace', $event)" />
  </div>
</template>

<script setup>
import { ref, watch, nextTick } from 'vue'
import MessageBubble from './MessageBubble.vue'

const props = defineProps({ messages: Array, isStreaming: Boolean })
defineEmits(['open-graph', 'add-to-workspace', 'send'])
const listRef = ref(null)

const suggestions = ['A프로젝트 계약서 찾아줘', '최근 품질시험 결과 요약', '시방서와 계약서 비교 분석']

watch(() => props.messages.length, () => { nextTick(() => { if (listRef.value) listRef.value.scrollTop = listRef.value.scrollHeight }) })
watch(() => props.messages[props.messages.length - 1]?.content, () => { nextTick(() => { if (listRef.value) listRef.value.scrollTop = listRef.value.scrollHeight }) })
</script>

<style scoped>
.message-list { flex: 1; overflow-y: auto; padding: 24px 32px; }
.empty-state { display: flex; flex-direction: column; align-items: center; justify-content: center; height: 100%; }
.empty-icon { font-size: 48px; margin-bottom: 16px; }
.empty-state h2 { font-size: 24px; color: var(--text-primary); margin-bottom: 4px; }
.empty-state p { color: var(--text-muted); margin-bottom: 24px; }
.suggestions { display: flex; gap: 8px; flex-wrap: wrap; justify-content: center; }
.suggestions button {
  background: var(--bg-secondary); border: 1px solid var(--border); border-radius: var(--radius-md);
  padding: 8px 16px; font-size: 13px; cursor: pointer; color: var(--text-secondary); font-family: var(--font-family);
}
.suggestions button:hover { border-color: var(--accent); color: var(--accent); }
</style>
