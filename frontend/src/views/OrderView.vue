<template>
  <div class="order-page">
    <div class="order-card" v-if="orderStore.currentOrder">
      <div class="order-header">
        <h2>订单详情</h2>
        <span :class="['status-tag', orderStore.currentOrder.status]">
          {{ statusLabel }}
        </span>
      </div>

      <div class="countdown-section" v-if="orderStore.currentOrder.status === 'pending'">
        <div class="countdown-label">支付剩余时间</div>
        <div :class="['countdown-value', { urgent: countdown.minutes.value < 2 }]">
          {{ countdown.formatted.value }}
        </div>
      </div>

      <div class="order-details">
        <div class="detail-row">
          <span>座位</span>
          <span>{{ orderStore.currentOrder.seat_ids.length }} 个</span>
        </div>
        <div class="detail-row total">
          <span>总计</span>
          <span class="price">¥{{ orderStore.currentOrder.total_price.toFixed(2) }}</span>
        </div>
      </div>

      <div class="order-actions" v-if="orderStore.currentOrder.status === 'pending'">
        <button @click="handleCancel" class="btn-cancel">取消订单</button>
        <button @click="handlePay" class="btn-pay" :disabled="countdown.isExpired.value">
          {{ countdown.isExpired.value ? '已超时' : '立即支付' }}
        </button>
      </div>

      <div class="success-message" v-if="orderStore.currentOrder.status === 'paid'">
        <div class="success-icon">✓</div>
        <p>支付成功！祝您观演愉快</p>
      </div>

      <div class="expired-message" v-if="orderStore.currentOrder.status === 'expired'">
        <p>订单已超时，座位已释放</p>
        <button @click="$router.push('/')" class="btn-back">返回首页</button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useOrderStore } from '../stores/order'
import { useCountdown } from '../composables/useCountdown'

const route = useRoute()
const router = useRouter()
const orderStore = useOrderStore()
const orderId = route.params.id as string

const countdown = useCountdown(orderStore.currentOrder?.expires_at || new Date(Date.now() + 900000).toISOString())

const statusLabel = computed(() => {
  const map: Record<string, string> = { pending: '待支付', paid: '已支付', expired: '已过期', cancelled: '已取消' }
  return map[orderStore.currentOrder?.status || ''] || ''
})

watch(
  () => countdown.isExpired.value,
  (expired) => {
    if (expired && orderStore.currentOrder?.status === 'pending') {
      orderStore.refresh(orderId)
    }
  },
)

async function handlePay() {
  await orderStore.pay(orderId)
}

async function handleCancel() {
  await orderStore.cancel(orderId)
  router.push('/')
}

onMounted(async () => {
  if (!orderStore.currentOrder || orderStore.currentOrder.id !== orderId) {
    await orderStore.refresh(orderId)
  }
})
</script>

<style scoped>
.order-page { display: flex; justify-content: center; padding-top: 40px; }
.order-card {
  background: white;
  border-radius: 16px;
  padding: 32px;
  box-shadow: 0 4px 24px rgba(0,0,0,0.1);
  max-width: 450px;
  width: 100%;
}
.order-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 24px; }
.status-tag {
  padding: 4px 12px;
  border-radius: 12px;
  font-size: 13px;
  font-weight: 600;
}
.status-tag.pending { background: #fef3c7; color: #d97706; }
.status-tag.paid { background: #dcfce7; color: #16a34a; }
.status-tag.expired { background: #fee2e2; color: #dc2626; }

.countdown-section { text-align: center; margin: 24px 0; }
.countdown-label { color: #666; font-size: 14px; }
.countdown-value { font-size: 48px; font-weight: 700; color: #333; margin-top: 8px; font-variant-numeric: tabular-nums; }
.countdown-value.urgent { color: #dc2626; animation: blink 1s infinite; }
@keyframes blink { 0%, 100% { opacity: 1; } 50% { opacity: 0.3; } }

.order-details { border-top: 1px solid #eee; padding-top: 16px; }
.detail-row { display: flex; justify-content: space-between; padding: 8px 0; color: #555; }
.detail-row.total { border-top: 1px solid #eee; margin-top: 8px; padding-top: 12px; font-weight: 600; }
.price { color: #dc2626; font-size: 20px; }

.order-actions { display: flex; gap: 12px; margin-top: 24px; }
.btn-cancel { flex: 1; padding: 12px; border: 1px solid #ddd; border-radius: 8px; background: white; cursor: pointer; }
.btn-pay {
  flex: 2;
  padding: 12px;
  border: none;
  border-radius: 8px;
  background: linear-gradient(135deg, #667eea, #764ba2);
  color: white;
  font-size: 16px;
  font-weight: 600;
  cursor: pointer;
}
.btn-pay:disabled { opacity: 0.5; cursor: not-allowed; }

.success-message { text-align: center; margin-top: 24px; }
.success-icon { font-size: 48px; color: #16a34a; background: #dcfce7; width: 80px; height: 80px; line-height: 80px; border-radius: 50%; margin: 0 auto 12px; }
.expired-message { text-align: center; margin-top: 24px; color: #666; }
.btn-back { margin-top: 12px; padding: 8px 24px; border: 1px solid #ddd; border-radius: 8px; background: white; cursor: pointer; }
</style>
