import { onUnmounted, ref } from 'vue'

export function usePolling(fn: () => Promise<void>, intervalMs = 2500) {
  const active = ref(false)
  let timer: number | undefined

  function stop() {
    if (timer !== undefined) {
      window.clearInterval(timer)
      timer = undefined
    }
    active.value = false
  }

  function start() {
    if (active.value) return
    active.value = true
    timer = window.setInterval(() => {
      void fn()
    }, intervalMs)
  }

  onUnmounted(stop)

  return { active, start, stop }
}