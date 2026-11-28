<script setup lang="ts">
import { onMounted } from 'vue'
import RequestForm from '../components/RequestForm.vue'
import RequestList from '../components/RequestList.vue'
import { useRequests } from '../composables/useRequests'
import type { RequestStatus } from '../types/request'

const {
  items, total, offset, pageSize, status, loading, error,
  load, create, setStatus, nextPage, prevPage,
} = useRequests()

const filters: { label: string; value: RequestStatus | null }[] = [
  { label: 'Все', value: null },
  { label: 'В очереди', value: 'queued' },
  { label: 'В обработке', value: 'processing' },
  { label: 'Готово', value: 'done' },
  { label: 'Ошибка', value: 'failed' },
]

onMounted(load)

async function onSubmit(text: string) {
  await create(text)
}
</script>

<template>
  <section class="page">
    <h1>Очередь обращений</h1>
    <RequestForm @submit="onSubmit" />
    <div class="filters">
      <button
        v-for="f in filters"
        :key="f.label"
        :class="{ active: status === f.value }"
        @click="setStatus(f.value)"
      >
        {{ f.label }}
      </button>
    </div>
    <RequestList :items="items" :loading="loading" :error="error" />
    <nav class="pager">
      <button :disabled="offset === 0" @click="prevPage">Назад</button>
      <span>{{ offset + 1 }}–{{ Math.min(offset + pageSize, total) }} из {{ total }}</span>
      <button :disabled="offset + pageSize >= total" @click="nextPage">Вперёд</button>
    </nav>
  </section>
</template>

<style scoped>
.page { max-width: 720px; margin: 0 auto; padding: 24px; }
.filters { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 16px; }
.filters button {
  padding: 6px 12px; border: 1px solid #d1d5db; background: white;
  border-radius: 8px; cursor: pointer;
}
.filters button.active { background: #2563eb; color: white; border-color: #2563eb; }
.pager { display: flex; justify-content: space-between; align-items: center; margin-top: 16px; }
.pager button { padding: 6px 12px; cursor: pointer; }
.pager button:disabled { opacity: 0.5; cursor: not-allowed; }
</style>