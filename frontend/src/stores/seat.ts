import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { Seat, RecommendCandidate } from '../types'
import { fetchSeats, recommendSeats } from '../api/client'

export const useSeatStore = defineStore('seat', () => {
  const seats = ref<Map<string, Seat>>(new Map())
  const selectedIds = ref<Set<string>>(new Set())
  const recommendations = ref<RecommendCandidate[]>([])
  const loading = ref(false)

  const selectedSeats = computed(() =>
    Array.from(selectedIds.value).map((id) => seats.value.get(id)!).filter(Boolean)
  )

  const totalPrice = computed(() =>
    selectedSeats.value.reduce((sum, s) => sum + s.price, 0)
  )

  async function loadSeats(eventId: string) {
    loading.value = true
    const data = await fetchSeats(eventId)
    seats.value = new Map(data.map((s) => [s.id, s]))
    loading.value = false
  }

  function selectSeat(id: string) {
    const seat = seats.value.get(id)
    if (seat && seat.status === 'available') {
      selectedIds.value.add(id)
    }
  }

  function deselectSeat(id: string) {
    selectedIds.value.delete(id)
  }

  function toggleSeat(id: string) {
    if (selectedIds.value.has(id)) {
      deselectSeat(id)
    } else {
      selectSeat(id)
    }
  }

  function clearSelection() {
    selectedIds.value.clear()
    recommendations.value = []
  }

  async function loadRecommendations(eventId: string, count: number, sectionId?: string) {
    recommendations.value = await recommendSeats(eventId, count, sectionId)
  }

  function applyRecommendation(candidate: RecommendCandidate) {
    selectedIds.value.clear()
    candidate.seats.forEach((id) => selectedIds.value.add(id))
  }

  function updateSeatStatus(seatId: string, status: Seat['status']) {
    const seat = seats.value.get(seatId)
    if (seat) {
      seat.status = status
      if (status !== 'available' && selectedIds.value.has(seatId)) {
        selectedIds.value.delete(seatId)
      }
    }
  }

  return {
    seats, selectedIds, recommendations, loading,
    selectedSeats, totalPrice,
    loadSeats, selectSeat, deselectSeat, toggleSeat,
    clearSelection, loadRecommendations, applyRecommendation,
    updateSeatStatus,
  }
})
