<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { AlertCircle, ArrowDown, Inbox, Plus, RotateCcw, Trash2 } from '@lucide/vue'
import { Motion } from 'motion-v'
import { SandboxCard, type SandboxItem } from '@entities/sandbox'
import { DownloadKubeconfigButton } from '@features/download-kubeconfig'
import { GlassButton, GlassSkeleton, LiquidGlassSurface } from '@shared/ui'

const props = defineProps<{
  items: SandboxItem[]
  isLoading: boolean
  isLoadingMore: boolean
  hasMore: boolean
  errorMessage: string
  hasActiveFilters: boolean
}>()

const emit = defineEmits<{
  select: [sandbox: SandboxItem]
  delete: [sandbox: SandboxItem]
  loadMore: []
  retry: []
  resetFilters: []
  create: []
}>()

const sentinelRef = ref<HTMLElement | null>(null)
let observer: IntersectionObserver | null = null

function setupObserver() {
  if (typeof IntersectionObserver === 'undefined') {
    return
  }
  observer?.disconnect()
  observer = new IntersectionObserver(
    (entries) => {
      const entry = entries[0]
      if (entry?.isIntersecting && props.hasMore && !props.isLoading && !props.isLoadingMore) {
        emit('loadMore')
      }
    },
    { rootMargin: '180px' },
  )
  if (sentinelRef.value) {
    observer.observe(sentinelRef.value)
  }
}

watch(sentinelRef, () => {
  setupObserver()
})

onMounted(() => {
  setupObserver()
})

onBeforeUnmount(() => {
  observer?.disconnect()
})
</script>

<template>
  <section class="space-y-4">
    <div v-if="isLoading" class="space-y-2">
      <GlassSkeleton v-for="n in 6" :key="n" />
    </div>

    <LiquidGlassSurface
      v-else-if="errorMessage && items.length === 0"
      variant="grouped"
      rounded="2xl"
    >
      <div class="flex flex-col items-center justify-center gap-3 px-6 py-12 text-center">
        <AlertCircle class="h-6 w-6 text-rose-500" />
        <div class="space-y-1">
          <h3 class="text-sm font-semibold text-[var(--ios-text-primary)]">
            Не удалось загрузить песочницы
          </h3>
          <p class="text-xs text-[var(--ios-text-secondary)]">{{ errorMessage }}</p>
        </div>
        <GlassButton variant="secondary" size="sm" @click="emit('retry')">
          <RotateCcw class="h-3.5 w-3.5" />
          Повторить
        </GlassButton>
      </div>
    </LiquidGlassSurface>

    <LiquidGlassSurface v-else-if="items.length === 0" variant="grouped" rounded="2xl">
      <div class="flex flex-col items-center justify-center gap-3 px-6 py-14 text-center">
        <Inbox class="h-7 w-7 text-[var(--ios-text-tertiary)]" />
        <div class="max-w-sm space-y-1">
          <h3 class="text-sm font-semibold text-[var(--ios-text-primary)]">
            {{ hasActiveFilters ? 'Ничего не найдено' : 'Нет песочниц' }}
          </h3>
          <p class="text-xs text-[var(--ios-text-secondary)]">
            {{
              hasActiveFilters
                ? 'Попробуйте изменить поисковый запрос или выбрать другой статус.'
                : 'Создайте первую изолированную Kubernetes-песочницу.'
            }}
          </p>
        </div>
        <div class="flex items-center gap-2 pt-1">
          <GlassButton
            v-if="hasActiveFilters"
            variant="secondary"
            size="sm"
            @click="emit('resetFilters')"
          >
            <RotateCcw class="h-3.5 w-3.5" />
            Сбросить
          </GlassButton>
          <GlassButton variant="primary" size="sm" @click="emit('create')">
            <Plus class="h-3.5 w-3.5" />
            Создать
          </GlassButton>
        </div>
      </div>
    </LiquidGlassSurface>

    <Motion
      v-else
      as="div"
      :initial="{ opacity: 0 }"
      :animate="{ opacity: 1 }"
      :transition="{ duration: 0.16, ease: [0.32, 0.72, 0, 1] }"
      class="space-y-4"
    >
      <LiquidGlassSurface variant="grouped" rounded="2xl" class="overflow-hidden">
        <div class="divide-y divide-[var(--ios-hairline)]">
          <SandboxCard
            v-for="sandbox in items"
            :key="sandbox.id"
            :sandbox="sandbox"
            @select="emit('select', $event)"
          >
            <template #actions>
              <DownloadKubeconfigButton :sandbox-id="sandbox.id" compact variant="ghost" />
              <button
                type="button"
                class="flex h-8 w-8 cursor-pointer items-center justify-center rounded-full text-[var(--ios-text-tertiary)] transition-colors hover:bg-rose-500/12 hover:text-rose-500 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ios-tint)]"
                title="Удалить"
                aria-label="Удалить песочницу"
                @click="emit('delete', sandbox)"
              >
                <Trash2 class="h-3.5 w-3.5" />
              </button>
            </template>
          </SandboxCard>
        </div>
      </LiquidGlassSurface>

      <div v-if="isLoadingMore" class="space-y-2">
        <GlassSkeleton v-for="n in 3" :key="`more-${n}`" />
      </div>

      <div v-if="hasMore" ref="sentinelRef" class="flex justify-center pt-1">
        <GlassButton
          variant="secondary"
          size="sm"
          :loading="isLoadingMore"
          @click="emit('loadMore')"
        >
          <ArrowDown v-if="!isLoadingMore" class="h-3.5 w-3.5" />
          Загрузить ещё
        </GlassButton>
      </div>
    </Motion>
  </section>
</template>
