<template>
  <div class="query-input">
    <form @submit.prevent="submit">
      <input
        ref="inputEl"
        v-model="text"
        placeholder="输入查询文本..."
        :disabled="store.loading"
        @keydown.enter.prevent="submit"
      />
      <button type="submit" :disabled="!text.trim() || store.loading">
        {{ store.loading ? '查询中...' : '发送' }}
      </button>
    </form>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useQueryStore } from '../stores/query.js'

const store = useQueryStore()
const text = ref('')
const inputEl = ref(null)

async function submit() {
  const q = text.value.trim()
  if (!q || store.loading) return
  await store.sendQuery(q)
  text.value = ''
  inputEl.value?.focus()
}

onMounted(() => inputEl.value?.focus())
</script>

<style scoped>
.query-input { padding: 16px; border-bottom: 1px solid var(--border); }
form { display: flex; gap: 8px; }
input {
  flex: 1; padding: 8px 12px; border: 1px solid var(--border); border-radius: var(--radius);
  font-size: 14px; font-family: var(--font); outline: none;
}
input:focus { border-color: var(--accent); }
input:disabled { opacity: 0.6; }
button {
  padding: 8px 16px; border: none; border-radius: var(--radius);
  background: var(--accent); color: white; font-size: 14px; cursor: pointer;
  font-family: var(--font);
}
button:disabled { opacity: 0.5; cursor: not-allowed; }
button:hover:not(:disabled) { filter: brightness(0.9); }
</style>
