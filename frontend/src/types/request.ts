export type RequestStatus = 'queued' | 'processing' | 'done' | 'failed'

export interface RequestItem {
  id: string
  status: RequestStatus
  text: string
  category: string | null
  error_reason: string | null
  created_at: string
  updated_at: string
}

export interface RequestList {
  items: RequestItem[]
  total: number
  limit: number
  offset: number
}

export interface RequestCreate {
  text: string
}