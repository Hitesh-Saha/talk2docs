import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { apiClient } from './client'
import {
  type Document,
  type UploadPdfResponse,
  type GitHubIngestPayload,
  type WebsiteIngestPayload,
  GitHubIngestPayloadSchema,
  WebsiteIngestPayloadSchema
} from '@/types'

// Ingest document file mutation (.pdf, .csv, .txt, .md, .docx)
export const useIngestFile = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async (file: File) => {
      const formData = new FormData()
      formData.append('file', file)

      const { data } = await apiClient.post<UploadPdfResponse>(
        '/documents/ingest-file',
        formData,
        {
          headers: {
            'Content-Type': 'multipart/form-data',
          },
        }
      )
      return data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['documents'] })
    },
  })
}

// GitHub ingestion mutation
export const useIngestGithub = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async (payload: GitHubIngestPayload) => {
      const validated = GitHubIngestPayloadSchema.parse(payload)
      const { data } = await apiClient.post<UploadPdfResponse>(
        '/documents/ingest-github',
        validated
      )
      return data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['documents'] })
    },
  })
}

// Website ingestion mutation
export const useIngestWebsite = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async (payload: WebsiteIngestPayload) => {
      const validated = WebsiteIngestPayloadSchema.parse(payload)
      const { data } = await apiClient.post<UploadPdfResponse>(
        '/documents/ingest-website',
        validated
      )
      return data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['documents'] })
    },
  })
}

// Get documents query (auto-polls while any document is still processing)
export const useGetDocuments = () => {
  return useQuery({
    queryKey: ['documents'],
    queryFn: async () => {
      const { data } = await apiClient.get<Document[]>('/documents')
      return data
    },
    refetchInterval: (query) => {
      const docs = query.state.data
      return Array.isArray(docs) && docs.some((doc) => doc.status === 'processing')
        ? 2000
        : false
    },
  })
}

// Delete document mutation
export const useDeleteDocument = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async (docId: string) => {
      const { data } = await apiClient.delete(`/documents/${docId}`)
      return data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['documents'] })
    },
  })
}
