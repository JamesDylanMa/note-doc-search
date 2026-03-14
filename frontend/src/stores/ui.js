import { defineStore } from 'pinia'
import { ref } from 'vue'

export const useUiStore = defineStore('ui', () => {
  const panelOpen = ref(false)
  const panelContent = ref(null)
  const currentMode = ref('chat')

  function openPanel(content) { panelContent.value = content; panelOpen.value = true }
  function closePanel() { panelOpen.value = false; panelContent.value = null }
  function setMode(mode) { currentMode.value = mode }

  return { panelOpen, panelContent, currentMode, openPanel, closePanel, setMode }
})
