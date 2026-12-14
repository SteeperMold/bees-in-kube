<script setup lang="ts">
import { reactive, ref, watch } from 'vue'
import { loginRequest, signupRequest } from '@entities/session'
import { useSession } from '@shared/session'
import { GlassButton, GlassInput, GlassModal, useToast } from '@shared/ui'

const props = defineProps<{
  open: boolean
}>()

const emit = defineEmits<{
  close: []
}>()

const { saveSession } = useSession()
const { push } = useToast()

const mode = ref<'login' | 'signup'>('login')
const form = reactive({
  email: '',
  password: '',
  name: '',
})
const isSubmitting = ref(false)
const errorMessage = ref('')

watch(
  () => props.open,
  (open) => {
    if (!open) {
      errorMessage.value = ''
      form.password = ''
    }
  },
)

function switchMode(next: 'login' | 'signup') {
  mode.value = next
  errorMessage.value = ''
}

async function onSubmit() {
  if (isSubmitting.value) {
    return
  }

  if (!form.email.trim() || !form.password) {
    errorMessage.value = 'Укажите email и пароль'
    return
  }

  if (mode.value === 'signup' && !form.name.trim()) {
    errorMessage.value = 'Укажите имя'
    return
  }

  isSubmitting.value = true
  errorMessage.value = ''

  try {
    const session =
      mode.value === 'login'
        ? await loginRequest({
            email: form.email.trim(),
            password: form.password,
          })
        : await signupRequest({
            email: form.email.trim(),
            password: form.password,
            name: form.name.trim(),
          })

    saveSession(session)
    push(`Добро пожаловать, ${session.user.name}`, 'success')
    emit('close')
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : 'Не удалось выполнить вход'
  } finally {
    isSubmitting.value = false
  }
}
</script>

<template>
  <GlassModal
    :open="open"
    :title="mode === 'login' ? 'Вход в портал' : 'Регистрация'"
    subtitle="Песочницы можно создавать и без входа, но удаление требует аккаунта"
    max-width="max-w-sm"
    @close="emit('close')"
  >
    <form class="space-y-3.5" @submit.prevent="onSubmit">
      <div class="ios-fill inline-flex rounded-xl p-1">
        <button
          type="button"
          :class="[
            'flex-1 cursor-pointer rounded-lg px-3 py-1.5 text-xs font-medium transition-colors',
            mode === 'login'
              ? 'bg-[var(--ios-bg-grouped)] text-[var(--ios-text-primary)]'
              : 'text-[var(--ios-text-secondary)]',
          ]"
          @click="switchMode('login')"
        >
          Вход
        </button>
        <button
          type="button"
          :class="[
            'flex-1 cursor-pointer rounded-lg px-3 py-1.5 text-xs font-medium transition-colors',
            mode === 'signup'
              ? 'bg-[var(--ios-bg-grouped)] text-[var(--ios-text-primary)]'
              : 'text-[var(--ios-text-secondary)]',
          ]"
          @click="switchMode('signup')"
        >
          Регистрация
        </button>
      </div>

      <GlassInput v-if="mode === 'signup'" v-model="form.name" label="Имя" placeholder="Ваше имя" />

      <GlassInput v-model="form.email" label="Email" type="email" placeholder="user@example.com" />

      <GlassInput
        v-model="form.password"
        label="Пароль"
        type="password"
        placeholder="Не короче 8 символов"
      />

      <p v-if="errorMessage" class="text-xs text-rose-500 dark:text-rose-400">
        {{ errorMessage }}
      </p>

      <GlassButton type="submit" variant="primary" :loading="isSubmitting" class="w-full">
        {{ mode === 'login' ? 'Войти' : 'Зарегистрироваться' }}
      </GlassButton>
    </form>
  </GlassModal>
</template>
