import { ref, computed, onUnmounted } from 'vue'

export function useCountdown(expiresAt: string) {
  const now = ref(Date.now())
  const expiresMs = new Date(expiresAt).getTime()

  const timer = setInterval(() => { now.value = Date.now() }, 1000)
  onUnmounted(() => clearInterval(timer))

  const remaining = computed(() => Math.max(0, expiresMs - now.value))
  const minutes = computed(() => Math.floor(remaining.value / 60000))
  const seconds = computed(() => Math.floor((remaining.value % 60000) / 1000))
  const isExpired = computed(() => remaining.value <= 0)
  const formatted = computed(() =>
    `${String(minutes.value).padStart(2, '0')}:${String(seconds.value).padStart(2, '0')}`
  )

  return { remaining, minutes, seconds, isExpired, formatted }
}
