import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { QueueStatus } from '../types'
import { enterQueue, getQueueStatus } from '../api/client'

export const useQueueStore = defineStore('queue', () => {
  const status = ref<QueueStatus | null>(null)
  const polling = ref(false)
  let pollTimer: ReturnType<typeof setInterval> | null = null

  async function enter(eventId: string, userId: string) {
    status.value = await enterQueue(eventId, userId)
    startPolling(eventId, userId)
  }

  async function checkStatus(eventId: string, userId: string) {
    status.value = await getQueueStatus(eventId, userId)
  }

  function startPolling(eventId: string, userId: string) {
    stopPolling()
    polling.value = true
    pollTimer = setInterval(async () => {
      await checkStatus(eventId, userId)
      if (status.value?.admitted) {
        stopPolling()
      }
    }, 3000)
  }

  function stopPolling() {
    polling.value = false
    if (pollTimer) {
      clearInterval(pollTimer)
      pollTimer = null
    }
  }

  return { status, polling, enter, checkStatus, startPolling, stopPolling }
})
