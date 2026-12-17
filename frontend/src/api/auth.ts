import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { apiClient } from './client'
import {
  type Profile,
  type AuthResponse,
  type RegisterPayload,
  type LoginPayload,
  type ProfileUpdatePayload,
  type UpdateUserPayload,
  RegisterPayloadSchema,
  LoginPayloadSchema,
  ProfileUpdatePayloadSchema,
  UpdateUserPayloadSchema
} from '@/types'

// Register mutation
export const useRegister = () => {
  return useMutation({
    mutationFn: async (payload: RegisterPayload) => {
      const validated = RegisterPayloadSchema.parse(payload)
      const { data } = await apiClient.post<AuthResponse>('/auth/register', validated)
      return data
    },
    onSuccess: (data) => {
      localStorage.setItem('user', JSON.stringify(data.user))
    },
  })
}

// Login mutation
export const useLogin = () => {
  return useMutation({
    mutationFn: async (payload: LoginPayload) => {
      const validated = LoginPayloadSchema.parse(payload)
      const { data } = await apiClient.post<AuthResponse>('/auth/login', validated)
      return data
    },
    onSuccess: (data) => {
      localStorage.setItem('user', JSON.stringify(data.user))
    },
  })
}

// Get User Profile
export const useGetUser = () => {
  return useQuery({
    queryKey: ['user'],
    queryFn: async () => {
      const { data } = await apiClient.get<AuthResponse['user']>('/auth/me')
      return data
    }
  })
}

// Update User Profile
export const useUpdateUser = () => {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (payload: UpdateUserPayload) => {
      const validated = UpdateUserPayloadSchema.parse(payload)
      const { data } = await apiClient.put<AuthResponse['user']>('/auth/me', validated)
      return data
    },
    onSuccess: (data) => {
      queryClient.setQueryData(['user'], data)
      localStorage.setItem('user', JSON.stringify(data))
    },
  })
}

// Update Profile Config (API Keys & Model selection)
export const useUpdateProfile = () => {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (payload: ProfileUpdatePayload) => {
      const validated = ProfileUpdatePayloadSchema.parse(payload)
      const { data } = await apiClient.put<Profile>('/auth/profile', validated)
      return data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['user'] })
    }
  })
}

// Logout mutation
export const useLogout = () => {
  return useMutation({
    mutationFn: async () => {
      await apiClient.post('/auth/logout')
    },
    onSuccess: () => {
      localStorage.removeItem('user')
      window.location.href = '/login'
    }
  })
}

// Delete User
export const useDeleteUser = () => {
  return useMutation({
    mutationFn: async () => {
      await apiClient.delete('/auth/me')
    },
    onSuccess: () => {
      localStorage.removeItem('user')
      window.location.href = '/login'
    }
  })
}
