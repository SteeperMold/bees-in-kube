<script setup lang="ts">
import { reactive, ref, watch } from 'vue'
import { Plus, Save, Trash2 } from '@lucide/vue'
import { updateSandboxRequest, type SandboxItem, type SandboxStatus } from '@entities/sandbox'
import { GlassButton, GlassInput, GlassSelect, GlassTextarea, useToast } from '@shared/ui'

const props = defineProps<{
  sandbox: SandboxItem
}>()

const emit = defineEmits<{
  updated: [sandbox: SandboxItem]
  cancel: []
}>()

const { push } = useToast()

const statusOptions = [
  { value: 'ready', label: 'Готова (ready)' },
  { value: 'provisioning', label: 'Создаётся (provisioning)' },
  { value: 'updating', label: 'Обновляется (updating)' },
  { value: 'removing', label: 'Удаляется (removing)' },
  { value: 'failed', label: 'Ошибка (failed)' },
]

const form = reactive({
  name: '',
  owner: '',
  description: '',
  status: 'ready' as SandboxStatus,
})

const editableLabels = ref<Array<{ key: string; value: string }>>([])
const isSaving = ref(false)
const nameError = ref('')

function syncFromSandbox(sandbox: SandboxItem) {
  form.name = sandbox.name
  form.owner = sandbox.owner
  form.description = sandbox.description
  form.status = sandbox.status
  editableLabels.value = Object.entries(sandbox.labels)
    .filter(([key]) => !key.startsWith('bees-in-kube/'))
    .map(([key, value]) => ({ key, value }))
}

watch(
  () => props.sandbox,
  (next) => {
    syncFromSandbox(next)
  },
  { immediate: true },
)

function addLabelRow() {
  editableLabels.value.push({ key: '', value: '' })
}

function removeLabelRow(index: number) {
  editableLabels.value.splice(index, 1)
}

async function onSubmit() {
  if (!form.name.trim()) {
    nameError.value = 'Название песочницы не может быть пустым'
    return
  }
  nameError.value = ''
  isSaving.value = true

  const labels: Record<string, string> = {}
  for (const row of editableLabels.value) {
    const key = row.key.trim()
    const value = row.value.trim()
    if (key && value && !key.startsWith('bees-in-kube/')) {
      labels[key] = value
    }
  }

  try {
    const updated = await updateSandboxRequest(props.sandbox.id, {
      name: form.name.trim(),
      owner: form.owner.trim() || props.sandbox.owner,
      description: form.description.trim(),
      status: form.status,
      labels,
    })
    push(`Песочница ${updated.name} обновлена`, 'success')
    emit('updated', updated)
  } catch (error) {
    const message = error instanceof Error ? error.message : 'Не удалось обновить песочницу'
    push(message, 'error')
  } finally {
    isSaving.value = false
  }
}
</script>

<template>
  <form class="space-y-4" @submit.prevent="onSubmit">
    <GlassInput
      v-model="form.name"
      label="Название"
      placeholder="Введите название песочницы"
      :error="nameError"
    />

    <div class="grid grid-cols-1 gap-3.5 sm:grid-cols-2">
      <GlassInput v-model="form.owner" label="Владелец" placeholder="Владелец песочницы" />
      <GlassSelect
        :model-value="form.status"
        label="Состояние"
        :options="statusOptions"
        @update:model-value="form.status = $event as SandboxStatus"
      />
    </div>

    <GlassTextarea
      v-model="form.description"
      label="Описание"
      placeholder="Назначение песочницы"
      :rows="3"
    />

    <div class="space-y-2">
      <div class="flex items-center justify-between">
        <span class="text-xs font-medium text-[var(--ios-text-secondary)]">
          Пользовательские метки
        </span>
        <button
          type="button"
          class="inline-flex cursor-pointer items-center gap-1 rounded-lg px-2 py-1 text-xs font-medium text-[var(--ios-tint)] transition-colors hover:bg-[var(--ios-tint-soft)]"
          @click="addLabelRow"
        >
          <Plus class="h-3.5 w-3.5" />
          Добавить
        </button>
      </div>

      <div v-if="editableLabels.length === 0" class="text-xs text-[var(--ios-text-tertiary)]">
        Пользовательских меток нет. Системные метки bees-in-kube/* сохраняются автоматически.
      </div>

      <div v-else class="space-y-2">
        <div v-for="(row, index) in editableLabels" :key="index" class="flex items-center gap-2">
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

    <div class="flex items-center justify-end gap-2 pt-2">
      <GlassButton variant="ghost" @click="emit('cancel')"> Отмена </GlassButton>
      <GlassButton type="submit" variant="primary" :loading="isSaving">
        <Save class="h-4 w-4" />
        Сохранить
      </GlassButton>
    </div>
  </form>
</template>
