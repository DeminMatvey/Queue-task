<script setup lang="ts">
import type { RequestStatus } from '../types/request'

defineProps<{ status: RequestStatus }>()

const labels: Record<RequestStatus, string> = {
  queued: 'В очереди',
  processing: 'В обработке',
  done: 'Готово',
  failed: 'Ошибка',
}
</script>

<template>
  <span :class="['badge', `badge-${status}`]">{{ labels[status] }}</span>
</template>

<style scoped>
.badge {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 600;
}
.badge-queued { background: #e5e7eb; color: #374151; }
.badge-processing { background: #dbeafe; color: #1e40af; }
.badge-done { background: #dcfce7; color: #166534; }
.badge-failed { background: #fee2e2; color: #991b1b; }
</style>