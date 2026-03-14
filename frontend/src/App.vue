<template>
  <div class="app-layout">
    <AppSidebar />
    <main class="main-content">
      <router-view />
    </main>
    <DetailPanel v-if="ui.panelOpen" />
  </div>
</template>

<script setup>
import AppSidebar from './components/layout/AppSidebar.vue'
import DetailPanel from './components/layout/DetailPanel.vue'
import { useUiStore } from './stores/ui'

const ui = useUiStore()
</script>

<style scoped>
.app-layout { display: flex; height: 100vh; overflow: hidden; }
.main-content { flex: 1; display: flex; flex-direction: column; overflow: hidden; }
</style>
