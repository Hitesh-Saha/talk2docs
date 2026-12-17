<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { useRouter } from 'vue-router'
import { toast } from 'vue-sonner'
import { Loader2 } from 'lucide-vue-next'
import { useGetDocuments, useDeleteDocument } from '@/api/ingestion'
import { formatDate, getApiErrorMessage } from '@/lib/utils'
import PageContainer from '@/components/common/PageContainer.vue'
import ConfirmDialog from '@/components/common/ConfirmDialog.vue'
import EmbeddingsFilters from '@/components/embeddings/EmbeddingsFilters.vue'
import DocumentGrid from '@/components/embeddings/DocumentGrid.vue'
import EmbeddingsPagination from '@/components/embeddings/EmbeddingsPagination.vue'
import type { DocumentItem } from '@/components/embeddings/DocumentGrid.vue'

const router = useRouter()
const searchQuery = ref('')
const statusFilter = ref('all')
const typeFilter = ref('all')
const currentPage = ref(1)
const itemsPerPage = 9
const pendingDeleteDoc = ref<DocumentItem | null>(null)
const deleteDialogOpen = ref(false)

const { data: rawDocuments, isLoading } = useGetDocuments()
const deleteDocumentMutation = useDeleteDocument()

watch([searchQuery, statusFilter, typeFilter], () => {
  currentPage.value = 1
})

const documents = computed<DocumentItem[]>(() => {
  return (rawDocuments.value || []).map((doc) => {
    let type = 'unknown'
    if (doc.source_type === 'file') {
      const ext = doc.source_name.split('.').pop()?.toLowerCase()
      if (ext) type = ext
    } else {
      type = doc.source_type
    }
    return {
      id: doc.id,
      name: doc.source_name,
      type,
      status: doc.status as 'completed' | 'processing' | 'failed',
      uploadedAt: formatDate(doc.created_at),
      chunks: doc.chunk_count,
      progress: doc.status === 'completed' ? 100 : doc.status === 'failed' ? 0 : 50,
    }
  })
})

const filteredDocuments = computed(() => {
  let f = documents.value
  if (searchQuery.value) {
    f = f.filter((d) => d.name.toLowerCase().includes(searchQuery.value.toLowerCase()))
  }
  if (statusFilter.value !== 'all') {
    f = f.filter((d) => d.status === statusFilter.value)
  }
  if (typeFilter.value !== 'all') {
    f = f.filter((d) => d.type === typeFilter.value)
  }
  return f
})

const totalPages = computed(() => Math.ceil(filteredDocuments.value.length / itemsPerPage))

const paginatedDocuments = computed(() => {
  const startIndex = (currentPage.value - 1) * itemsPerPage
  const endIndex = startIndex + itemsPerPage
  return filteredDocuments.value.slice(startIndex, endIndex)
})

const handleChatDocument = (_doc: DocumentItem) => {
  router.push('/secure/chat')
}

const requestDeleteDocument = (doc: DocumentItem) => {
  pendingDeleteDoc.value = doc
  deleteDialogOpen.value = true
}

const confirmDeleteDocument = async () => {
  const doc = pendingDeleteDoc.value
  pendingDeleteDoc.value = null
  if (!doc) return

  try {
    await deleteDocumentMutation.mutateAsync(doc.id)
    toast.success('Document deleted successfully')
  } catch (error: unknown) {
    toast.error(getApiErrorMessage(error, 'Failed to delete document'))
  }
}

const handlePageChange = (page: number) => {
  currentPage.value = page
}
</script>

<template>
  <PageContainer
    title="Embeddings"
    subtitle="View and manage your processed documents and vector database embeddings."
  >
    <!-- Filters Row -->
    <div class="animate-fade-in">
      <EmbeddingsFilters
        v-model:searchQuery="searchQuery"
        v-model:statusFilter="statusFilter"
        v-model:typeFilter="typeFilter"
      />
    </div>

    <!-- Main Content Area -->
    <div class="min-h-[300px]">
      <div
        v-if="isLoading"
        class="flex flex-col items-center justify-center py-20 text-slate-400 dark:text-slate-500 gap-3"
      >
        <Loader2 class="h-8 w-8 animate-spin text-indigo-500" />
        <p class="text-xs font-semibold uppercase tracking-wider">Loading vector database documents…</p>
      </div>

      <DocumentGrid
        v-else
        :documents="paginatedDocuments"
        :is-deleting="deleteDocumentMutation.isPending.value"
        @chat-document="handleChatDocument"
        @delete-document="requestDeleteDocument"
      />
    </div>

    <!-- Pagination Controls -->
    <div
      v-if="filteredDocuments.length > 0 && totalPages > 1"
      class="pt-4 border-t border-slate-100 dark:border-slate-800/80"
    >
      <EmbeddingsPagination
        :current-page="currentPage"
        :total-pages="totalPages"
        @change-page="handlePageChange"
      />
    </div>

    <ConfirmDialog
      v-model:open="deleteDialogOpen"
      title="Delete document?"
      :description="`Are you sure you want to delete &quot;${pendingDeleteDoc?.name || ''}&quot;? Its indexed vectors will be permanently removed.`"
      confirm-label="Delete Document"
      @confirm="confirmDeleteDocument"
      @cancel="pendingDeleteDoc = null"
    />
  </PageContainer>
</template>
