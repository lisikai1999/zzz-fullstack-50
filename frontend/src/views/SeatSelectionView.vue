<template>
  <div class="seat-selection">
    <div class="header-row">
      <h2>{{ event?.name || '选座购票' }}</h2>
      <div class="section-tabs" v-if="event">
        <button
          v-for="sec in event.sections"
          :key="sec.id"
          :class="{ active: currentSection === sec.id }"
          @click="currentSection = sec.id"
        >
          {{ sec.name }} ¥{{ sec.base_price }}
        </button>
      </div>
    </div>

    <SeatMapCanvas :event-id="eventId" :section-id="currentSection" />

    <div class="recommend-panel">
      <h3>智能推荐连座</h3>
      <div class="recommend-controls">
        <label>人数:</label>
        <select v-model.number="recommendCount">
          <option v-for="n in 6" :key="n" :value="n">{{ n }}</option>
        </select>
        <button @click="getRecommendations" class="btn-recommend">帮我选座</button>
      </div>
      <div class="candidates" v-if="seatStore.recommendations.length">
        <div
          v-for="(c, idx) in seatStore.recommendations"
          :key="idx"
          class="candidate-card"
          @click="seatStore.applyRecommendation(c)"
        >
          <span class="score">{{ (c.score * 100).toFixed(0) }}分</span>
          <span class="labels">{{ c.labels.join(', ') }}</span>
          <span class="row-info">第{{ c.row_number }}排</span>
        </div>
      </div>
    </div>

    <div class="selection-bar" v-if="seatStore.selectedSeats.length">
      <div class="selection-info">
        <span>已选 {{ seatStore.selectedSeats.length }} 座</span>
        <span class="total-price">¥{{ seatStore.totalPrice.toFixed(2) }}</span>
      </div>
      <div class="selection-seats">
        {{ seatStore.selectedSeats.map(s => s.seat_label).join(', ') }}
      </div>
      <div class="selection-actions">
        <button @click="seatStore.clearSelection()" class="btn-clear">清空</button>
        <button @click="submitOrder" class="btn-submit" :disabled="orderStore.loading">
          {{ orderStore.loading ? '提交中...' : '确认下单' }}
        </button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useSeatStore } from '../stores/seat'
import { useOrderStore } from '../stores/order'
import { fetchEvent, ensureAuth } from '../api/client'
import { useWebSocket } from '../composables/useWebSocket'
import SeatMapCanvas from '../components/SeatMap/SeatMapCanvas.vue'
import type { Event } from '../types'

const route = useRoute()
const router = useRouter()
const seatStore = useSeatStore()
const orderStore = useOrderStore()

const eventId = route.params.id as string
const event = ref<Event | null>(null)
const currentSection = ref<string>('')
const recommendCount = ref(2)

useWebSocket(eventId)

onMounted(async () => {
  event.value = await fetchEvent(eventId)
  if (event.value.sections.length) {
    currentSection.value = event.value.sections[0].id
  }
})

async function getRecommendations() {
  await seatStore.loadRecommendations(eventId, recommendCount.value, currentSection.value)
}

async function submitOrder() {
  const { userId } = await ensureAuth()
  const seatIds = Array.from(seatStore.selectedIds)
  try {
    await orderStore.submitOrder(eventId, seatIds, userId)
    if (orderStore.currentOrder) {
      router.push(`/order/${orderStore.currentOrder.id}`)
    }
  } catch {
    // error handled in store
  }
}
</script>

<style scoped>
.seat-selection { display: flex; flex-direction: column; gap: 16px; }
.header-row { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; }
.section-tabs { display: flex; gap: 8px; }
.section-tabs button {
  padding: 8px 16px;
  border: 1px solid #ddd;
  border-radius: 8px;
  background: white;
  cursor: pointer;
  font-size: 13px;
}
.section-tabs button.active { background: #667eea; color: white; border-color: #667eea; }

.recommend-panel {
  background: white;
  border-radius: 12px;
  padding: 16px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.08);
}
.recommend-panel h3 { margin-bottom: 12px; font-size: 16px; }
.recommend-controls { display: flex; align-items: center; gap: 12px; }
.recommend-controls select { padding: 6px 12px; border: 1px solid #ddd; border-radius: 6px; }
.btn-recommend {
  padding: 8px 20px;
  background: linear-gradient(135deg, #667eea, #764ba2);
  color: white;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  font-weight: 600;
}
.candidates { display: flex; gap: 8px; margin-top: 12px; flex-wrap: wrap; }
.candidate-card {
  display: flex;
  gap: 8px;
  align-items: center;
  padding: 8px 12px;
  border: 2px solid #f59e0b;
  border-radius: 8px;
  cursor: pointer;
  background: #fffbeb;
  transition: background 0.2s;
}
.candidate-card:hover { background: #fef3c7; }
.score { font-weight: 700; color: #d97706; }
.labels { font-size: 13px; color: #555; }
.row-info { font-size: 12px; color: #888; }

.selection-bar {
  position: sticky;
  bottom: 0;
  background: white;
  border-radius: 12px;
  padding: 16px;
  box-shadow: 0 -4px 16px rgba(0,0,0,0.1);
  display: flex;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
}
.selection-info { font-weight: 600; }
.total-price { color: #dc2626; margin-left: 12px; font-size: 18px; }
.selection-seats { flex: 1; color: #666; font-size: 13px; }
.selection-actions { display: flex; gap: 8px; }
.btn-clear { padding: 8px 16px; border: 1px solid #ddd; border-radius: 8px; background: white; cursor: pointer; }
.btn-submit {
  padding: 8px 24px;
  background: #dc2626;
  color: white;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  font-weight: 600;
}
.btn-submit:disabled { opacity: 0.5; cursor: not-allowed; }
</style>
