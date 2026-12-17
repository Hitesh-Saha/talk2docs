export type ProviderId = 'google' | 'openai' | 'anthropic'
export type EmbeddingProviderId = 'google' | 'openai' | 'ollama'
export type ApiKeyId = 'google' | 'openai' | 'anthropic' | 'ollama'

export interface LlmModelOption {
  id: string
  label: string
}

export interface LlmProviderOption {
  id: ProviderId
  label: string
  description: string
  keyLabel: string
  keyPlaceholder: string
  models: LlmModelOption[]
}

export interface EmbeddingModelOption {
  id: string
  label: string
  dimensions: number
}

export interface EmbeddingProviderOption {
  id: EmbeddingProviderId
  label: string
  description: string
  requiresKey: boolean
  keyLabel: string
  keyPlaceholder: string
  models: EmbeddingModelOption[]
}

export type ProviderApiKeys = Record<ApiKeyId, string>

export const LLM_PROVIDERS: LlmProviderOption[] = [
  {
    id: 'google',
    label: 'Google Gemini',
    description: 'Gemini 4 & 3.8 models',
    keyLabel: 'Google Gemini API Key',
    keyPlaceholder: 'AIzaSy...',
    models: [
      { id: 'gemini-4-hydrogen', label: 'Gemini 4 Hydrogen' },
      { id: 'gemini-4-neon', label: 'Gemini 4 Neon' },
      { id: 'gemini-4-carbon', label: 'Gemini 4 Carbon' },
      { id: 'gemini-3.8-flash', label: 'Gemini 3.8 Flash' },
    ],
  },
  {
    id: 'openai',
    label: 'OpenAI',
    description: 'GPT-4o, GPT-4.1 & o3-mini',
    keyLabel: 'OpenAI API Key',
    keyPlaceholder: 'sk-...',
    models: [
      { id: 'gpt-4o', label: 'GPT-4o' },
      { id: 'gpt-4o-mini', label: 'GPT-4o Mini' },
      { id: 'gpt-4.1', label: 'GPT-4.1' },
      { id: 'gpt-4.1-mini', label: 'GPT-4.1 Mini' },
      { id: 'o3-mini', label: 'o3-mini' },
    ],
  },
  {
    id: 'anthropic',
    label: 'Anthropic',
    description: 'Claude 4 & 3.5 series',
    keyLabel: 'Anthropic API Key',
    keyPlaceholder: 'sk-ant-...',
    models: [
      { id: 'claude-sonnet-4-20250514', label: 'Claude Sonnet 4' },
      { id: 'claude-3-7-sonnet-latest', label: 'Claude 3.7 Sonnet' },
      { id: 'claude-3-5-sonnet-latest', label: 'Claude 3.5 Sonnet' },
      { id: 'claude-3-5-haiku-latest', label: 'Claude 3.5 Haiku' },
    ],
  },
]

export const EMBEDDING_PROVIDERS: EmbeddingProviderOption[] = [
  {
    id: 'google',
    label: 'Google Gemini',
    description: '768-dim Gemini embeddings',
    requiresKey: true,
    keyLabel: 'Google Gemini API Key',
    keyPlaceholder: 'AIzaSy...',
    models: [
      { id: 'gemini-embedding-2', label: 'Gemini Embedding 2', dimensions: 768 },
      { id: 'gemini-embedding-001', label: 'Gemini Embedding 001', dimensions: 768 },
    ],
  },
  {
    id: 'openai',
    label: 'OpenAI',
    description: 'Text Embedding 3 & Ada',
    requiresKey: true,
    keyLabel: 'OpenAI API Key',
    keyPlaceholder: 'sk-...',
    models: [
      { id: 'text-embedding-3-small', label: 'Text Embedding 3 Small', dimensions: 1536 },
      { id: 'text-embedding-3-large', label: 'Text Embedding 3 Large', dimensions: 3072 },
      { id: 'text-embedding-ada-002', label: 'Text Embedding Ada 002', dimensions: 1536 },
    ],
  },
  {
    id: 'ollama',
    label: 'Ollama (Local)',
    description: 'Local embeddings, no API key',
    requiresKey: false,
    keyLabel: 'Ollama Base URL',
    keyPlaceholder: 'http://localhost:11434',
    models: [
      { id: 'nomic-embed-text', label: 'Nomic Embed Text', dimensions: 768 },
      { id: 'mxbai-embed-large', label: 'MxBai Embed Large', dimensions: 1024 },
      { id: 'all-minilm', label: 'All-MiniLM', dimensions: 384 },
    ],
  },
]

export interface ApiKeyFieldMeta {
  id: ApiKeyId
  label: string
  placeholder: string
  isSecret: boolean
  hint?: string
}

export const API_KEY_FIELDS: ApiKeyFieldMeta[] = [
  { id: 'google', label: 'Google Gemini API Key', placeholder: 'AIzaSy...', isSecret: true },
  { id: 'openai', label: 'OpenAI API Key', placeholder: 'sk-...', isSecret: true },
  { id: 'anthropic', label: 'Anthropic API Key', placeholder: 'sk-ant-...', isSecret: true },
  {
    id: 'ollama',
    label: 'Ollama Base URL (Optional)',
    placeholder: 'http://localhost:11434',
    isSecret: false,
    hint: 'Defaults to http://localhost:11434 when blank',
  },
]

export function isProviderId(value: string | undefined | null): value is ProviderId {
  return value === 'google' || value === 'openai' || value === 'anthropic'
}

export function isEmbeddingProviderId(value: string | undefined | null): value is EmbeddingProviderId {
  return value === 'google' || value === 'openai' || value === 'ollama'
}

export function inferProviderFromModel(model: string | undefined | null): ProviderId {
  const m = (model || '').trim().toLowerCase()
  if (m.startsWith('gpt-') || m.startsWith('o1') || m.startsWith('o3') || m.startsWith('o4')) {
    return 'openai'
  }
  if (m.startsWith('claude-')) {
    return 'anthropic'
  }
  return 'google'
}

export function inferEmbeddingProviderFromModel(model: string | undefined | null): EmbeddingProviderId {
  const m = (model || '').trim().toLowerCase()
  if (m.startsWith('text-embedding-3-') || m === 'text-embedding-ada-002') {
    return 'openai'
  }
  if (m === 'nomic-embed-text' || m === 'mxbai-embed-large' || m === 'all-minilm') {
    return 'ollama'
  }
  return 'google'
}

export function normalizeApiKeys(rawKeys: Record<string, any> | undefined | null): ProviderApiKeys {
  const keys = rawKeys || {}
  return {
    google: String(keys.google || keys.gemini || keys.Gemini || ''),
    openai: String(keys.openai || keys.OpenAI || ''),
    anthropic: String(keys.anthropic || keys.Anthropic || ''),
    ollama: String(keys.ollama || keys.Ollama || ''),
  }
}
