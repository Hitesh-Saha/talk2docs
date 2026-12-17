<template>
  <PageContainer
    title="Dashboard"
    subtitle="Welcome back! Here's an overview of your workspace."
  >
    <template #actions>
      <Button
        as-child
        class="bg-gradient-to-r from-indigo-500 to-purple-600 hover:from-indigo-600 hover:to-purple-700 text-white font-semibold shadow-md py-2 px-4 cursor-pointer"
      >
        <router-link to="/secure/ingest">
          <Plus class="w-4 h-4 mr-2" />
          New Document
        </router-link>
      </Button>
    </template>

    <!-- Stat Cards Section -->
    <StatCards
      :total-documents="stats.totalDocuments"
      :processed-documents="stats.processedDocuments"
      :total-queries="stats.totalQueries"
    />

    <!-- Charts Section -->
    <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
      <ActivityChart
        class="lg:col-span-2"
        :documents="documents || []"
        :chats="chats || []"
      />
      <SourceDistributionChart :documents="documents || []" />
    </div>

    <!-- Main Content Layout -->
    <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
      <ChunkDistributionChart :documents="documents || []" />
      <RecentDocuments :documents="recentDocuments" />
      <QuickActions class="md:col-span-2 lg:col-span-1" />
    </div>

    <!-- Token Usage & Latency Analytics -->
    <UsageAnalyticsSection
      :analytics="usageAnalytics"
      :is-loading="isLoadingUsage"
    />
  </PageContainer>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { Plus } from 'lucide-vue-next'
import { useGetDocuments } from '@/api/ingestion'
import { useGetChats, useGetUsageAnalytics } from '@/api/chat'
import { formatDate } from '@/lib/utils'
import { Button } from '@/components/ui/button'
import PageContainer from '@/components/common/PageContainer.vue'
import StatCards from '@/components/dashboard/StatCards.vue'
import ActivityChart from '@/components/dashboard/ActivityChart.vue'
import SourceDistributionChart from '@/components/dashboard/SourceDistributionChart.vue'
import ChunkDistributionChart from '@/components/dashboard/ChunkDistributionChart.vue'
import RecentDocuments from '@/components/dashboard/RecentDocuments.vue'
import QuickActions from '@/components/dashboard/QuickActions.vue'
import UsageAnalyticsSection from '@/components/dashboard/UsageAnalyticsSection.vue'

const { data: documents } = useGetDocuments()
const { data: chats } = useGetChats()
const { data: usageAnalytics, isLoading: isLoadingUsage } = useGetUsageAnalytics()

const stats = computed(() => {
  const docs = documents.value || []
  const chs = chats.value || []
  return {
    totalDocuments: docs.length,
    processedDocuments: docs.filter((d) => d.status === 'completed').length,
    totalQueries: chs.length,
  }
})

const recentDocuments = computed(() => {
  const docs = documents.value || []
  return [...docs]
    .sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime())
    .slice(0, 5)
    .map((d) => ({
      id: d.id,
      name: d.source_name,
      uploadedAt: formatDate(d.created_at),
      status: d.status as 'completed' | 'processing' | 'failed',
    }))
})
</script>
