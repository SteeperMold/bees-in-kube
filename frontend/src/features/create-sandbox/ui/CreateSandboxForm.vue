<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { createSandboxRequest, type SandboxCreateResponse } from '@entities/sandbox'
import { useSession } from '@shared/session'
import { GlassButton, GlassInput, GlassTextarea, useToast } from '@shared/ui'

const emit = defineEmits<{
  created: [sandbox: SandboxCreateResponse]
  cancel: []
}>()

const { push } = useToast()
const { user } = useSession()

const showOwnerField = computed(() => user.value?.role !== 'user')

const form = reactive({
  name: '',
  owner: '',
  description: '',
})

const isSubmitting = ref(false)
const nameError = ref('')
const ownerError = ref('')
const errorMessage = ref('')

async function onSubmit() {
  if (isSubmitting.value) {
    return
  }

  nameError.value = form.name.trim() ? '' : 'Укажите название песочницы'
  ownerError.value =
    showOwnerField.value && !form.owner.trim() ? 'Укажите имя владельца песочницы' : ''
  errorMessage.value = ''

  if (nameError.value || ownerError.value) {
    return
  }

  isSubmitting.value = true

  try {
    const created = await createSandboxRequest({
      name: form.name.trim(),
      owner: showOwnerField.value ? form.owner.trim() : undefined,
      description: form.description.trim() || undefined,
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
      <GlassInput
        v-model="form.name"
        label="Название"
        placeholder="api-gateway-dev"
        :error="nameError"
      />
      <GlassInput
        v-if="showOwnerField"
        v-model="form.owner"
        label="Владелец"
        placeholder="alex.morozov"
        :error="ownerError"
      />
    </div>

    <p v-if="user?.role === 'user'" class="text-xs text-[var(--ios-text-secondary)]">
      Песочница будет создана от имени {{ user.name }}.
    </p>

    <GlassTextarea
      v-model="form.description"
      label="Описание"
      placeholder="Назначение изолированного namespace"
      :rows="3"
    />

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
