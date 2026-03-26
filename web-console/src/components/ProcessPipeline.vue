<template>
  <div class="pipeline" v-if="meta">
    <div class="step" :class="{ active: true }">
      <span class="label">意图识别</span>
      <span class="value">{{ meta.intent }}</span>
      <span class="detail" v-if="meta.words">{{ meta.words.join(' | ') }}</span>
    </div>
    <span class="arrow">→</span>
    <div class="step" :class="{ active: meta.rewritten }">
      <span class="label">查询改写</span>
      <span class="value" v-if="meta.rewritten">{{ meta.original_query }} → {{ entry.text }}</span>
      <span class="value muted" v-else>无改写</span>
    </div>
    <span class="arrow">→</span>
    <div class="step" :class="{ active: true, success: entry.status === 'success', error: entry.status === 'error' }">
      <span class="label">路由</span>
      <span class="value">{{ routeLabel }}</span>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({ entry: Object })

const meta = computed(() => props.entry?.response?.meta)
const routeLabel = computed(() => {
  const type = props.entry?.response?.type || meta.value?.intent
  const map = { flight: '/api/flight', hotel: '/api/hotel', poi: '/api/poi', general: '/api/search', combined: '并行 x3' }
  return map[type] || '/api/search'
})
</script>

<style scoped>
.pipeline {
  display: flex; align-items: stretch; gap: 4px;
  background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius);
  padding: 12px; overflow-x: auto;
}
.step {
  flex: 1; padding: 8px 12px; border-radius: var(--radius);
  background: var(--bg); border: 1px solid var(--border);
}
.step.success { border-color: var(--success); }
.step.error { border-color: var(--error); }
.label { display: block; font-size: 10px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 4px; }
.value { display: block; font-size: 13px; font-family: var(--mono); }
.value.muted { color: var(--muted); }
.detail { display: block; font-size: 11px; color: var(--muted); margin-top: 2px; }
.arrow { display: flex; align-items: center; color: var(--muted); font-size: 16px; padding: 0 4px; }
</style>
