<template>
  <aside class="sidebar">
    <div class="sidebar-header">
      <div class="logo"><div class="logo-icon">D</div><span>DocuAI</span></div>
      <button class="new-chat-btn" @click="chatStore.newChat(); $router.push('/chat')">+ 새 대화</button>
    </div>
    <div class="conversation-list">
      <div v-for="conv in chatStore.conversations" :key="conv.id"
        :class="['conv-item', { active: chatStore.currentId === conv.id }]"
        @click="chatStore.loadMessages(conv.id); $router.push(`/chat/${conv.id}`)">
        {{ conv.title }}
      </div>
    </div>
    <div class="sidebar-footer">
      <ModeTab />
    </div>
  </aside>
</template>

<script setup>
import { onMounted } from 'vue'
import { useChatStore } from '../../stores/chat'
import ModeTab from './ModeTab.vue'

const chatStore = useChatStore()
onMounted(() => chatStore.fetchConversations())
</script>

<style scoped>
.sidebar {
  width: var(--sidebar-width); background: var(--bg-primary); border-right: 1px solid var(--border);
  display: flex; flex-direction: column; flex-shrink: 0;
}
.sidebar-header { padding: 16px; border-bottom: 1px solid var(--border); }
.logo { display: flex; align-items: center; gap: 8px; margin-bottom: 12px; }
.logo-icon {
  width: 28px; height: 28px; background: var(--accent); border-radius: var(--radius-sm);
  display: flex; align-items: center; justify-content: center; color: white; font-weight: 700; font-size: 12px;
}
.logo span { font-weight: 700; font-size: 14px; }
.new-chat-btn {
  width: 100%; padding: 8px; background: var(--bg-tertiary); border: none; border-radius: var(--radius-md);
  cursor: pointer; font-family: var(--font-family); color: var(--text-muted);
}
.conversation-list { flex: 1; overflow-y: auto; padding: 8px; }
.conv-item {
  padding: 8px; border-radius: var(--radius-sm); cursor: pointer; font-size: 12px;
  color: var(--text-secondary); margin-bottom: 2px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.conv-item:hover { background: var(--bg-secondary); }
.conv-item.active { background: var(--accent-light); color: var(--accent); }
.sidebar-footer { border-top: 1px solid var(--border); padding: 8px; }
</style>
