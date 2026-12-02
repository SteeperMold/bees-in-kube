<script setup lang="ts">
import { onBeforeUnmount, onMounted } from 'vue'
import { X } from '@lucide/vue'
import { AnimatePresence, Motion } from 'motion-v'
import LiquidGlassSurface from './LiquidGlassSurface.vue'

const props = withDefaults(
  defineProps<{
    open: boolean
    title?: string
    subtitle?: string
    maxWidth?: string
  }>(),
  {
    title: undefined,
    subtitle: undefined,
    maxWidth: 'max-w-lg',
  },
)

const emit = defineEmits<{
  close: []
}>()

function onKeyDown(event: KeyboardEvent) {
  if (event.key === 'Escape' && props.open) {
    emit('close')
  }
}

onMounted(() => {
  window.addEventListener('keydown', onKeyDown)
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeyDown)
})
</script>

<template>
  <Teleport to="body">
    <AnimatePresence>
      <div
        v-if="open"
        class="fixed inset-0 z-50 flex items-center justify-center p-4 sm:p-6"
        role="dialog"
        aria-modal="true"
      >
        <Motion
          as="div"
          class="fixed inset-0 bg-black/25 backdrop-blur-xs dark:bg-black/55"
          :initial="{ opacity: 0 }"
          :animate="{ opacity: 1 }"
          :exit="{ opacity: 0 }"
          :transition="{ duration: 0.18, ease: [0.32, 0.72, 0, 1] }"
          @click="emit('close')"
        />

        <Motion
          as="div"
          :class="['relative z-10 w-full', maxWidth]"
          :initial="{ opacity: 0, scale: 0.985 }"
          :animate="{ opacity: 1, scale: 1 }"
          :exit="{ opacity: 0, scale: 0.985 }"
          :transition="{ duration: 0.2, ease: [0.32, 0.72, 0, 1] }"
        >
          <LiquidGlassSurface variant="sheet" rounded="3xl">
            <div class="p-6">
              <div class="mb-5 flex items-start justify-between gap-4">
                <div>
                  <h2
                    v-if="title"
                    class="text-base font-semibold tracking-tight text-[var(--ios-text-primary)]"
                  >
                    {{ title }}
                  </h2>
                  <p v-if="subtitle" class="mt-0.5 text-xs text-[var(--ios-text-secondary)]">
                    {{ subtitle }}
                  </p>
                </div>
                <button
                  type="button"
                  class="ios-fill flex h-7 w-7 shrink-0 cursor-pointer items-center justify-center rounded-full text-[var(--ios-text-secondary)] transition-colors hover:bg-[var(--ios-bg-fill-hover)] hover:text-[var(--ios-text-primary)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ios-tint)]"
                  aria-label="Закрыть"
                  @click="emit('close')"
                >
                  <X class="h-3.5 w-3.5" />
                </button>
              </div>
              <slot />
            </div>
          </LiquidGlassSurface>
        </Motion>
      </div>
    </AnimatePresence>
  </Teleport>
</template>
