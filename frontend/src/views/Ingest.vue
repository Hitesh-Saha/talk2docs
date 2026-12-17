<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { Upload, Globe, Github } from 'lucide-vue-next'
import { toast } from 'vue-sonner'
import { Card, CardContent } from '@/components/ui/card'
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs'
import {
  useIngestFile,
  useIngestGithub,
  useIngestWebsite,
  useGetDocuments,
  useDeleteDocument,
} from '@/api/ingestion'
import { getApiErrorMessage } from '@/lib/utils'
import PageContainer from '@/components/common/PageContainer.vue'
import FileIngest from '@/components/ingest/FileIngest.vue'
import UrlIngest from '@/components/ingest/UrlIngest.vue'
import GithubIngest from '@/components/ingest/GithubIngest.vue'
import IngestQueue from '@/components/ingest/IngestQueue.vue'

const ingestFileMutation = useIngestFile()
const ingestGithubMutation = useIngestGithub()
const ingestWebsiteMutation = useIngestWebsite()
const deleteDocumentMutation = useDeleteDocument()
const { data: documents } = useGetDocuments()

const isUploading = computed(() =>
  ingestFileMutation.isPending.value ||
  ingestGithubMutation.isPending.value ||
  ingestWebsiteMutation.isPending.value
)

type ProcessingItem = {
  id: string
  name: string
  status: 'processing' | 'completed' | 'failed'
  progress: number
}
const processingQueue = ref<ProcessingItem[]>([])
const previousStatuses = new Map<string, string>()

watch(
  documents,
  (docs) => {
    if (!docs) return
    const docIds = new Set(docs.map((d) => d.id))
    processingQueue.value = processingQueue.value.filter((item) => !docIds.has(item.id))

    for (const doc of docs) {
      const prev = previousStatuses.get(doc.id)
      if (prev === 'processing' && doc.status === 'completed') {
        toast.success(`"${doc.source_name}" is ready (${doc.chunk_count} chunks)`)
      } else if (prev === 'processing' && doc.status === 'failed') {
        toast.error(`Failed to ingest "${doc.source_name}"`)
      }
      previousStatuses.set(doc.id, doc.status)
    }
  },
  { immediate: true }
)

const enqueueOptimisticItem = (id: string, name: string) => {
  previousStatuses.set(id, 'processing')
  if (!documents.value?.some((d) => d.id === id)) {
    processingQueue.value.unshift({
      id,
      name,
      status: 'processing',
      progress: 50,
    })
  }
}

const handleUploadFiles = async (files: File[]) => {
  if (files.length === 0) return
  try {
    for (const file of files) {
      const res = await ingestFileMutation.mutateAsync(file)
      enqueueOptimisticItem(res.id, file.name)
    }
    toast.success(`${files.length} file(s) uploaded successfully`)
  } catch (error: unknown) {
    toast.error(getApiErrorMessage(error, 'Upload failed'))
  }
}

const handleIngestUrl = async (payload: { url: string; type: string }) => {
  try {
    const res = await ingestWebsiteMutation.mutateAsync({ website_url: payload.url })
    enqueueOptimisticItem(res.id, payload.url)
    toast.success('Website ingestion started')
  } catch (error: unknown) {
    toast.error(getApiErrorMessage(error, 'Ingestion failed'))
  }
}

const handleIngestGithub = async (payload: {
  url: string
  branch: string
  includeDocs: boolean
  visibility: 'public' | 'private'
  accessToken: string
}) => {
  try {
    const res = await ingestGithubMutation.mutateAsync({
      repo_url: payload.url,
      branch: payload.branch || undefined,
      include_docs: payload.includeDocs,
      visibility: payload.visibility,
      access_token: payload.visibility === 'private' ? payload.accessToken : undefined,
    })
    enqueueOptimisticItem(res.id, payload.url.split('/').pop() || 'Repository')
    toast.success('GitHub repository ingestion started')
  } catch (error: unknown) {
    toast.error(getApiErrorMessage(error, 'Ingestion failed'))
  }
}

const handleDeleteDocument = async (docId: string) => {
  try {
    await deleteDocumentMutation.mutateAsync(docId)
    toast.success('Document deleted successfully')
  } catch (error: unknown) {
    toast.error(getApiErrorMessage(error, 'Failed to delete document'))
  }
}
</script>

<template>
  <PageContainer
    title="Ingest Documents"
    subtitle="Upload and process documents to make them searchable with AI."
    max-width="4xl"
    spaced
  >
    <Card class="border-slate-200 dark:border-slate-800 bg-white dark:bg-[#151b29] shadow-sm overflow-hidden animate-fade-in">
      <CardContent class="p-6">
        <Tabs default-value="files" class="w-full">
          <TabsList class="grid w-full grid-cols-3 mb-6 bg-slate-100 dark:bg-slate-900/60 p-1 rounded-lg">
            <TabsTrigger
              value="files"
              class="flex flex-col justify-center items-center gap-2 py-2 text-xs font-semibold text-slate-500 dark:text-slate-400 data-[state=active]:bg-white dark:data-[state=active]:bg-[#151b29] data-[state=active]:text-indigo-600 dark:data-[state=active]:text-indigo-400 data-[state=active]:shadow-sm rounded-md transition-all duration-200 cursor-pointer"
            >
              <Upload class="h-4 w-4" />
              Upload Files
            </TabsTrigger>
            <TabsTrigger
              value="url"
              class="flex flex-col justify-center items-center gap-2 py-2 text-xs font-semibold text-slate-500 dark:text-slate-400 data-[state=active]:bg-white dark:data-[state=active]:bg-[#151b29] data-[state=active]:text-indigo-600 dark:data-[state=active]:text-indigo-400 data-[state=active]:shadow-sm rounded-md transition-all duration-200 cursor-pointer"
            >
              <Globe class="h-4 w-4" />
              From URL
            </TabsTrigger>
            <TabsTrigger
              value="github"
              class="flex flex-col justify-center items-center gap-2 py-2 text-xs font-semibold text-slate-500 dark:text-slate-400 data-[state=active]:bg-white dark:data-[state=active]:bg-[#151b29] data-[state=active]:text-indigo-600 dark:data-[state=active]:text-indigo-400 data-[state=active]:shadow-sm rounded-md transition-all duration-200 cursor-pointer"
            >
              <Github class="h-4 w-4" />
              GitHub Repo
            </TabsTrigger>
          </TabsList>

          <TabsContent value="files" class="focus-visible:outline-none">
            <FileIngest
              :is-uploading="isUploading"
              @upload-files="handleUploadFiles"
            />
          </TabsContent>

          <TabsContent value="url" class="focus-visible:outline-none">
            <UrlIngest
              :is-uploading="isUploading"
              @ingest-url="handleIngestUrl"
            />
          </TabsContent>

          <TabsContent value="github" class="focus-visible:outline-none">
            <GithubIngest
              :is-uploading="isUploading"
              @ingest-github="handleIngestGithub"
            />
          </TabsContent>
        </Tabs>
      </CardContent>
    </Card>

    <div class="animate-fade-in">
      <IngestQueue
        :processing-queue="processingQueue"
        :documents="documents"
        :is-deleting="deleteDocumentMutation.isPending.value"
        @delete-document="handleDeleteDocument"
      />
    </div>
  </PageContainer>
</template>
