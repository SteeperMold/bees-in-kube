<script setup lang="ts">
import { SANDBOX_SORT_OPTIONS } from '@shared/config'
import { GlassSelect } from '@shared/ui'

defineProps<{
  modelValue: string
}>()

const emit = defineEmits<{
  'update:modelValue': [value: string]
}>()
</script>

<template>
  <GlassSelect
    :model-value="modelValue"
    :options="SANDBOX_SORT_OPTIONS"
    @update:model-value="emit('update:modelValue', $event)"
  />
</template>
