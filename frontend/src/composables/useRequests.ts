import { computed, ref } from 'vue'
import { createRequest, listRequests } from '../api/requests'
import type { RequestItem, RequestStatus } from '../types/request'
import { usePolling } from './usePolling'

export function useRequests(pageSize = 10) {
  const items = ref<RequestItem[]>([])
  const total = ref(0)
  const offset = ref(0)
  const status = ref<RequestStatus | null>(null)
  const loading = ref(false)
  const error = ref<string | null>(null)

  const hasActive = computed(() =>
    items.value.some((i) => i.status === 'queued' || i.status === 'processing'),
  )

  async function load() {
    loading.value = true
    error.value = null
    try {
      const res = await listRequests({
        status: status.value,
        limit: pageSize,
        offset: offset.value,
      })
      items.value = res.items
      total.value = res.total
    } catch (e) {
      error.value = e instanceof Error ? e.message : 'Ошибка загрузки'
    } finally {
      loading.value = false
    }
  }

  async function create(text: string) {
    error.value = null
    try {
      await createRequest({ text })
      await load()
      start()
    } catch (e) {
      error.value = e instanceof Error ? e.message : 'Ошибка создания'
    }
  }

  function setStatus(next: RequestStatus | null) {
    status.value = next
    offset.value = 0
    void load()
  }

  function nextPage() {
    if (offset.value + pageSize < total.value) {
      offset.value += pageSize
      void load()
    }
  }

  function prevPage() {
    if (offset.value > 0) {
      offset.value = Math.max(0, offset.value - pageSize)
      void load()
    }
  }

  const { start, stop } = usePolling(async () => {
    if (!hasActive.value) {
      stop()
      return
    }
    await load()
  })

  return {
    items,
    total,
    offset,
    pageSize,
    status,
    loading,
    error,
    hasActive,
    load,
    create,
    setStatus,
    nextPage,
    prevPage,
    start,
    stop,
  }
}