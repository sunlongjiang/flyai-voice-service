<template>
  <div class="app">
    <header class="header">
      <h1>FlyAI 测试控制台</h1>
      <span class="session-badge" @click="store.newSession()" title="点击新建会话">
        {{ store.sessionId }}
      </span>
    </header>
    <div class="main">
      <aside class="sidebar">
        <QueryInput />
        <HistoryList />
      </aside>
      <section class="content">
        <ResultDetail v-if="store.current" />
        <div v-else class="empty-state">
          <p>输入查询文本，查看 FlyAI 处理结果</p>
          <p class="hint">试试："三亚旅游"、"北京到上海的机票"、"故宫门票"</p>
        </div>
      </section>
    </div>
  </div>
</template>

<script setup>
import { useQueryStore } from './stores/query.js'
import QueryInput from './components/QueryInput.vue'
import HistoryList from './components/HistoryList.vue'
import ResultDetail from './components/ResultDetail.vue'

const store = useQueryStore()
</script>

<style>
* { margin: 0; padding: 0; box-sizing: border-box; }

:root {
  --bg: #fafafa;
  --surface: #fff;
  --text: #1a1a1a;
  --muted: #6b7280;
  --border: #e5e7eb;
  --success: #22c55e;
  --error: #ef4444;
  --accent: #3b82f6;
  --radius: 6px;
  --font: system-ui, -apple-system, sans-serif;
  --mono: ui-monospace, 'SF Mono', monospace;
}

body { font-family: var(--font); color: var(--text); background: var(--bg); }

.app { display: flex; flex-direction: column; height: 100vh; min-width: 1024px; }

.header {
  display: flex; align-items: center; justify-content: space-between;
  padding: 12px 24px; border-bottom: 1px solid var(--border); background: var(--surface);
}
.header h1 { font-size: 16px; font-weight: 600; }
.session-badge {
  font-family: var(--mono); font-size: 12px; color: var(--muted);
  padding: 4px 8px; border: 1px solid var(--border); border-radius: var(--radius);
  cursor: pointer;
}
.session-badge:hover { border-color: var(--accent); color: var(--accent); }

.main { display: flex; flex: 1; overflow: hidden; }

.sidebar {
  width: 35%; min-width: 320px; border-right: 1px solid var(--border);
  display: flex; flex-direction: column; background: var(--surface);
}

.content { flex: 1; overflow-y: auto; padding: 24px; }

.empty-state {
  display: flex; flex-direction: column; align-items: center;
  justify-content: center; height: 100%; color: var(--muted);
}
.empty-state p { font-size: 14px; margin-bottom: 8px; }
.empty-state .hint { font-size: 12px; }
</style>
