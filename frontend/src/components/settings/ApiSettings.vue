<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import { Key, Check, Loader2, Eye, EyeOff, Cpu, Layers, ShieldCheck } from 'lucide-vue-next'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import SectionCard from '@/components/common/SectionCard.vue'
import SelectField from '@/components/common/SelectField.vue'
import {
  API_KEY_FIELDS,
  EMBEDDING_PROVIDERS,
  LLM_PROVIDERS,
  type ApiKeyId,
  type EmbeddingProviderId,
  type ProviderApiKeys,
  type ProviderId,
} from '@/lib/llmProviders'

const props = defineProps<{
  provider: ProviderId | ''
  model: string
  embeddingProvider: EmbeddingProviderId | ''
  embeddingModel: string
  apiKeys: ProviderApiKeys
  isPending: boolean
}>()

const emit = defineEmits<{
  (
    e: 'save-api',
    payload: {
      provider: ProviderId | ''
      model: string
      embeddingProvider: EmbeddingProviderId | ''
      embeddingModel: string
      apiKeys: ProviderApiKeys
    }
  ): void
}>()

const localProvider = ref<ProviderId | ''>(props.provider)
const localModel = ref<string>(props.model)
const localEmbeddingProvider = ref<EmbeddingProviderId | ''>(props.embeddingProvider)
const localEmbeddingModel = ref<string>(props.embeddingModel)

const localApiKeys = reactive<ProviderApiKeys>({
  google: props.apiKeys.google,
  openai: props.apiKeys.openai,
  anthropic: props.apiKeys.anthropic,
  ollama: props.apiKeys.ollama,
})

const showKeys = reactive<Record<ApiKeyId, boolean>>({
  google: false,
  openai: false,
  anthropic: false,
  ollama: true,
})

watch(
  () => [
    props.provider,
    props.model,
    props.embeddingProvider,
    props.embeddingModel,
    props.apiKeys,
  ] as const,
  () => {
    localProvider.value = props.provider
    localModel.value = props.model
    localEmbeddingProvider.value = props.embeddingProvider
    localEmbeddingModel.value = props.embeddingModel
    localApiKeys.google = props.apiKeys.google
    localApiKeys.openai = props.apiKeys.openai
    localApiKeys.anthropic = props.apiKeys.anthropic
    localApiKeys.ollama = props.apiKeys.ollama
  },
  { deep: true }
)

const activeChatMeta = computed(
  () => LLM_PROVIDERS.find((p) => p.id === localProvider.value) ?? null
)

const activeEmbeddingMeta = computed(
  () =>
    EMBEDDING_PROVIDERS.find((p) => p.id === localEmbeddingProvider.value) ?? null
)

const availableChatModels = computed(() => {
  if (!activeChatMeta.value) return []
  const models = [...activeChatMeta.value.models]
  if (localModel.value && !models.some((m) => m.id === localModel.value)) {
    models.unshift({ id: localModel.value, label: localModel.value })
  }
  return models
})

const availableEmbeddingModels = computed(() => {
  if (!activeEmbeddingMeta.value) return []
  const models = [...activeEmbeddingMeta.value.models]
  if (
    localEmbeddingModel.value &&
    !models.some((m) => m.id === localEmbeddingModel.value)
  ) {
    models.unshift({
      id: localEmbeddingModel.value,
      label: localEmbeddingModel.value,
      dimensions: 768,
    })
  }
  return models
})

const availableChatOptions = computed(() =>
  availableChatModels.value.map((m) => ({
    value: m.id,
    label: `${m.label} (${m.id})`,
  }))
)

const availableEmbeddingOptions = computed(() =>
  availableEmbeddingModels.value.map((m) => ({
    value: m.id,
    label: `${m.label} (${m.id} · ${m.dimensions}d)`,
  }))
)

const selectChatProvider = (providerId: ProviderId) => {
  localProvider.value = providerId
  const meta = LLM_PROVIDERS.find((p) => p.id === providerId)
  if (meta && !meta.models.some((m) => m.id === localModel.value)) {
    localModel.value = meta.models[0]?.id || ''
  }
}

const selectEmbeddingProvider = (providerId: EmbeddingProviderId) => {
  localEmbeddingProvider.value = providerId
  const meta = EMBEDDING_PROVIDERS.find((p) => p.id === providerId)
  if (meta && !meta.models.some((m) => m.id === localEmbeddingModel.value)) {
    localEmbeddingModel.value = meta.models[0]?.id || ''
  }
}

const hasChanges = computed(() => {
  return (
    localProvider.value !== props.provider ||
    localModel.value !== props.model ||
    localEmbeddingProvider.value !== props.embeddingProvider ||
    localEmbeddingModel.value !== props.embeddingModel ||
    localApiKeys.google !== props.apiKeys.google ||
    localApiKeys.openai !== props.apiKeys.openai ||
    localApiKeys.anthropic !== props.apiKeys.anthropic ||
    localApiKeys.ollama !== props.apiKeys.ollama
  )
})

const activeChatKeyMissing = computed(
  () => Boolean(localProvider.value) && !localApiKeys[localProvider.value as ProviderId]?.trim()
)

const activeEmbeddingKeyMissing = computed(
  () =>
    Boolean(activeEmbeddingMeta.value?.requiresKey) &&
    Boolean(localEmbeddingProvider.value) &&
    !localApiKeys[localEmbeddingProvider.value as EmbeddingProviderId]?.trim()
)

const handleSubmit = () => {
  emit('save-api', {
    provider: localProvider.value,
    model: localModel.value,
    embeddingProvider: localEmbeddingProvider.value,
    embeddingModel: localEmbeddingModel.value,
    apiKeys: {
      google: localApiKeys.google.trim(),
      openai: localApiKeys.openai.trim(),
      anthropic: localApiKeys.anthropic.trim(),
      ollama: localApiKeys.ollama.trim(),
    },
  })
}
</script>

<template>
  <SectionCard
    title="AI Providers, Embeddings & API Keys"
    subtitle="Configure your chat LLM, document embedding provider/model, and API keys"
    :icon="Key"
    tone="purple"
    card-class="hover:border-slate-300 dark:hover:border-slate-700"
  >
    <form @submit.prevent="handleSubmit" class="space-y-6">
        <!-- Chat Model Provider Selection -->
        <div class="space-y-3">
          <div class="space-y-2">
            <Label class="text-xs font-bold text-slate-600 dark:text-slate-300 flex items-center gap-1.5">
              <Cpu class="w-3.5 h-3.5 text-indigo-500" />
              Chat Model Provider
            </Label>
            <div class="grid grid-cols-1 sm:grid-cols-3 gap-2.5" role="group" aria-label="Chat model provider">
              <button
                v-for="item in LLM_PROVIDERS"
                :key="item.id"
                type="button"
                :aria-pressed="localProvider === item.id"
                @click="selectChatProvider(item.id)"
                class="flex flex-col items-start gap-1 p-3 rounded-lg border text-left transition-all cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500"
                :class="
                  localProvider === item.id
                    ? 'border-indigo-500 bg-indigo-500/10 dark:bg-indigo-500/15 shadow-sm'
                    : 'border-slate-200 dark:border-slate-800 bg-slate-50/60 dark:bg-slate-900/40 hover:border-slate-300 dark:hover:border-slate-700'
                "
              >
                <div class="flex items-center justify-between w-full gap-2">
                  <span
                    class="text-xs font-bold"
                    :class="
                      localProvider === item.id
                        ? 'text-indigo-700 dark:text-indigo-300'
                        : 'text-slate-800 dark:text-slate-100'
                    "
                  >
                    {{ item.label }}
                  </span>
                  <span
                    v-if="localApiKeys[item.id]?.trim()"
                    class="inline-flex items-center gap-1 text-[10px] font-medium text-emerald-600 dark:text-emerald-400"
                  >
                    <ShieldCheck class="w-3 h-3" />
                    Key set
                  </span>
                </div>
                <span class="text-[11px] text-slate-500 dark:text-slate-400">
                  {{ item.description }}
                </span>
              </button>
            </div>
          </div>

          <!-- Chat Model Select -->
          <div class="space-y-1.5">
            <SelectField
              id="model-select"
              v-model="localModel"
              :label="activeChatMeta ? `Chat Model (${activeChatMeta.label})` : 'Chat Model'"
              :options="availableChatOptions"
              :disabled="!activeChatMeta"
            >
              <option v-if="!localModel" value="" disabled>
                {{ activeChatMeta ? 'Select a model…' : 'Select a chat provider above…' }}
              </option>
            </SelectField>
            <p
              v-if="activeChatKeyMissing && activeChatMeta"
              class="text-[11px] text-amber-600 dark:text-amber-400 font-medium"
            >
              Add your {{ activeChatMeta.label }} API key below before chatting with this model.
            </p>
          </div>
        </div>

        <!-- Embedding Provider Selection -->
        <div class="space-y-3 pt-4 border-t border-slate-100 dark:border-slate-800/80">
          <div class="space-y-2">
            <Label class="text-xs font-bold text-slate-600 dark:text-slate-300 flex items-center gap-1.5">
              <Layers class="w-3.5 h-3.5 text-emerald-500" />
              Embedding Provider
            </Label>
            <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5" role="group" aria-label="Embedding provider">
              <button
                v-for="item in EMBEDDING_PROVIDERS"
                :key="item.id"
                type="button"
                :aria-pressed="localEmbeddingProvider === item.id"
                @click="selectEmbeddingProvider(item.id)"
                class="flex flex-col items-start gap-1 p-3 rounded-lg border text-left transition-all cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-500"
                :class="
                  localEmbeddingProvider === item.id
                    ? 'border-emerald-500 bg-emerald-500/10 dark:bg-emerald-500/15 shadow-sm'
                    : 'border-slate-200 dark:border-slate-800 bg-slate-50/60 dark:bg-slate-900/40 hover:border-slate-300 dark:hover:border-slate-700'
                "
              >
                <div class="flex items-center justify-between w-full gap-2">
                  <span
                    class="text-xs font-bold"
                    :class="
                      localEmbeddingProvider === item.id
                        ? 'text-emerald-700 dark:text-emerald-300'
                        : 'text-slate-800 dark:text-slate-100'
                    "
                  >
                    {{ item.label }}
                  </span>
                  <span
                    v-if="!item.requiresKey"
                    class="text-[10px] font-medium text-slate-500 dark:text-slate-400"
                  >
                    Local
                  </span>
                  <span
                    v-else-if="localApiKeys[item.id]?.trim()"
                    class="inline-flex items-center gap-1 text-[10px] font-medium text-emerald-600 dark:text-emerald-400"
                  >
                    <ShieldCheck class="w-3 h-3" />
                    Key set
                  </span>
                </div>
                <span class="text-[11px] text-slate-500 dark:text-slate-400">
                  {{ item.description }}
                </span>
              </button>
            </div>
          </div>

          <!-- Embedding Model Select -->
          <div class="space-y-1.5">
            <SelectField
              id="embedding-model-select"
              v-model="localEmbeddingModel"
              :label="activeEmbeddingMeta ? `Embedding Model (${activeEmbeddingMeta.label})` : 'Embedding Model'"
              :options="availableEmbeddingOptions"
              :disabled="!activeEmbeddingMeta"
              select-class="focus:ring-emerald-500"
            >
              <option v-if="!localEmbeddingModel" value="" disabled>
                {{ activeEmbeddingMeta ? 'Select an embedding model…' : 'Select an embedding provider above…' }}
              </option>
            </SelectField>
            <p class="text-[11px] text-slate-500 dark:text-slate-400">
              Each embedding model uses its own vector collection; ingest documents with the same model you query with.
            </p>
            <p
              v-if="activeEmbeddingKeyMissing && activeEmbeddingMeta"
              class="text-[11px] text-amber-600 dark:text-amber-400 font-medium"
            >
              Add your {{ activeEmbeddingMeta.label }} API key below before ingesting or searching with this embedding model.
            </p>
          </div>
        </div>

        <!-- Provider API Keys -->
        <div class="space-y-3 pt-4 border-t border-slate-100 dark:border-slate-800/80">
          <div class="flex items-center justify-between gap-2 flex-wrap">
            <span class="text-xs font-bold text-slate-600 dark:text-slate-300">
              Provider API Keys &amp; Endpoints
            </span>
            <span class="text-[11px] text-slate-500 dark:text-slate-400">
              Stored per account · used for chat &amp; document embeddings
            </span>
          </div>

          <div
            v-for="field in API_KEY_FIELDS"
            :key="field.id"
            class="space-y-1.5 rounded-lg p-3 border transition-colors"
            :class="
              localProvider === field.id || localEmbeddingProvider === field.id
                ? 'border-indigo-500/30 bg-indigo-500/[0.03] dark:bg-indigo-500/[0.05]'
                : 'border-slate-200/80 dark:border-slate-800/80 bg-slate-50/40 dark:bg-slate-900/20'
            "
          >
            <div class="flex items-center justify-between gap-2 flex-wrap">
              <Label
                :for="`api-key-${field.id}`"
                class="text-xs font-semibold text-slate-700 dark:text-slate-200"
              >
                {{ field.label }}
              </Label>
              <div class="flex items-center gap-1.5">
                <Badge
                  v-if="localProvider === field.id"
                  class="bg-indigo-500/10 text-indigo-600 dark:text-indigo-300 border border-indigo-500/20 text-[10px] px-2 py-0 shadow-none"
                >
                  Chat
                </Badge>
                <Badge
                  v-if="localEmbeddingProvider === field.id"
                  class="bg-emerald-500/10 text-emerald-600 dark:text-emerald-300 border border-emerald-500/20 text-[10px] px-2 py-0 shadow-none"
                >
                  Embeddings
                </Badge>
              </div>
            </div>

            <div class="relative">
              <Input
                :id="`api-key-${field.id}`"
                v-model="localApiKeys[field.id]"
                :type="!field.isSecret || showKeys[field.id] ? 'text' : 'password'"
                :placeholder="field.placeholder"
                autocomplete="off"
                class="bg-white dark:bg-[#151b29]/70 border-slate-200 dark:border-slate-800 focus-visible:ring-indigo-500 h-9 font-mono text-xs"
                :class="field.isSecret ? 'pr-10' : ''"
              />
              <Button
                v-if="field.isSecret"
                type="button"
                variant="ghost"
                size="icon"
                :aria-label="`${showKeys[field.id] ? 'Hide' : 'Show'} ${field.label}`"
                class="absolute right-1 top-1/2 -translate-y-1/2 h-7 w-7 text-slate-400 hover:text-slate-700 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800"
                @click="showKeys[field.id] = !showKeys[field.id]"
              >
                <Eye v-if="showKeys[field.id]" class="h-4 w-4" />
                <EyeOff v-else class="h-4 w-4" />
              </Button>
            </div>

            <p v-if="field.hint" class="text-[11px] text-slate-500 dark:text-slate-400">
              {{ field.hint }}
            </p>
          </div>
        </div>

        <!-- Submit Button -->
        <Button
          type="submit"
          class="font-semibold transition-all duration-300 bg-gradient-to-r from-indigo-500 to-purple-600 hover:opacity-95 text-white shadow-md shadow-indigo-500/25 hover:shadow-lg hover:shadow-indigo-500/35 h-9"
          :disabled="isPending || !hasChanges"
        >
          <Loader2 v-if="isPending" class="mr-2 h-4 w-4 animate-spin" />
          <Check v-else class="mr-2 h-4 w-4" />
          {{ isPending ? 'Saving…' : 'Save API Settings' }}
        </Button>
      </form>
  </SectionCard>
</template>
