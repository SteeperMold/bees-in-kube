<script setup lang="ts">
import { AlertCircle, CheckCircle2, Info, X } from '@lucide/vue'
import { AnimatePresence, Motion } from 'motion-v'
import LiquidGlassSurface from './LiquidGlassSurface.vue'
import { useToast } from './useToast'

const { toasts, dismiss } = useToast()
</script>

<template>
  <div
    class="pointer-events-none fixed right-4 bottom-4 z-[60] flex max-w-sm flex-col gap-2 sm:right-6 sm:bottom-6"
    aria-live="polite"
  >
    <AnimatePresence>
      <Motion
        v-for="toast in toasts"
        :key="toast.id"
        as="div"
        :initial="{ opacity: 0, y: 6 }"
        :animate="{ opacity: 1, y: 0 }"
        :exit="{ opacity: 0, y: 4 }"
        :transition="{ duration: 0.18, ease: [0.32, 0.72, 0, 1] }"
        class="pointer-events-auto"
      >
        <LiquidGlassSurface variant="bar" rounded="full">
          <div class="flex items-center gap-2.5 px-4 py-2.5 text-sm text-[var(--ios-text-primary)]">
            <CheckCircle2
              v-if="toast.tone === 'success'"
              class="h-4 w-4 shrink-0 text-emerald-500"
            />
            <AlertCircle
              v-else-if="toast.tone === 'error'"
              class="h-4 w-4 shrink-0 text-rose-500"
            />
            <Info v-else class="h-4 w-4 shrink-0 text-[var(--ios-tint)]" />
            <span class="flex-1 text-xs font-medium">{{ toast.title }}</span>
            <button
              type="button"
              class="cursor-pointer rounded-full p-0.5 text-[var(--ios-text-tertiary)] transition-colors hover:text-[var(--ios-text-primary)]"
              aria-label="Скрыть уведомление"
              @click="dismiss(toast.id)"
            >
              <X class="h-3.5 w-3.5" />
            </button>
          </div>
        </LiquidGlassSurface>
      </Motion>
    </AnimatePresence>
  </div>
</template>
