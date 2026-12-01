<script setup lang="ts">
import { useId } from 'vue'

withDefaults(
  defineProps<{
    modelValue: string
    label?: string
    placeholder?: string
    rows?: number
    disabled?: boolean
  }>(),
  {
    label: undefined,
    placeholder: '',
    rows: 3,
    disabled: false,
  },
)

const emit = defineEmits<{
  'update:modelValue': [value: string]
}>()

const textareaId = useId()

function onInput(event: Event) {
  const target = event.target as HTMLTextAreaElement
  emit('update:modelValue', target.value)
}
</script>

<template>
  <div class="flex flex-col gap-1.5">
    <label
      v-if="label"
      :for="textareaId"
      class="text-xs font-medium text-[var(--ios-text-secondary)]"
    >
      {{ label }}
    </label>
    <div
      class="ios-fill rounded-xl p-3 transition-shadow duration-150 focus-within:ring-2 focus-within:ring-[var(--ios-tint)]"
    >
      <textarea
        :id="textareaId"
        :value="modelValue"
        :rows="rows"
        :placeholder="placeholder"
        :disabled="disabled"
        class="w-full resize-none bg-transparent text-sm text-[var(--ios-text-primary)] placeholder:text-[var(--ios-text-tertiary)] focus:outline-none disabled:opacity-50"
        @input="onInput"
      />
    </div>
  </div>
</template>
