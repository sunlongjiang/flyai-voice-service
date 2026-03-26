import { defineStore } from 'pinia'
import { ref, watch } from 'vue'

const STORAGE_KEY = 'flyai-console-history'

export const useQueryStore = defineStore('query', () => {
  const history = ref(loadHistory())
  const current = ref(null)
  const loading = ref(false)
  const sessionId = ref(generateSessionId())

  function loadHistory() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY)
      return raw ? JSON.parse(raw) : []
    } catch { return [] }
  }

  function saveHistory() {
    try {
      const trimmed = history.value.slice(0, 100)
      localStorage.setItem(STORAGE_KEY, JSON.stringify(trimmed))
    } catch {}
  }

  watch(history, saveHistory, { deep: true })

  function generateSessionId() {
    return 'sess-' + Math.random().toString(36).substring(2, 10)
  }

  async function sendQuery(text) {
    loading.value = true
    const startTime = Date.now()

    try {
      const resp = await fetch('/v1/voice-query', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text, session_id: sessionId.value }),
      })

      const data = await resp.json()
      const entry = {
        id: Date.now(),
        text,
        time: new Date().toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit', second: '2-digit' }),
        status: resp.ok ? 'success' : 'error',
        statusCode: resp.status,
        response: data,
        latencyMs: Date.now() - startTime,
      }

      history.value.unshift(entry)
      current.value = entry
    } catch (err) {
      const entry = {
        id: Date.now(),
        text,
        time: new Date().toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit', second: '2-digit' }),
        status: 'error',
        statusCode: 0,
        response: { error: 'network', message: err.message },
        latencyMs: Date.now() - startTime,
      }
      history.value.unshift(entry)
      current.value = entry
    } finally {
      loading.value = false
    }
  }

  function selectEntry(entry) {
    current.value = entry
  }

  function clearHistory() {
    history.value = []
    current.value = null
    localStorage.removeItem(STORAGE_KEY)
  }

  function newSession() {
    sessionId.value = generateSessionId()
  }

  return { history, current, loading, sessionId, sendQuery, selectEntry, clearHistory, newSession }
})
