import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { Order } from '../types'
import { createOrder, payOrder, cancelOrder, getOrder } from '../api/client'

export const useOrderStore = defineStore('order', () => {
  const currentOrder = ref<Order | null>(null)
  const loading = ref(false)
  const error = ref<string | null>(null)

  async function submitOrder(eventId: string, seatIds: string[], userId: string) {
    loading.value = true
    error.value = null
    try {
      currentOrder.value = await createOrder(eventId, seatIds, userId)
    } catch (e: any) {
      error.value = e.response?.data?.detail || 'Failed to create order'
      throw e
    } finally {
      loading.value = false
    }
  }

  async function pay(orderId: string) {
    loading.value = true
    error.value = null
    try {
      currentOrder.value = await payOrder(orderId)
    } catch (e: any) {
      error.value = e.response?.data?.detail || 'Payment failed'
      throw e
    } finally {
      loading.value = false
    }
  }

  async function cancel(orderId: string) {
    loading.value = true
    try {
      currentOrder.value = await cancelOrder(orderId)
    } finally {
      loading.value = false
    }
  }

  async function refresh(orderId: string) {
    currentOrder.value = await getOrder(orderId)
  }

  return { currentOrder, loading, error, submitOrder, pay, cancel, refresh }
})
