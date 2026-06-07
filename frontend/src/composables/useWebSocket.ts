import { ref, onUnmounted } from 'vue'
import { useSeatStore } from '../stores/seat'

export function useWebSocket(eventId: string) {
  const connected = ref(false)
  let ws: WebSocket | null = null
  let reconnectTimer: ReturnType<typeof setTimeout> | null = null
  const seatStore = useSeatStore()

  function connect() {
    const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:'
    ws = new WebSocket(`${protocol}//${location.host}/ws/seats/${eventId}`)

    ws.onopen = () => { connected.value = true }
    ws.onclose = () => {
      connected.value = false
      reconnectTimer = setTimeout(connect, 3000)
    }
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data)
      seatStore.updateSeatStatus(data.seat_id, data.status)
    }
  }

  function disconnect() {
    if (reconnectTimer) clearTimeout(reconnectTimer)
    if (ws) { ws.close(); ws = null }
    connected.value = false
  }

  connect()
  onUnmounted(disconnect)

  return { connected, disconnect }
}
