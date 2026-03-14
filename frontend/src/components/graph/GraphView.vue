<template>
  <div class="graph-container" ref="containerRef">
    <svg ref="svgRef"></svg>
    <GraphLegend />
  </div>
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'
import * as d3 from 'd3'
import api from '../../api/client'
import GraphLegend from './GraphLegend.vue'

const props = defineProps({ docId: String })
const containerRef = ref(null)
const svgRef = ref(null)

const typeColors = {
  '계약서': '#3b82f6', '시방서': '#16a34a', '보고서': '#eab308', '설계도면': '#6366f1',
  '착공신고서': '#10b981', '기성신청서': '#f59e0b', '공사도급계약서': '#ec4899',
  '품질관리계획서': '#8b5cf6', '안전관리계획서': '#a855f7', '설계변경서': '#14b8a6',
}

async function renderGraph(docId) {
  if (!docId || !svgRef.value) return
  const data = await api.getGraph(docId)
  const svg = d3.select(svgRef.value)
  svg.selectAll('*').remove()

  const width = containerRef.value?.clientWidth || 400
  const height = containerRef.value?.clientHeight - 40 || 360

  svg.attr('width', width).attr('height', height)

  const simulation = d3.forceSimulation(data.nodes)
    .force('link', d3.forceLink(data.edges).id(d => d.id).distance(100))
    .force('charge', d3.forceManyBody().strength(-200))
    .force('center', d3.forceCenter(width / 2, height / 2))

  const link = svg.append('g')
    .selectAll('line').data(data.edges).join('line')
    .attr('stroke', '#cbd5e1').attr('stroke-width', 1.5)
    .attr('stroke-opacity', d => d.similarity || 0.5)

  const node = svg.append('g')
    .selectAll('g').data(data.nodes).join('g')
    .call(d3.drag().on('start', dragstarted).on('drag', dragged).on('end', dragended))

  node.append('circle')
    .attr('r', d => d.id === docId ? 24 : 18)
    .attr('fill', d => typeColors[d.doc_type] || '#94a3b8')
    .attr('stroke', '#fff').attr('stroke-width', 2)
    .style('cursor', 'pointer')

  node.append('text')
    .text(d => d.name?.substring(0, 6) || d.id.substring(0, 6))
    .attr('text-anchor', 'middle').attr('dy', '0.35em')
    .attr('font-size', d => d.id === docId ? '9px' : '8px')
    .attr('fill', 'white').attr('font-weight', '600')
    .style('pointer-events', 'none')

  node.append('title').text(d => `${d.name} (${d.doc_type})`)

  simulation.on('tick', () => {
    link.attr('x1', d => d.source.x).attr('y1', d => d.source.y)
        .attr('x2', d => d.target.x).attr('y2', d => d.target.y)
    node.attr('transform', d => `translate(${d.x},${d.y})`)
  })

  function dragstarted(event, d) { if (!event.active) simulation.alphaTarget(0.3).restart(); d.fx = d.x; d.fy = d.y }
  function dragged(event, d) { d.fx = event.x; d.fy = event.y }
  function dragended(event, d) { if (!event.active) simulation.alphaTarget(0); d.fx = null; d.fy = null }
}

onMounted(() => renderGraph(props.docId))
watch(() => props.docId, (id) => renderGraph(id))
</script>

<style scoped>
.graph-container { width: 100%; height: 100%; position: relative; background: var(--bg-secondary); }
svg { width: 100%; height: calc(100% - 40px); }
</style>
