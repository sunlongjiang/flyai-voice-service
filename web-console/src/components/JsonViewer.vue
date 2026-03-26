<template>
  <div class="json-viewer">
    <pre>{{ formatted }}</pre>
  </div>
</template>

<script setup>
import { computed } from 'vue'
const props = defineProps({ data: [Object, Array, String] })
const formatted = computed(() => {
  try {
    return JSON.stringify(props.data, null, 2)
  } catch {
    return String(props.data)
  }
})
</script>

<style scoped>
.json-viewer {
  padding: 12px; background: #f8f9fa; overflow-x: auto;
  border-top: 1px solid var(--border);
}
pre {
  margin: 0; font-family: var(--mono); font-size: 12px;
  line-height: 1.5; white-space: pre-wrap; word-break: break-all;
  color: var(--text);
}
</style>
