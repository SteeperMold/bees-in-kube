<script setup lang="ts">
import { reactive, ref } from 'vue'
import { Plus, Trash2 } from '@lucide/vue'
import { createSandboxRequest, type SandboxCreateResponse } from '@entities/sandbox'
import { GlassButton, GlassInput, GlassTextarea, useToast } from '@shared/ui'

const emit = defineEmits<{
  created: [sandbox: SandboxCreateResponse]
  cancel: []
}>()

const { push } = useToast()

const form = reactive({
  name: '',
  owner: '',
  description: '',
})

const customLabels = ref<Array<{ key: string; value: string }>>([{ key: 'env', value: 'dev' }])
const isSubmitting = ref(false)
const errorMessage = ref('')

function addLabelRow() {
  customLabels.value.push({ key: '', value: '' })
}

function removeLabelRow(index: number) {
  customLabels.value.splice(index, 1)
}

async function onSubmit() {
  if (isSubmitting.value) {
    return
  }
  isSubmitting.value = true
  errorMessage.value = ''

  const labels: Record<string, string> = {}
  for (const row of customLabels.value) {
    const key = row.key.trim()
    const value = row.value.trim()
    if (key && value) {
      labels[key] = value
    }
  }

  try {
    const created = await createSandboxRequest({
      name: form.name.trim() || undefined,
      owner: form.owner.trim() || undefined,
      description: form.description.trim() || undefined,
      labels: Object.keys(labels).length > 0 ? labels : undefined,
    })
    push(`Песочница ${created.name} создана`, 'success')
    emit('created', created)
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : 'Не удалось создать песочницу'
    push(errorMessage.value, 'error')
  } finally {
    isSubmitting.value = false
  }
}
</script>

<template>
  <form class="space-y-4" @submit.prevent="onSubmit">
    <div class="grid grid-cols-1 gap-3.5 sm:grid-cols-2">
      <GlassInput v-model="form.name" label="Название" placeholder="api-gateway-dev" />
      <GlassInput v-model="form.owner" label="Владелец" placeholder="alex.morozov" />
    </div>

    <GlassTextarea
      v-model="form.description"
      label="Описание"
      placeholder="Назначение изолированного namespace"
      :rows="3"
    />

    <div class="space-y-2">
      <div class="flex items-center justify-between">
        <span class="text-xs font-medium text-[var(--ios-text-secondary)]">Метки Rancher</span>
        <button
          type="button"
          class="inline-flex cursor-pointer items-center gap-1 rounded-lg px-2 py-1 text-xs font-medium text-[var(--ios-tint)] transition-colors hover:bg-[var(--ios-tint-soft)]"
          @click="addLabelRow"
        >
          <Plus class="h-3.5 w-3.5" />
          Добавить
        </button>
      </div>

      <div class="space-y-2">
        <div v-for="(row, index) in customLabels" :key="index" class="flex items-center gap-2">
          <GlassInput v-model="row.key" placeholder="ключ" class="flex-1" />
          <GlassInput v-model="row.value" placeholder="значение" class="flex-1" />
          <button
            type="button"
            class="ios-fill flex h-9 w-9 shrink-0 cursor-pointer items-center justify-center rounded-xl text-[var(--ios-text-secondary)] transition-colors hover:text-rose-500"
            aria-label="Удалить метку"
            @click="removeLabelRow(index)"
          >
            <Trash2 class="h-4 w-4" />
          </button>
        </div>
      </div>
    </div>

    <p v-if="errorMessage" class="text-xs text-rose-500 dark:text-rose-400">
      {{ errorMessage }}
    </p>

    <div class="flex flex-wrap items-center justify-end gap-2 pt-2">
      <GlassButton variant="ghost" @click="emit('cancel')"> Отмена </GlassButton>
      <GlassButton type="submit" variant="primary" :loading="isSubmitting">
        Создать песочницу
      </GlassButton>
    </div>
  </form>
</template>
