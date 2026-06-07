<template>
  <div class="home">
    <h2>热门演出</h2>
    <div class="event-grid">
      <div v-for="event in events" :key="event.id" class="event-card" @click="goToEvent(event)">
        <div class="event-date">{{ formatDate(event.event_date) }}</div>
        <h3>{{ event.name }}</h3>
        <p class="venue">{{ event.venue_name }}</p>
        <div class="event-info">
          <span class="seats-badge">{{ event.total_seats }} 座</span>
          <span :class="['status-badge', event.status]">{{ statusLabel(event.status) }}</span>
        </div>
      </div>
    </div>
    <div v-if="events.length === 0" class="empty">暂无演出</div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { fetchEvents } from '../api/client'
import type { Event } from '../types'

const router = useRouter()
const events = ref<Event[]>([])

onMounted(async () => {
  events.value = await fetchEvents()
})

function goToEvent(event: Event) {
  router.push(`/event/${event.id}`)
}

function formatDate(d: string) {
  return new Date(d).toLocaleDateString('zh-CN', { month: 'long', day: 'numeric', weekday: 'short' })
}

function statusLabel(s: string) {
  const map: Record<string, string> = { upcoming: '即将开售', on_sale: '热卖中', sold_out: '已售罄' }
  return map[s] || s
}
</script>

<style scoped>
.home h2 { margin-bottom: 16px; color: #333; }
.event-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 16px; }
.event-card {
  background: white;
  border-radius: 12px;
  padding: 20px;
  cursor: pointer;
  transition: transform 0.2s, box-shadow 0.2s;
  box-shadow: 0 2px 8px rgba(0,0,0,0.08);
}
.event-card:hover { transform: translateY(-4px); box-shadow: 0 8px 24px rgba(0,0,0,0.12); }
.event-card h3 { margin: 8px 0; font-size: 18px; }
.event-date { color: #667eea; font-weight: 600; font-size: 14px; }
.venue { color: #666; font-size: 14px; }
.event-info { display: flex; gap: 8px; margin-top: 12px; }
.seats-badge { background: #f0f0f0; padding: 4px 8px; border-radius: 4px; font-size: 12px; }
.status-badge { padding: 4px 8px; border-radius: 4px; font-size: 12px; font-weight: 600; }
.status-badge.on_sale { background: #dcfce7; color: #16a34a; }
.status-badge.upcoming { background: #fef3c7; color: #d97706; }
.status-badge.sold_out { background: #fee2e2; color: #dc2626; }
.empty { text-align: center; color: #999; padding: 60px; }
</style>
