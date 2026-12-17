<script setup lang="ts">
import { ref, watch } from 'vue'
import { toast } from 'vue-sonner'
import {
  useGetUser,
  useUpdateUser,
  useUpdateProfile,
  useDeleteUser,
} from '@/api/auth'
import {
  inferEmbeddingProviderFromModel,
  inferProviderFromModel,
  isEmbeddingProviderId,
  isProviderId,
  normalizeApiKeys,
  type EmbeddingProviderId,
  type ProviderApiKeys,
  type ProviderId,
} from '@/lib/llmProviders'
import { getApiErrorMessage } from '@/lib/utils'
import PageContainer from '@/components/common/PageContainer.vue'
import ConfirmDialog from '@/components/common/ConfirmDialog.vue'
import AccountSettings from '@/components/settings/AccountSettings.vue'
import ApiSettings from '@/components/settings/ApiSettings.vue'
import DangerZone from '@/components/settings/DangerZone.vue'

const name = ref('')
const email = ref('')
const selectedProvider = ref<ProviderId | ''>('')
const selectedModel = ref('')
const selectedEmbeddingProvider = ref<EmbeddingProviderId | ''>('')
const selectedEmbeddingModel = ref('')
const deleteDialogOpen = ref(false)
const apiKeys = ref<ProviderApiKeys>({
  google: '',
  openai: '',
  anthropic: '',
  ollama: '',
})

const { data: userData, isLoading: isUserLoading } = useGetUser()
const updateUserMutation = useUpdateUser()
const updateProfileMutation = useUpdateProfile()
const deleteUserMutation = useDeleteUser()

watch(
  userData,
  (v) => {
    if (v) {
      name.value = v.name || ''
      email.value = v.email || ''
      apiKeys.value = normalizeApiKeys(v.profile?.api_keys)

      const savedModel = String(v.profile?.models_config?.default_model || '').trim()
      const savedProvider = v.profile?.models_config?.default_provider
      selectedModel.value = savedModel
      selectedProvider.value = isProviderId(savedProvider)
        ? savedProvider
        : savedModel
        ? inferProviderFromModel(savedModel)
        : ''

      const savedEmbModel = String(v.profile?.models_config?.embedding_model || '').trim()
      const savedEmbProvider = v.profile?.models_config?.embedding_provider
      selectedEmbeddingModel.value = savedEmbModel
      selectedEmbeddingProvider.value = isEmbeddingProviderId(savedEmbProvider)
        ? savedEmbProvider
        : savedEmbModel
        ? inferEmbeddingProviderFromModel(savedEmbModel)
        : ''
    }
  },
  { immediate: true }
)

const handleSaveChanges = async (payload: { name: string; email: string }) => {
  try {
    await updateUserMutation.mutateAsync({
      name: payload.name,
      email: payload.email,
    })
    toast.success('Account information updated successfully')
  } catch (error: unknown) {
    toast.error(getApiErrorMessage(error, 'Failed to update account information'))
  }
}

const handleSaveApi = async (payload: {
  provider: ProviderId | ''
  model: string
  embeddingProvider: EmbeddingProviderId | ''
  embeddingModel: string
  apiKeys: ProviderApiKeys
}) => {
  if (!payload.provider || !payload.model) {
    toast.error('Please select a chat provider and model')
    return
  }
  if (!payload.embeddingProvider || !payload.embeddingModel) {
    toast.error('Please select an embedding provider and model')
    return
  }
  try {
    await updateProfileMutation.mutateAsync({
      api_keys: payload.apiKeys,
      models_config: {
        default_provider: payload.provider,
        default_model: payload.model,
        embedding_provider: payload.embeddingProvider,
        embedding_model: payload.embeddingModel,
      },
    })
    toast.success('Provider, embedding & API settings saved successfully')
  } catch (error: unknown) {
    toast.error(getApiErrorMessage(error, 'Failed to save API configurations'))
  }
}

const confirmDeleteAccount = async () => {
  try {
    await deleteUserMutation.mutateAsync()
    toast.success('Account deleted successfully')
  } catch (error: unknown) {
    toast.error(getApiErrorMessage(error, 'Failed to delete account'))
  }
}
</script>

<template>
  <PageContainer
    title="Settings"
    subtitle="Manage your account, chat & embedding models, and API keys."
    max-width="4xl"
  >
    <div class="space-y-4 animate-fade-in">
      <AccountSettings
        :name="name"
        :email="email"
        :is-pending="updateUserMutation.isPending.value"
        :is-loading="isUserLoading"
        @save-changes="handleSaveChanges"
      />

      <ApiSettings
        :provider="selectedProvider"
        :model="selectedModel"
        :embedding-provider="selectedEmbeddingProvider"
        :embedding-model="selectedEmbeddingModel"
        :api-keys="apiKeys"
        :is-pending="updateProfileMutation.isPending.value"
        @save-api="handleSaveApi"
      />

      <DangerZone
        :is-pending="deleteUserMutation.isPending.value"
        @delete-account="deleteDialogOpen = true"
      />
    </div>

    <ConfirmDialog
      v-model:open="deleteDialogOpen"
      title="Delete account?"
      description="Are you sure you want to permanently delete your account, personal configurations, and all indexed documents? This action cannot be undone."
      confirm-label="Delete Account"
      @confirm="confirmDeleteAccount"
    />
  </PageContainer>
</template>
