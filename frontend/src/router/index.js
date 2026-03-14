import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  { path: '/', redirect: '/chat' },
  { path: '/chat', name: 'chat', component: () => import('../components/chat/ChatView.vue') },
  { path: '/chat/:id', name: 'chat-conversation', component: () => import('../components/chat/ChatView.vue') },
  { path: '/workspace/:id', name: 'workspace', component: () => import('../components/workspace/WorkspaceView.vue') },
  { path: '/dashboard', name: 'dashboard', component: () => import('../components/dashboard/DashboardView.vue') },
]

export default createRouter({ history: createWebHistory(), routes })
