import axios from 'axios'
import type { Event, Seat, RecommendCandidate, Order, QueueStatus } from '../types'

const api = axios.create({ baseURL: '/api' })

let _authToken: string | null = null
let _userId: string | null = null

export async function ensureAuth(): Promise<{ token: string; userId: string }> {
  if (_authToken && _userId) return { token: _authToken, userId: _userId }
  const { data } = await api.post('/auth/token')
  _authToken = data.token
  _userId = data.user_id
  api.defaults.headers.common['X-Auth-Token'] = _authToken
  return { token: _authToken!, userId: _userId! }
}

export function getAuthUserId(): string | null { return _userId }

export async function fetchEvents(): Promise<Event[]> {
  const { data } = await api.get('/events')
  return data
}

export async function fetchEvent(id: string): Promise<Event> {
  const { data } = await api.get(`/events/${id}`)
  return data
}

export async function fetchSeats(eventId: string): Promise<Seat[]> {
  const { data } = await api.get(`/events/${eventId}/seats`)
  return data
}

export async function recommendSeats(
  eventId: string,
  count: number,
  sectionId?: string,
  preferCenter = true,
): Promise<RecommendCandidate[]> {
  const { data } = await api.post(`/events/${eventId}/seats/recommend`, {
    count,
    section_id: sectionId,
    prefer_center: preferCenter,
  })
  return data
}

export async function createOrder(
  eventId: string,
  seatIds: string[],
  userId: string,
): Promise<Order> {
  const { data } = await api.post('/orders', {
    event_id: eventId,
    seat_ids: seatIds,
    user_id: userId,
  })
  return data
}

export async function getOrder(orderId: string): Promise<Order> {
  const { data } = await api.get(`/orders/${orderId}`)
  return data
}

export async function payOrder(orderId: string): Promise<Order> {
  const { data } = await api.post(`/orders/${orderId}/pay`)
  return data
}

export async function cancelOrder(orderId: string): Promise<Order> {
  const { data } = await api.delete(`/orders/${orderId}`)
  return data
}

export async function enterQueue(eventId: string, userId: string): Promise<QueueStatus> {
  const { data } = await api.post(`/events/${eventId}/queue/enter`, { user_id: userId })
  return data
}

export async function getQueueStatus(eventId: string, userId: string): Promise<QueueStatus> {
  const { data } = await api.get(`/events/${eventId}/queue/status`, { params: { user_id: userId } })
  return data
}
