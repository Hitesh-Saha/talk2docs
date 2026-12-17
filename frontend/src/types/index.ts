import { z } from 'zod'

// ── Models ───────────────────────────────────────────────────────────────────
export const CitationSchema = z.object({
  source_name: z.string(),
  chunk_text: z.string(),
  source_type: z.enum(['file', 'github', 'website']).nullish(),
  doc_id: z.string().nullish(),
  file_path: z.string().nullish(),
  chunk_index: z.number().nullish(),
  total_chunks: z.number().nullish(),
  score: z.number().nullish(),
  full_content: z.string().nullish(),
})
export type Citation = z.infer<typeof CitationSchema>

export const MessageSchema = z.object({
  id: z.string(),
  session_id: z.string(),
  role: z.enum(['user', 'assistant']),
  content: z.string(),
  citations: z.array(CitationSchema).default([]),
  prompt_tokens: z.number().nullish(),
  completion_tokens: z.number().nullish(),
  total_tokens: z.number().nullish(),
  latency_ms: z.number().nullish(),
  model: z.string().nullish(),
  provider: z.string().nullish(),
  created_at: z.string(),
})
export type Message = z.infer<typeof MessageSchema>

export interface UsageDailyPoint {
  date: string
  prompt_tokens: number
  completion_tokens: number
  total_tokens: number
  responses: number
  avg_latency_ms: number | null
}

export interface SessionUsageMetric {
  session_id: string
  title: string
  responses: number
  prompt_tokens: number
  completion_tokens: number
  total_tokens: number
  avg_latency_ms: number | null
  model: string | null
  last_activity: string | null
}

export interface UsageAnalytics {
  summary: {
    total_responses: number
    total_prompt_tokens: number
    total_completion_tokens: number
    total_tokens: number
    avg_latency_ms: number | null
    p95_latency_ms: number | null
  }
  daily: UsageDailyPoint[]
  sessions: SessionUsageMetric[]
}

export const SessionSchema = z.object({
  id: z.string(),
  user_id: z.string().optional(),
  title: z.string(),
  created_at: z.string(),
  archived: z.boolean().default(false),
})
export type Session = z.infer<typeof SessionSchema>

export const DocumentSchema = z.object({
  id: z.string(),
  user_id: z.string(),
  source_type: z.enum(['file', 'github', 'website']),
  source_name: z.string(),
  status: z.enum(['processing', 'completed', 'failed']),
  chunk_count: z.number().default(0),
  created_at: z.string(),
})
export type Document = z.infer<typeof DocumentSchema>

export const ProfileSchema = z.object({
  id: z.string(),
  user_id: z.string(),
  preferences: z.record(z.string(), z.any()),
  models_config: z.record(z.string(), z.any()),
  api_keys: z.record(z.string(), z.any()),
})
export type Profile = z.infer<typeof ProfileSchema>

export const UserSchema = z.object({
  id: z.string(),
  email: z.string().email(),
  name: z.string().optional(),
  profile: ProfileSchema.optional(),
})
export type User = z.infer<typeof UserSchema>

// ── Payloads and API Responses ───────────────────────────────────────────────
export const AuthResponseSchema = z.object({
  token: z.string().optional(),
  user: UserSchema,
})
export type AuthResponse = z.infer<typeof AuthResponseSchema>

export const RegisterPayloadSchema = z.object({
  email: z.string().email({ message: "Invalid email address" }),
  password: z.string().min(6, { message: "Password must be at least 6 characters" }),
  name: z.string().min(2, { message: "Name must be at least 2 characters" }).optional(),
})
export type RegisterPayload = z.infer<typeof RegisterPayloadSchema>

export const LoginPayloadSchema = z.object({
  email: z.string().email({ message: "Invalid email address" }),
  password: z.string().min(1, { message: "Password is required" }),
})
export type LoginPayload = z.infer<typeof LoginPayloadSchema>

export const ProfileUpdatePayloadSchema = z.object({
  preferences: z.record(z.string(), z.any()).optional(),
  models_config: z.record(z.string(), z.any()).optional(),
  api_keys: z.record(z.string(), z.any()).optional(),
})
export type ProfileUpdatePayload = z.infer<typeof ProfileUpdatePayloadSchema>

export const UpdateUserPayloadSchema = z.object({
  name: z.string().min(2, { message: "Name must be at least 2 characters" }).optional(),
  email: z.string().email({ message: "Invalid email address" }).optional(),
  password: z.string().min(6, { message: "Password must be at least 6 characters" }).optional(),
})
export type UpdateUserPayload = z.infer<typeof UpdateUserPayloadSchema>

export const SessionCreatePayloadSchema = z.object({
  title: z.string().optional(),
})
export type SessionCreatePayload = z.infer<typeof SessionCreatePayloadSchema>

export const SessionUpdatePayloadSchema = z.object({
  title: z.string().trim().min(1, { message: "Title cannot be empty" }).optional(),
  archived: z.boolean().optional(),
})
export type SessionUpdatePayload = z.infer<typeof SessionUpdatePayloadSchema>

export const GitHubIngestPayloadSchema = z.object({
  repo_url: z.string().url({ message: "Invalid GitHub repository URL" }),
  branch: z.string().optional(),
  include_docs: z.boolean().optional(),
  visibility: z.enum(['public', 'private']).optional(),
  access_token: z.string().optional(),
})
export type GitHubIngestPayload = z.infer<typeof GitHubIngestPayloadSchema>

export const WebsiteIngestPayloadSchema = z.object({
  website_url: z.string().url({ message: "Invalid website URL" }),
})
export type WebsiteIngestPayload = z.infer<typeof WebsiteIngestPayloadSchema>

export const UploadPdfResponseSchema = z.object({
  id: z.string(),
  message: z.string(),
  status: z.string(),
})
export type UploadPdfResponse = z.infer<typeof UploadPdfResponseSchema>
