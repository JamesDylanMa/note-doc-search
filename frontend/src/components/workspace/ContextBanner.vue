<template>
  <div class="context-banner">
    <span>📁</span>
    <span class="label">워크스페이스 모드</span>
    <span class="detail">— {{ docCount }}개 문서 맥락에서 대화 중</span>
    <router-link to="/chat" class="switch-link">일반 대화로 전환</router-link>
  </div>
</template>

<script setup>
defineProps({ docCount: { type: Number, default: 0 } })
</script>

<style scoped>
.context-banner {
  padding: 10px 24px; background: #fefce8; border-bottom: 1px solid #fef08a;
  display: flex; align-items: center; gap: 8px; font-size: 12px;
}
.label { color: #92400e; font-weight: 500; }
.detail { color: #a16207; }
.switch-link { margin-left: auto; color: var(--accent); font-size: 11px; text-decoration: none; }
.switch-link:hover { text-decoration: underline; }
</style>
