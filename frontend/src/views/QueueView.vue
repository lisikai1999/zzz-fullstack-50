<template>
  <div class="queue-page">
    <div class="queue-card">
      <div class="queue-icon">🎫</div>
      <h2>排队中</h2>
      <p class="queue-desc">当前购票人数较多，请耐心等待</p>

      <div class="queue-progress">
        <div class="progress-bar">
          <div class="progress-fill" :style="{ width: progressPercent + '%' }"></div>
        </div>
        <div class="position-info">
          <span>您的位置: <strong>#{{ queueStore.status?.position || 0 }}</strong></span>
          <span>预计等待: <strong>{{ waitTime }}</strong></span>
        </div>
      </div>

      <div v-if="queueStore.status?.admitted" class="admitted">
        <p>轮到您了！正在跳转选座页面...</p>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useQueueStore } from '../stores/queue'

const route = useRoute()
const router = useRouter()
const queueStore = useQueueStore()
const eventId = route.params.eventId as string

const progressPercent = computed(() => {
  if (!queueStore.status) return 0
  return Math.min(95, Math.max(5, 100 - queueStore.status.position * 2))
})

const waitTime = computed(() => {
  const secs = queueStore.status?.estimated_wait_seconds || 0
  if (secs < 60) return `${secs}秒`
  return `${Math.ceil(secs / 60)}分钟`
})

watch(
  () => queueStore.status?.admitted,
  (admitted) => {
    if (admitted) {
      setTimeout(() => router.push(`/event/${eventId}`), 1500)
    }
  },
)

onMounted(() => {
  const userId = 'user_' + Math.random().toString(36).slice(2, 8)
  queueStore.enter(eventId, userId)
})
</script>

<style scoped>
.queue-page { display: flex; justify-content: center; align-items: center; min-height: 60vh; }
.queue-card {
  background: white;
  border-radius: 16px;
  padding: 48px;
  text-align: center;
  box-shadow: 0 4px 24px rgba(0,0,0,0.1);
  max-width: 400px;
  width: 100%;
}
.queue-icon { font-size: 48px; margin-bottom: 16px; }
.queue-desc { color: #666; margin: 8px 0 24px; }
.queue-progress { margin: 24px 0; }
.progress-bar {
  width: 100%;
  height: 8px;
  background: #e5e7eb;
  border-radius: 4px;
  overflow: hidden;
}
.progress-fill {
  height: 100%;
  background: linear-gradient(90deg, #667eea, #764ba2);
  transition: width 0.5s ease;
  border-radius: 4px;
}
.position-info { display: flex; justify-content: space-between; margin-top: 12px; font-size: 14px; color: #555; }
.admitted { margin-top: 24px; color: #16a34a; font-weight: 600; animation: pulse 1s infinite; }
@keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.5; } }
</style>
