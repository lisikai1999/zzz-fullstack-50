<template>
  <div class="seat-map-container">
    <div class="seat-map-controls">
      <button @click="zoom.zoomIn()">+</button>
      <button @click="zoom.zoomOut()">−</button>
      <button @click="zoom.resetZoom()">重置</button>
      <span class="zoom-level">{{ Math.round(zoom.scale.value * 100) }}%</span>
    </div>
    <div class="stage-label">舞 台</div>
    <canvas
      ref="canvasRef"
      :width="canvasWidth"
      :height="canvasHeight"
      @click="handleClick"
      @mousemove="handleMouseMove"
      @wheel="zoom.onWheel"
      @mousedown="zoom.onMouseDown"
      @mousemove.capture="zoom.onMouseMove"
      @mouseup="zoom.onMouseUp"
    />
    <div class="seat-legend">
      <span class="legend-item"><span class="dot available"></span>可选</span>
      <span class="legend-item"><span class="dot locked"></span>已锁定</span>
      <span class="legend-item"><span class="dot sold"></span>已售</span>
      <span class="legend-item"><span class="dot selected"></span>已选</span>
      <span class="legend-item"><span class="dot recommended"></span>推荐</span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted, nextTick } from 'vue'
import { useSeatStore } from '../../stores/seat'
import { useCanvasZoom } from '../../composables/useCanvasZoom'
import type { Seat } from '../../types'

const props = defineProps<{ eventId: string; sectionId?: string }>()

const seatStore = useSeatStore()
const zoom = useCanvasZoom()
const canvasRef = ref<HTMLCanvasElement | null>(null)
const hoveredSeat = ref<string | null>(null)

const SEAT_RADIUS = 12
const SEAT_GAP = 6
const CELL_SIZE = SEAT_RADIUS * 2 + SEAT_GAP
const PADDING = 40

const sectionSeats = computed(() => {
  const result: Seat[] = []
  seatStore.seats.forEach((s) => {
    if (!props.sectionId || s.section_id === props.sectionId) result.push(s)
  })
  return result
})

const maxRow = computed(() => Math.max(1, ...sectionSeats.value.map((s) => s.row_number)))
const maxCol = computed(() => Math.max(1, ...sectionSeats.value.map((s) => s.col_number)))
const canvasWidth = computed(() => maxCol.value * CELL_SIZE + PADDING * 2)
const canvasHeight = computed(() => maxRow.value * CELL_SIZE + PADDING * 2)

const recommendedIds = computed(() => {
  const ids = new Set<string>()
  seatStore.recommendations.forEach((c) => c.seats.forEach((id) => ids.add(id)))
  return ids
})

function getSeatColor(seat: Seat): string {
  if (seatStore.selectedIds.has(seat.id)) return '#2563eb'
  if (recommendedIds.value.has(seat.id)) return '#f59e0b'
  switch (seat.status) {
    case 'available': return '#22c55e'
    case 'locked': return '#f97316'
    case 'sold': return '#9ca3af'
    default: return '#d1d5db'
  }
}

function draw() {
  const canvas = canvasRef.value
  if (!canvas) return
  const ctx = canvas.getContext('2d')!

  ctx.clearRect(0, 0, canvas.width, canvas.height)
  ctx.save()
  ctx.translate(zoom.offsetX.value, zoom.offsetY.value)
  ctx.scale(zoom.scale.value, zoom.scale.value)

  sectionSeats.value.forEach((seat) => {
    const x = PADDING + (seat.col_number - 1) * CELL_SIZE + SEAT_RADIUS
    const y = PADDING + (seat.row_number - 1) * CELL_SIZE + SEAT_RADIUS

    ctx.beginPath()
    ctx.arc(x, y, SEAT_RADIUS, 0, Math.PI * 2)
    ctx.fillStyle = getSeatColor(seat)
    ctx.fill()

    if (hoveredSeat.value === seat.id) {
      ctx.strokeStyle = '#1e3a5f'
      ctx.lineWidth = 2
      ctx.stroke()
    }

    if (recommendedIds.value.has(seat.id) && !seatStore.selectedIds.has(seat.id)) {
      ctx.beginPath()
      ctx.arc(x, y, SEAT_RADIUS + 3, 0, Math.PI * 2)
      ctx.strokeStyle = '#f59e0b'
      ctx.lineWidth = 2
      ctx.setLineDash([4, 2])
      ctx.stroke()
      ctx.setLineDash([])
    }

    ctx.fillStyle = '#fff'
    ctx.font = '9px sans-serif'
    ctx.textAlign = 'center'
    ctx.textBaseline = 'middle'
    ctx.fillText(seat.seat_label, x, y)
  })

  ctx.restore()
}

function getSeatAtPosition(clientX: number, clientY: number): Seat | null {
  const canvas = canvasRef.value!
  const rect = canvas.getBoundingClientRect()
  const mx = (clientX - rect.left - zoom.offsetX.value) / zoom.scale.value
  const my = (clientY - rect.top - zoom.offsetY.value) / zoom.scale.value

  for (const seat of sectionSeats.value) {
    const x = PADDING + (seat.col_number - 1) * CELL_SIZE + SEAT_RADIUS
    const y = PADDING + (seat.row_number - 1) * CELL_SIZE + SEAT_RADIUS
    const dx = mx - x
    const dy = my - y
    if (dx * dx + dy * dy <= SEAT_RADIUS * SEAT_RADIUS) return seat
  }
  return null
}

function handleClick(e: MouseEvent) {
  const seat = getSeatAtPosition(e.clientX, e.clientY)
  if (seat && seat.status === 'available') {
    seatStore.toggleSeat(seat.id)
    draw()
  }
}

function handleMouseMove(e: MouseEvent) {
  const seat = getSeatAtPosition(e.clientX, e.clientY)
  const newHovered = seat?.id || null
  if (newHovered !== hoveredSeat.value) {
    hoveredSeat.value = newHovered
    draw()
  }
}

watch(
  () => [seatStore.seats, seatStore.selectedIds, seatStore.recommendations, zoom.scale.value, zoom.offsetX.value, zoom.offsetY.value],
  () => nextTick(draw),
  { deep: true },
)

onMounted(() => {
  seatStore.loadSeats(props.eventId).then(draw)
})
</script>

<style scoped>
.seat-map-container {
  background: #1a1a2e;
  border-radius: 12px;
  padding: 16px;
  position: relative;
}
.stage-label {
  text-align: center;
  color: #e0e0e0;
  font-size: 18px;
  font-weight: bold;
  padding: 8px;
  background: linear-gradient(90deg, transparent, rgba(255,255,255,0.1), transparent);
  margin-bottom: 8px;
  letter-spacing: 12px;
}
.seat-map-controls {
  position: absolute;
  top: 12px;
  right: 12px;
  display: flex;
  gap: 4px;
  z-index: 10;
}
.seat-map-controls button {
  width: 32px;
  height: 32px;
  border: none;
  border-radius: 6px;
  background: rgba(255,255,255,0.15);
  color: white;
  font-size: 16px;
  cursor: pointer;
}
.seat-map-controls button:hover { background: rgba(255,255,255,0.3); }
.zoom-level { color: rgba(255,255,255,0.6); font-size: 12px; line-height: 32px; margin-left: 4px; }
canvas {
  display: block;
  margin: 0 auto;
  cursor: pointer;
}
.seat-legend {
  display: flex;
  justify-content: center;
  gap: 16px;
  margin-top: 12px;
}
.legend-item {
  display: flex;
  align-items: center;
  gap: 4px;
  color: #ccc;
  font-size: 12px;
}
.dot {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  display: inline-block;
}
.dot.available { background: #22c55e; }
.dot.locked { background: #f97316; }
.dot.sold { background: #9ca3af; }
.dot.selected { background: #2563eb; }
.dot.recommended { background: #f59e0b; }
</style>
