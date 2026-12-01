<script setup lang="ts">
import { useId } from 'vue'
import { X } from '@lucide/vue'

withDefaults(
  defineProps<{
    modelValue: string
    label?: string
    placeholder?: string
    type?: string
    clearable?: boolean
    disabled?: boolean
    error?: string
  }>(),
  {
    label: undefined,
    placeholder: '',
    type: 'text',
    clearable: false,
    disabled: false,
    error: undefined,
  },
)

const emit = defineEmits<{
  'update:modelValue': [value: string]
}>()

const inputId = useId()

function onInput(event: Event) {
  const target = event.target as HTMLInputElement
  emit('update:modelValue', target.value)
}
</script>

<template>
  <div class="flex flex-col gap-1.5">
    <label v-if="label" :for="inputId" class="text-xs font-medium text-[var(--ios-text-secondary)]">
      {{ label }}
    </label>
    <div
      :class="[
        'ios-fill relative flex items-center rounded-xl px-3 transition-shadow duration-150 focus-within:ring-2 focus-within:ring-[var(--ios-tint)]',
        error ? 'ring-1 ring-rose-500/70' : '',
      ]"
    >
      <div v-if="$slots.prefix" class="mr-2 flex items-center text-[var(--ios-text-tertiary)]">
        <slot name="prefix" />
      </div>
      <input
        :id="inputId"
        :value="modelValue"
        :type="type"
        :placeholder="placeholder"
        :disabled="disabled"
        class="h-9 w-full bg-transparent text-sm text-[var(--ios-text-primary)] placeholder:text-[var(--ios-text-tertiary)] focus:outline-none disabled:opacity-50"
        @input="onInput"
      />
      <button
        v-if="clearable && modelValue"
        type="button"
        class="ml-1.5 flex h-5 w-5 cursor-pointer items-center justify-center rounded-full bg-black/10 text-[var(--ios-text-secondary)] transition-colors hover:bg-black/20 dark:bg-white/15 dark:hover:bg-white/25"
        aria-label="Очистить"
        @click="emit('update:modelValue', '')"
      >
        <X class="h-3 w-3" />
      </button>
    </div>
    <p v-if="error" class="text-xs text-rose-500 dark:text-rose-400">{{ error }}</p>
  </div>
</template>
