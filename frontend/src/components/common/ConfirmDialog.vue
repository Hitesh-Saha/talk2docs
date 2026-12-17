<script setup lang="ts">
import { ref, useId, watch } from 'vue'
import { AlertTriangle } from 'lucide-vue-next'
import { Button } from '@/components/ui/button'

const props = withDefaults(
  defineProps<{
    open: boolean
    title: string
    description: string
    confirmLabel?: string
    cancelLabel?: string
    destructive?: boolean
  }>(),
  {
    confirmLabel: 'Confirm',
    cancelLabel: 'Cancel',
    destructive: true,
  }
)

const emit = defineEmits<{
  (e: 'update:open', value: boolean): void
  (e: 'confirm'): void
  (e: 'cancel'): void
}>()

const dialogRef = ref<HTMLDialogElement | null>(null)
const titleId = useId()

watch(
  () => props.open,
  (isOpen) => {
    const dialog = dialogRef.value
    if (!dialog) return
    if (isOpen && !dialog.open) {
      dialog.showModal()
    } else if (!isOpen && dialog.open) {
      dialog.close()
    }
  }
)

const handleClose = () => {
  const dialog = dialogRef.value
  const result = dialog?.returnValue || ''
  if (dialog) dialog.returnValue = ''

  emit('update:open', false)
  if (result === 'confirm') {
    emit('confirm')
  } else {
    emit('cancel')
  }
}
</script>

<template>
  <dialog
    ref="dialogRef"
    :aria-labelledby="titleId"
    @close="handleClose"
    class="confirm-dialog m-auto w-[min(92vw,28rem)] rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#151b29] p-6 text-slate-800 dark:text-slate-100 shadow-2xl backdrop:bg-slate-950/60 backdrop:backdrop-blur-xs"
  >
    <div class="flex items-start gap-3.5">
      <div
        class="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border"
        :class="
          destructive
            ? 'bg-red-500/10 border-red-500/20 text-red-600 dark:text-red-400'
            : 'bg-indigo-500/10 border-indigo-500/20 text-indigo-600 dark:text-indigo-400'
        "
      >
        <AlertTriangle class="h-5 w-5" aria-hidden="true" />
      </div>
      <div class="space-y-1.5">
        <h1 :id="titleId" class="text-base font-bold text-slate-900 dark:text-slate-100">
          {{ title }}
        </h1>
        <p class="text-xs leading-relaxed text-slate-500 dark:text-slate-400">
          {{ description }}
        </p>
      </div>
    </div>

    <form method="dialog" class="mt-6 flex items-center justify-end gap-2.5">
      <Button
        type="submit"
        value="cancel"
        variant="outline"
        autofocus
        class="h-9 border-slate-200 dark:border-slate-700 text-xs font-semibold"
      >
        {{ cancelLabel }}
      </Button>
      <Button
        type="submit"
        value="confirm"
        class="h-9 text-xs font-semibold text-white"
        :class="
          destructive
            ? 'bg-red-600 hover:bg-red-700'
            : 'bg-indigo-600 hover:bg-indigo-700'
        "
      >
        {{ confirmLabel }}
      </Button>
    </form>
  </dialog>
</template>

<style scoped>
.confirm-dialog:modal {
  overscroll-behavior: contain;
}

.confirm-dialog::backdrop {
  overflow: hidden;
  overscroll-behavior: contain;
}
</style>
