import { apiFetch } from './client'
import type { RequestCreate, RequestItem, RequestList, RequestStatus } from '../types/request'

export function createRequest(payload: RequestCreate): Promise<RequestItem> {
  return apiFetch('/requests', { method: 'POST', body: JSON.stringify(payload) })
}

export function listRequests(params: {
  status?: RequestStatus | null
  limit?: number
  offset?: number
}): Promise<RequestList> {
  const qs = new URLSearchParams()
  if (params.status) qs.set('status', params.status)
  if (params.limit != null) qs.set('limit', String(params.limit))
  if (params.offset != null) qs.set('offset', String(params.offset))
  return apiFetch(`/requests?${qs.toString()}`)
}

export function getRequest(id: string): Promise<RequestItem> {
  return apiFetch(`/requests/${id}`)
}