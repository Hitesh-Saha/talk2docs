import { computed, type MaybeRef, unref } from 'vue'
import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { apiClient } from './client'
import {
  type Message,
  type Session,
  type SessionCreatePayload,
  type SessionUpdatePayload,
  type UsageAnalytics,
  SessionCreatePayloadSchema,
  SessionUpdatePayloadSchema,
} from '@/types'

// Get all sessions (chats) query
export const useGetChats = () => {
  return useQuery({
    queryKey: ['chats'],
    queryFn: async () => {
      const { data } = await apiClient.get<Session[]>('/sessions')
      return data
    },
  })
}

// Create session (chat) mutation
export const useCreateChat = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async (payload: SessionCreatePayload) => {
      const validated = SessionCreatePayloadSchema.parse(payload)
      const { data } = await apiClient.post<Session>('/sessions', validated)
      return data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['chats'] })
    },
  })
}

// Get messages (chats) for a specific session query
export const useGetMessages = (sessionId: MaybeRef<string | null>) => {
  return useQuery({
    queryKey: ['messages', sessionId],
    queryFn: async () => {
      const id = unref(sessionId)
      if (!id) return []
      const { data } = await apiClient.get<Message[]>(`/sessions/${id}/chats`)
      return data
    },
    enabled: computed(() => !!unref(sessionId)),
  })
}

// Update session (rename / archive / unarchive) mutation
export const useUpdateChat = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async ({
      sessionId,
      payload,
    }: {
      sessionId: string
      payload: SessionUpdatePayload
    }) => {
      const validated = SessionUpdatePayloadSchema.parse(payload)
      const { data } = await apiClient.patch<Session>(`/sessions/${sessionId}`, validated)
      return data
    },
    onSuccess: (updatedSession) => {
      queryClient.setQueryData<Session[]>(['chats'], (existing = []) =>
        existing.map((chat) => (chat.id === updatedSession.id ? updatedSession : chat))
      )
      queryClient.invalidateQueries({ queryKey: ['chats'] })
    },
  })
}

// Delete session (chat) mutation
export const useDeleteChat = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async (sessionId: string) => {
      const { data } = await apiClient.delete(`/sessions/${sessionId}`)
      return data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['chats'] })
      queryClient.invalidateQueries({ queryKey: ['usage-analytics'] })
    },
  })
}

// Usage & latency analytics query
export const useGetUsageAnalytics = () => {
  return useQuery({
    queryKey: ['usage-analytics'],
    queryFn: async () => {
      const { data } = await apiClient.get<UsageAnalytics>('/analytics/usage')
      return data
    },
  })
}
