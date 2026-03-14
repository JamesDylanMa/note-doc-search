<template>
  <div class="workspace-view">
    <ContextBanner v-if="wsStore.currentWorkspace" :doc-count="wsStore.currentWorkspace.document_ids?.length || 0" />
    <div class="workspace-body">
      <SourceDocList v-if="wsStore.currentWorkspace" :documents="wsStore.currentWorkspace.document_ids || []" @remove="wsStore.removeDocument" />
      <div class="workspace-main">
        <div class="messages-area">
          <div v-if="wsStore.messages.length === 0" class="empty-state">
            <h3>워크스페이스 모드</h3>
            <p>소스 문서에 대해 질문하세요</p>
            <QuickActions @action="handleAction" />
          </div>
          <div v-for="(msg, i) in wsStore.messages" :key="i" :class="['message', msg.role]">
            <div v-if="msg.role === 'user'" class="user-msg">{{ msg.content }}</div>
            <div v-else class="assistant-msg">
              <div class="msg-content" v-html="renderMarkdown(msg.content)"></div>
              <div v-if="msg.sources?.length" class="sources">
                <span v-for="s in msg.sources" :key="s.doc_id" class="source-tag">📄 {{ s.title || s.doc_id }}</span>
              </div>
            </div>
          </div>
        </div>
        <div class="input-area">
          <div class="input-wrapper">
            <input v-model="inputText" @keyup.enter="send" placeholder="소스 문서에 대해 질문하세요..." :disabled="wsStore.isStreaming" />
            <button @click="send" :disabled="!inputText.trim() || wsStore.isStreaming">전송</button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { marked } from 'marked'
import { useWorkspaceStore } from '../../stores/workspace'
import { useUiStore } from '../../stores/ui'
import ContextBanner from './ContextBanner.vue'
import SourceDocList from './SourceDocList.vue'
import QuickActions from './QuickActions.vue'

const route = useRoute()
const wsStore = useWorkspaceStore()
const ui = useUiStore()
const inputText = ref('')

onMounted(() => { ui.setMode('workspace') })

function renderMarkdown(text) { return text ? marked.parse(text, { breaks: true }) : '' }
function send() {
  if (!inputText.value.trim() || wsStore.isStreaming) return
  wsStore.sendQuery(inputText.value.trim())
  inputText.value = ''
}
function handleAction(prompt) { inputText.value = prompt; send() }
</script>

<style scoped>
.workspace-view { display: flex; flex-direction: column; height: 100%; }
.workspace-body { display: flex; flex: 1; overflow: hidden; }
.workspace-main { flex: 1; display: flex; flex-direction: column; }
.messages-area { flex: 1; overflow-y: auto; padding: 20px 32px; }
.empty-state { display: flex; flex-direction: column; align-items: center; justify-content: center; height: 100%; color: var(--text-muted); }
.empty-state h3 { margin-bottom: 4px; color: var(--text-primary); }
.message { margin-bottom: 16px; }
.message.user { display: flex; justify-content: flex-end; }
.user-msg { max-width: 70%; background: var(--accent); color: white; padding: 10px 14px; border-radius: 12px 12px 2px 12px; font-size: 14px; }
.assistant-msg { background: var(--bg-secondary); border: 1px solid var(--border); padding: 12px; border-radius: 2px 12px 12px 12px; max-width: 80%; font-size: 14px; line-height: 1.6; }
.sources { display: flex; gap: 4px; flex-wrap: wrap; margin-top: 8px; }
.source-tag { background: var(--bg-tertiary); padding: 2px 6px; border-radius: 4px; font-size: 10px; color: var(--text-muted); }
.input-area { padding: 16px 32px; border-top: 1px solid var(--border); }
.input-wrapper { display: flex; gap: 8px; background: var(--bg-secondary); border: 1px solid var(--border); border-radius: var(--radius-lg); padding: 10px 16px; }
.input-wrapper input { flex: 1; border: none; background: none; font-size: 14px; font-family: var(--font-family); outline: none; color: var(--text-primary); }
.input-wrapper button { background: var(--accent); color: white; border: none; border-radius: var(--radius-sm); padding: 6px 16px; cursor: pointer; font-size: 12px; font-family: var(--font-family); }
.input-wrapper button:disabled { opacity: 0.5; }
</style>
