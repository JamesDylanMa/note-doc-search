<template>
  <span class="badge" :style="{ background: colors[type]?.bg || '#f3f4f6', color: colors[type]?.text || '#374151' }">{{ type }}</span>
</template>

<script setup>
defineProps({ type: String })
const colors = {
  '계약서': { bg: '#dbeafe', text: '#1e40af' },
  '시방서': { bg: '#dcfce7', text: '#166534' },
  '보고서': { bg: '#fef3c7', text: '#92400e' },
  '설계도면': { bg: '#e0e7ff', text: '#3730a3' },
  '품질시험성적서': { bg: '#fce7f3', text: '#9d174d' },
  '안전관리계획서': { bg: '#f3e8ff', text: '#6b21a8' },
  '공사일보': { bg: '#ccfbf1', text: '#115e59' },
  '감리보고서': { bg: '#fef2f2', text: '#991b1b' },
  '착공신고서': { bg: '#ecfdf5', text: '#065f46' },
  '기성신청서': { bg: '#fff7ed', text: '#9a3412' },
  '공사도급계약서': { bg: '#dbeafe', text: '#1e40af' },
  '품질관리계획서': { bg: '#fce7f3', text: '#9d174d' },
  '설계변경서': { bg: '#e0e7ff', text: '#3730a3' },
}
</script>

<style scoped>
.badge { padding: 2px 8px; border-radius: 4px; font-size: 10px; font-weight: 500; white-space: nowrap; }
</style>
