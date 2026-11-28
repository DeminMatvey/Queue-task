<script setup lang="ts">
import type { RequestItem } from '../types/request'
import StatusBadge from './StatusBadge.vue'

defineProps<{ item: RequestItem }>()
</script>

<template>
  <article class="card">
    <header>
      <StatusBadge :status="item.status" />
      <time>{{ new Date(item.created_at).toLocaleString() }}</time>
    </header>
    <p class="text">{{ item.text }}</p>
    <p v-if="item.category" class="meta">Категория: {{ item.category }}</p>
    <p v-if="item.error_reason" class="error">Причина: {{ item.error_reason }}</p>
  </article>
</template>

<style scoped>
.card { border: 1px solid #e5e7eb; border-radius: 12px; padding: 12px; display: flex; flex-direction: column; gap: 8px; }
header { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
header time { font-size: 12px; color: #6b7280; }
.text { margin: 0; white-space: pre-wrap; }
.meta { margin: 0; font-size: 14px; color: #374151; }
.error { margin: 0; font-size: 14px; color: #991b1b; }
</style>