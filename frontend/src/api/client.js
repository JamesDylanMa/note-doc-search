import axios from 'axios'

const api = axios.create({ baseURL: '/api', timeout: 10000 })

export default {
  getConversations: () => api.get('/conversations').then(r => r.data),
  getMessages: (id) => api.get(`/conversations/${id}/messages`).then(r => r.data),
  deleteConversation: (id) => api.delete(`/conversations/${id}`).then(r => r.data),
  getWorkspaces: () => api.get('/workspaces').then(r => r.data),
  createWorkspace: (data) => api.post('/workspace', data).then(r => r.data),
  patchWorkspace: (id, data) => api.patch(`/workspace/${id}`, data).then(r => r.data),
  deleteWorkspace: (id) => api.delete(`/workspace/${id}`).then(r => r.data),
  getDashboardStats: () => api.get('/dashboard/stats').then(r => r.data),
  getGraph: (docId) => api.get(`/graph/${docId}`).then(r => r.data),

  streamChat(message, conversationId, onEvent) {
    return fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message, conversation_id: conversationId }),
    }).then(async (response) => {
      const reader = response.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''
      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop()
        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try { onEvent(JSON.parse(line.slice(6))) } catch (e) {}
          }
        }
      }
    })
  },

  streamWorkspaceQuery(workspaceId, message, onEvent) {
    return fetch(`/api/workspace/${workspaceId}/query`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message }),
    }).then(async (response) => {
      const reader = response.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''
      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop()
        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try { onEvent(JSON.parse(line.slice(6))) } catch (e) {}
          }
        }
      }
    })
  },
}
