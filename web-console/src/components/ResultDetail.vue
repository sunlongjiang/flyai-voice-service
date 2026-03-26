<template>
  <div class="result-detail" v-if="entry">
    <ProcessPipeline :entry="entry" />

    <!-- TTS Summary -->
    <div class="section" v-if="entry.response?.summary">
      <div class="section-header">TTS 摘要</div>
      <div class="summary-box">{{ entry.response.summary }}</div>
    </div>

    <!-- Error -->
    <div class="section error-section" v-if="entry.status === 'error'">
      <div class="section-header">错误信息</div>
      <div class="error-box">
        <strong>{{ entry.response?.error }}</strong>: {{ entry.response?.message }}
      </div>
    </div>

    <!-- Performance -->
    <div class="section">
      <div class="section-header">性能指标</div>
      <div class="metrics">
        <span class="metric">延迟: <strong>{{ entry.latencyMs }}ms</strong></span>
        <span class="metric">缓存: <strong>{{ entry.response?.meta?.cached ? 'hit' : 'miss' }}</strong></span>
        <span class="metric" v-if="entry.response?.meta?.rewritten">改写: <strong>是</strong></span>
        <span class="metric">状态: <strong>{{ entry.statusCode }}</strong></span>
      </div>
    </div>

    <!-- Combined Sub-results -->
    <div class="section" v-if="entry.response?.raw?.combined">
      <div class="section-header">组合搜索子结果</div>
      <div class="combined-tags">
        <span
          v-for="(result, key) in entry.response.raw.data"
          :key="key"
          class="combined-tag"
          :class="{ success: result.success, error: !result.success }"
          @click="expandedSub = expandedSub === key ? null : key"
        >
          {{ labelMap[key] || key }}
          {{ result.success ? '✓' : '✗' }}
          <span v-if="result.duration" class="sub-dur">{{ result.duration }}ms</span>
        </span>
      </div>
      <JsonViewer v-if="expandedSub" :data="entry.response.raw.data[expandedSub]" />
    </div>

    <!-- Raw JSON -->
    <div class="section">
      <div class="section-header">
        原始 JSON
        <button class="toggle-btn" @click="showJson = !showJson">{{ showJson ? '折叠' : '展开' }}</button>
      </div>
      <JsonViewer v-if="showJson" :data="entry.response" />
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { useQueryStore } from '../stores/query.js'
import ProcessPipeline from './ProcessPipeline.vue'
import JsonViewer from './JsonViewer.vue'

const store = useQueryStore()
const entry = computed(() => store.current)
const showJson = ref(false)
const expandedSub = ref(null)

const labelMap = { flight: '机票', hotel: '酒店', poi: '景点' }

watch(entry, () => { showJson.value = false; expandedSub.value = null })
</script>

<style scoped>
.result-detail { display: flex; flex-direction: column; gap: 16px; }
.section { background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius); }
.section-header {
  display: flex; justify-content: space-between; align-items: center;
  padding: 8px 12px; font-size: 12px; color: var(--muted); text-transform: uppercase;
  letter-spacing: 0.05em; border-bottom: 1px solid var(--border);
}
.summary-box { padding: 12px; font-size: 14px; line-height: 1.6; }
.error-section { border-color: var(--error); }
.error-box { padding: 12px; color: #991b1b; font-size: 13px; background: #fef2f2; }
.metrics { display: flex; gap: 16px; padding: 12px; font-size: 13px; }
.metric { color: var(--muted); }
.metric strong { color: var(--text); }
.combined-tags { display: flex; gap: 8px; padding: 12px; flex-wrap: wrap; }
.combined-tag {
  padding: 4px 12px; border-radius: var(--radius); font-size: 12px;
  font-family: var(--mono); cursor: pointer; border: 1px solid var(--border);
}
.combined-tag.success { background: #dcfce7; color: #166534; border-color: #86efac; }
.combined-tag.error { background: #fee2e2; color: #991b1b; border-color: #fca5a5; }
.combined-tag:hover { filter: brightness(0.95); }
.sub-dur { margin-left: 4px; opacity: 0.7; }
.toggle-btn {
  font-size: 11px; color: var(--accent); background: none; border: 1px solid var(--accent);
  border-radius: var(--radius); padding: 2px 8px; cursor: pointer;
}
</style>
