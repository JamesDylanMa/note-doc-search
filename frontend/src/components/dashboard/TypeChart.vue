<template>
  <div class="type-chart-card">
    <h3>문서 유형별 분포</h3>
    <div class="chart-container">
      <Bar v-if="chartData" :data="chartData" :options="chartOptions" />
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { Bar } from 'vue-chartjs'
import { Chart as ChartJS, CategoryScale, LinearScale, BarElement, Title, Tooltip } from 'chart.js'

ChartJS.register(CategoryScale, LinearScale, BarElement, Title, Tooltip)

const props = defineProps({ distribution: Object })

const chartData = computed(() => {
  if (!props.distribution) return null
  const labels = Object.keys(props.distribution)
  const data = Object.values(props.distribution)
  return {
    labels,
    datasets: [{
      data,
      backgroundColor: ['#3b82f6', '#60a5fa', '#93c5fd', '#bfdbfe', '#dbeafe', '#eff6ff', '#f1f5f9', '#e2e8f0', '#cbd5e1'],
      borderRadius: 4,
    }],
  }
})

const chartOptions = {
  responsive: true, maintainAspectRatio: false,
  plugins: { legend: { display: false }, tooltip: { callbacks: { label: (ctx) => `${ctx.parsed.y.toLocaleString()}건` } } },
  scales: { y: { beginAtZero: true, ticks: { font: { size: 10 } } }, x: { ticks: { font: { size: 9 } } } },
}
</script>

<style scoped>
.type-chart-card { background: var(--bg-primary); border: 1px solid var(--border); border-radius: var(--radius-md); padding: 16px; }
.type-chart-card h3 { font-size: 14px; font-weight: 600; margin-bottom: 12px; }
.chart-container { height: 200px; }
</style>
