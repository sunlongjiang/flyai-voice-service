<template>
  <div class="history-list">
    <div class="history-header">
      <span>历史查询</span>
      <button v-if="store.history.length" @click="store.clearHistory()" class="clear-btn">清空</button>
    </div>
    <div class="list" v-if="store.history.length">
      <div
        v-for="entry in store.history"
        :key="entry.id"
        class="entry"
        :class="{ active: store.current?.id === entry.id }"
        @click="store.selectEntry(entry)"
      >
        <span class="time">{{ entry.time }}</span>
        <span class="text">{{ entry.text }}</span>
        <span class="badges">
          <span v-if="entry.response?.type" class="badge type">{{ entry.response.type }}</span>
          <span class="badge" :class="entry.status">{{ entry.status === 'success' ? '✓' : '✗' }}</span>
          <span class="badge latency">{{ entry.latencyMs }}ms</span>
          <span v-if="entry.response?.meta?.cached" class="badge cached">cached</span>
        </span>
      </div>
    </div>
    <div v-else class="empty">还没有查询记录</div>
  </div>
</template>

<script setup>
import { useQueryStore } from '../stores/query.js'
const store = useQueryStore()
</script>

<style scoped>
.history-list { flex: 1; overflow-y: auto; display: flex; flex-direction: column; }
.history-header {
  display: flex; justify-content: space-between; align-items: center;
  padding: 12px 16px; font-size: 12px; color: var(--muted); text-transform: uppercase;
  letter-spacing: 0.05em; border-bottom: 1px solid var(--border);
}
.clear-btn {
  font-size: 11px; color: var(--muted); background: none; border: 1px solid var(--border);
  border-radius: var(--radius); padding: 2px 8px; cursor: pointer;
}
.clear-btn:hover { color: var(--error); border-color: var(--error); }
.list { flex: 1; overflow-y: auto; }
.entry {
  display: flex; align-items: center; gap: 8px;
  padding: 10px 16px; border-bottom: 1px solid var(--border);
  cursor: pointer; font-size: 13px;
}
.entry:hover { background: var(--bg); }
.entry.active { background: #eff6ff; border-left: 2px solid var(--accent); }
.time { color: var(--muted); font-family: var(--mono); font-size: 11px; flex-shrink: 0; }
.text { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.badges { display: flex; gap: 4px; flex-shrink: 0; }
.badge {
  font-size: 10px; padding: 1px 6px; border-radius: 3px;
  font-family: var(--mono);
}
.badge.type { background: #f0f0f0; color: var(--muted); }
.badge.success { background: #dcfce7; color: #166534; }
.badge.error { background: #fee2e2; color: #991b1b; }
.badge.latency { background: #f0f0f0; color: var(--muted); }
.badge.cached { background: #fef3c7; color: #92400e; }
.empty { padding: 24px; text-align: center; color: var(--muted); font-size: 13px; }
</style>
