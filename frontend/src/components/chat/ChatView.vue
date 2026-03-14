<template>
  <div class="chat-view">
    <MessageList :messages="chatStore.messages" :is-streaming="chatStore.isStreaming" @open-graph="openGraph" @add-to-workspace="addToWorkspace" />
    <ChatInput @send="handleSend" :disabled="chatStore.isStreaming" />
  </div>
</template>

<script setup>
import { onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import { useChatStore } from '../../stores/chat'
import { useUiStore } from '../../stores/ui'
import MessageList from './MessageList.vue'
import ChatInput from './ChatInput.vue'

const route = useRoute()
const chatStore = useChatStore()
const ui = useUiStore()

onMounted(() => {
  if (route.params.id) chatStore.loadMessages(route.params.id)
  ui.setMode('chat')
})
watch(() => route.params.id, (id) => { if (id) chatStore.loadMessages(id) })

function handleSend(text) { chatStore.sendMessage(text) }
function openGraph(docId) { ui.openPanel({ type: 'graph', docId }) }
function addToWorkspace(doc) { /* 2차 구현 */ }
</script>

<style scoped>
.chat-view { display: flex; flex-direction: column; height: 100%; }
</style>
