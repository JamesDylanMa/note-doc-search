<template>
  <div :class="['message-bubble', message.role]">
    <div v-if="message.role === 'assistant'" class="avatar">🤖</div>
    <div class="bubble-content">
      <div v-if="message.role === 'user'" class="user-bubble">{{ message.content }}</div>
      <div v-else class="assistant-bubble">
        <div v-if="message.search_results?.length" class="search-results">
          <SearchResultCard v-for="(r, i) in message.search_results" :key="i" :result="r" @open-graph="$emit('open-graph', r.doc_id)" @add-to-workspace="$emit('add-to-workspace', r)" />
        </div>
        <MarkdownRenderer :content="message.content" />
        <span v-if="isStreaming && isLast" class="cursor">▌</span>
        <div v-if="message.search_results?.length && !isStreaming" class="action-buttons">
          <button @click="$emit('open-graph', message.search_results[0].doc_id)">🔗 관계 그래프</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import SearchResultCard from './SearchResultCard.vue'
import MarkdownRenderer from '../common/MarkdownRenderer.vue'

defineProps({ message: Object, isLast: Boolean, isStreaming: Boolean })
defineEmits(['open-graph', 'add-to-workspace'])
</script>

<style scoped>
.message-bubble { display: flex; gap: 8px; margin-bottom: 16px; }
.message-bubble.user { justify-content: flex-end; }
.avatar {
  width: 28px; height: 28px; background: var(--bg-tertiary); border-radius: 50%;
  display: flex; align-items: center; justify-content: center; font-size: 14px; flex-shrink: 0;
}
.user-bubble {
  max-width: 70%; background: var(--accent); color: white; padding: 10px 14px;
  border-radius: 12px 12px 2px 12px; font-size: 14px; line-height: 1.5;
}
.assistant-bubble {
  max-width: 80%; background: var(--bg-secondary); border: 1px solid var(--border);
  padding: 12px; border-radius: 2px 12px 12px 12px; font-size: 14px; line-height: 1.6;
}
.search-results { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 8px; }
.cursor { animation: blink 1s infinite; color: var(--accent); }
@keyframes blink { 0%, 50% { opacity: 1; } 51%, 100% { opacity: 0; } }
.action-buttons { display: flex; gap: 6px; margin-top: 8px; }
.action-buttons button {
  background: var(--accent-light); color: var(--accent); border: 1px solid var(--accent-border);
  border-radius: var(--radius-sm); padding: 4px 10px; font-size: 11px; cursor: pointer; font-family: var(--font-family);
}
</style>
