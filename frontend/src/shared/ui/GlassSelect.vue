<script setup lang="ts">
import { useId } from 'vue'
import { ChevronDown } from '@lucide/vue'

export interface SelectOption {
  value: string
  label: string
}

withDefaults(
  defineProps<{
    modelValue: string
    options: readonly SelectOption[]
    label?: string
    ariaLabel?: string
    disabled?: boolean
  }>(),
  {
    label: undefined,
    ariaLabel: undefined,
    disabled: false,
  },
)

const emit = defineEmits<{
  'update:modelValue': [value: string]
}>()

const selectId = useId()

function onChange(event: Event) {
  const target = event.target as HTMLSelectElement
  emit('update:modelValue', target.value)
}
</script>

<template>
  <div class="flex flex-col gap-1.5">
    <label
      v-if="label"
      :for="selectId"
      class="text-xs font-medium text-[var(--ios-text-secondary)]"
    >
      {{ label }}
    </label>
    <div
      class="ios-fill relative flex items-center rounded-xl px-3 transition-shadow duration-150 focus-within:ring-2 focus-within:ring-[var(--ios-tint)]"
    >
      <select
        :id="selectId"
        :value="modelValue"
        :aria-label="ariaLabel ?? label"
        :disabled="disabled"
        class="h-9 w-full cursor-pointer appearance-none bg-transparent pr-7 text-sm text-[var(--ios-text-primary)] focus:outline-none disabled:opacity-50"
        @change="onChange"
      >
        <option
          v-for="option in options"
          :key="option.value"
          :value="option.value"
          class="bg-[var(--ios-bg-grouped)] text-[var(--ios-text-primary)]"
        >
          {{ option.label }}
        </option>
      </select>
      <ChevronDown
        class="pointer-events-none absolute right-2.5 h-4 w-4 text-[var(--ios-text-tertiary)]"
        aria-hidden="true"
      />
    </div>
  </div>
</template>
