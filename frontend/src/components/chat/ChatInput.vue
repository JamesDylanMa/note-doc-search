<template>
  <div class="chat-input-area">
    <div class="input-wrapper">
      <input v-model="text" @keyup.enter="send" :placeholder="disabled ? 'AI가 응답 중...' : '무엇이든 물어보세요...'" :disabled="disabled" />
      <button @click="send" :disabled="!text.trim() || disabled">전송</button>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
const props = defineProps({ disabled: Boolean })
const emit = defineEmits(['send'])
const text = ref('')
function send() { if (!text.value.trim() || props.disabled) return; emit('send', text.value.trim()); text.value = '' }
</script>

<style scoped>
.chat-input-area { padding: 16px 32px; border-top: 1px solid var(--border); }
.input-wrapper {
  display: flex; gap: 8px; background: var(--bg-secondary); border: 1px solid var(--border);
  border-radius: var(--radius-lg); padding: 10px 16px;
}
.input-wrapper input {
  flex: 1; border: none; background: none; font-size: 14px; font-family: var(--font-family);
  outline: none; color: var(--text-primary);
}
.input-wrapper input::placeholder { color: var(--text-placeholder); }
.input-wrapper button {
  background: var(--accent); color: white; border: none; border-radius: var(--radius-sm);
  padding: 6px 16px; cursor: pointer; font-size: 12px; font-family: var(--font-family);
}
.input-wrapper button:disabled { opacity: 0.5; cursor: not-allowed; }
</style>
