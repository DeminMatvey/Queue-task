<script setup lang="ts">
import type { RequestItem } from '../types/request'
import RequestCard from './RequestCard.vue'

defineProps<{ items: RequestItem[]; loading: boolean; error: string | null }>()
</script>

<template>
  <div>
    <p v-if="error" class="error">{{ error }}</p>
    <p v-else-if="loading && items.length === 0" class="hint">Загрузка...</p>
    <p v-else-if="items.length === 0" class="hint">Пока нет обращений</p>
    <div v-else class="list">
      <RequestCard v-for="item in items" :key="item.id" :item="item" />
    </div>
  </div>
</template>

<style scoped>
.list { display: flex; flex-direction: column; gap: 12px; }
.hint { color: #6b7280; text-align: center; padding: 24px; }
.error { color: #991b1b; text-align: center; padding: 24px; }
</style>