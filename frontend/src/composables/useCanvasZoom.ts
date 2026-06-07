import { ref } from 'vue'

export function useCanvasZoom() {
  const scale = ref(1)
  const offsetX = ref(0)
  const offsetY = ref(0)
  const isDragging = ref(false)
  let dragStartX = 0
  let dragStartY = 0
  let startOffsetX = 0
  let startOffsetY = 0

  function zoomIn() { scale.value = Math.min(3, scale.value * 1.2) }
  function zoomOut() { scale.value = Math.max(0.5, scale.value / 1.2) }
  function resetZoom() { scale.value = 1; offsetX.value = 0; offsetY.value = 0 }

  function onWheel(e: WheelEvent) {
    e.preventDefault()
    if (e.deltaY < 0) zoomIn()
    else zoomOut()
  }

  function onMouseDown(e: MouseEvent) {
    if (e.button === 1 || e.ctrlKey) {
      isDragging.value = true
      dragStartX = e.clientX
      dragStartY = e.clientY
      startOffsetX = offsetX.value
      startOffsetY = offsetY.value
    }
  }

  function onMouseMove(e: MouseEvent) {
    if (isDragging.value) {
      offsetX.value = startOffsetX + (e.clientX - dragStartX)
      offsetY.value = startOffsetY + (e.clientY - dragStartY)
    }
  }

  function onMouseUp() { isDragging.value = false }

  return {
    scale, offsetX, offsetY, isDragging,
    zoomIn, zoomOut, resetZoom,
    onWheel, onMouseDown, onMouseMove, onMouseUp,
  }
}
