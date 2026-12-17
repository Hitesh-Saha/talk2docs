import type { ClassValue } from "clsx"
import { clsx } from "clsx"
import { twMerge } from "tailwind-merge"
import { FileText, Globe, Github, File } from "lucide-vue-next"

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

export const getIconType = (type: string) => {
  switch (type) {
    case 'pdf':
    case 'docx':
    case 'txt':
    case 'md':
      return FileText
    case 'web':
    case 'website':
      return Globe
    case 'github':
      return Github
    default:
      return File
  }
}

export const formatFileSize = (bytes: number) => {
  if (bytes === 0) return 'N/A'
  const k = 1024
  const sizes = ['Bytes', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
}

export const formatDate = (
  dateStr: string,
  options?: Intl.DateTimeFormatOptions
): string => {
  const date = new Date(dateStr)
  if (Number.isNaN(date.getTime())) return dateStr
  return date.toLocaleDateString(undefined, options)
}

export const getApiErrorMessage = (error: unknown, fallback: string): string => {
  if (typeof error === 'object' && error !== null) {
    const maybeErr = error as {
      response?: { data?: { detail?: unknown } }
      issues?: Array<{ message?: string }>
      message?: unknown
    }
    const detail = maybeErr.response?.data?.detail
    if (typeof detail === 'string' && detail.trim()) return detail
    const firstIssue = maybeErr.issues?.[0]?.message
    if (typeof firstIssue === 'string' && firstIssue.trim()) return firstIssue
    if (typeof maybeErr.message === 'string' && maybeErr.message.trim()) {
      return maybeErr.message
    }
  }
  return fallback
}
