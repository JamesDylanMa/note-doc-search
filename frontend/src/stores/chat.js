import { defineStore } from 'pinia'
import { ref } from 'vue'
import api from '../api/client'

export const useChatStore = defineStore('chat', () => {
  const conversations = ref([])
  const currentId = ref(null)
  const messages = ref([])
  const isStreaming = ref(false)

  async function fetchConversations() {
    conversations.value = await api.getConversations()
  }

  async function loadMessages(conversationId) {
    currentId.value = conversationId
    messages.value = await api.getMessages(conversationId)
  }

  async function sendMessage(text) {
    messages.value.push({ role: 'user', content: text, created_at: new Date().toISOString() })
    const assistantMsg = { role: 'assistant', content: '', search_results: null, related_docs: null, created_at: new Date().toISOString() }
    messages.value.push(assistantMsg)
    isStreaming.value = true

    try {
      await api.streamChat(text, currentId.value, (event) => {
        if (event.type === 'conversation_id') {
          currentId.value = event.id
        } else if (event.type === 'text') {
          assistantMsg.content += event.content
        } else if (event.type === 'search_results') {
          assistantMsg.search_results = event.results
        } else if (event.type === 'related_docs') {
          assistantMsg.related_docs = event.docs
        } else if (event.type === 'done') {
          isStreaming.value = false
        }
      })
    } catch (e) {
      assistantMsg.content += '\n\n⚠️ 연결 오류가 발생했습니다.'
      isStreaming.value = false
    }
    fetchConversations()
  }

  async function deleteConversation(id) {
    await api.deleteConversation(id)
    if (currentId.value === id) { currentId.value = null; messages.value = [] }
    await fetchConversations()
  }

  function newChat() {
    currentId.value = null
    messages.value = []
  }

  return { conversations, currentId, messages, isStreaming, fetchConversations, loadMessages, sendMessage, deleteConversation, newChat }
})
