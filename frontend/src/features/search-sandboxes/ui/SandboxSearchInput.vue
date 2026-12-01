<script setup lang="ts">
import { Search } from '@lucide/vue'
import { GlassInput } from '@shared/ui'

defineProps<{
  modelValue: string
}>()

const emit = defineEmits<{
  'update:modelValue': [value: string]
}>()
</script>

<template>
  <GlassInput
    :model-value="modelValue"
    clearable
    placeholder="Поиск..."
    @update:model-value="emit('update:modelValue', $event)"
  >
    <template #prefix>
      <Search class="h-4 w-4 text-[var(--ios-text-tertiary)]" />
    </template>
  </GlassInput>
</template>
