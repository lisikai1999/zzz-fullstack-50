export interface Event {
  id: string
  name: string
  venue_name: string
  event_date: string
  total_seats: number
  status: string
  sections: Section[]
}

export interface Section {
  id: string
  name: string
  row_count: number
  seats_per_row: number
  base_price: number
}

export interface Seat {
  id: string
  section_id: string
  row_number: number
  col_number: number
  seat_label: string
  price: number
  is_aisle: boolean
  center_score: number
  view_score: number
  status: 'available' | 'locked' | 'sold'
}

export interface RecommendCandidate {
  seats: string[]
  score: number
  row_number: number
  section_id: string
  labels: string[]
}

export interface Order {
  id: string
  user_id: string
  event_id: string
  status: string
  total_price: number
  created_at: string
  expires_at: string
  seat_ids: string[]
}

export interface QueueStatus {
  position: number
  estimated_wait_seconds: number
  admitted: boolean
}
