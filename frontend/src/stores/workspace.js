import { defineStore } from 'pinia'
import { ref } from 'vue'
import api from '../api/client'

export const useWorkspaceStore = defineStore('workspace', () => {
  const workspaces = ref([])
  const currentWorkspace = ref(null)
  const messages = ref([])
  const isStreaming = ref(false)

  async function fetchWorkspaces() {
    workspaces.value = await api.getWorkspaces()
  }

  async function createWorkspace(name, documentIds) {
    const ws = await api.createWorkspace({ name, document_ids: documentIds })
    currentWorkspace.value = ws
    messages.value = []
    await fetchWorkspaces()
    return ws
  }

  async function addDocument(docId) {
    if (!currentWorkspace.value) return
    const ws = await api.patchWorkspace(currentWorkspace.value.workspace_id, { add_document_ids: [docId], remove_document_ids: [] })
    currentWorkspace.value = ws
  }

  async function removeDocument(docId) {
    if (!currentWorkspace.value) return
    const ws = await api.patchWorkspace(currentWorkspace.value.workspace_id, { add_document_ids: [], remove_document_ids: [docId] })
    currentWorkspace.value = ws
  }

  async function sendQuery(text) {
    if (!currentWorkspace.value) return
    messages.value.push({ role: 'user', content: text, created_at: new Date().toISOString() })
    const assistantMsg = { role: 'assistant', content: '', sources: [], created_at: new Date().toISOString() }
    messages.value.push(assistantMsg)
    isStreaming.value = true

    try {
      await api.streamWorkspaceQuery(currentWorkspace.value.workspace_id, text, (event) => {
        if (event.type === 'text') {
          assistantMsg.content += event.content
          if (event.sources) assistantMsg.sources = event.sources
        } else if (event.type === 'done') {
          isStreaming.value = false
        }
      })
    } catch (e) {
      assistantMsg.content += '\n\n⚠️ 연결 오류가 발생했습니다.'
      isStreaming.value = false
    }
  }

  return { workspaces, currentWorkspace, messages, isStreaming, fetchWorkspaces, createWorkspace, addDocument, removeDocument, sendQuery }
})
