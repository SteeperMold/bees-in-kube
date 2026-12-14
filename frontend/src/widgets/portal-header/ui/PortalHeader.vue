<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { Cloud, LogIn, LogOut, Moon, Plus, RefreshCw, Server, Sun } from '@lucide/vue'
import { AuthModal } from '@features/auth'
import { useTheme } from '@shared/lib'
import { useSession } from '@shared/session'
import { GlassButton, LiquidGlassSurface, useToast } from '@shared/ui'

defineProps<{
  apiHealthy: boolean | null
  rancherHealthy: boolean | null
  isRefreshing?: boolean
}>()

const emit = defineEmits<{
  create: []
  refresh: []
}>()

const { theme, toggleTheme } = useTheme()
const { user, isAuthenticated, logout } = useSession()
const { push } = useToast()

const isAuthOpen = ref(false)
const isMounted = ref(false)

function handleLogout() {
  logout()
  push('Вы вышли из аккаунта', 'success')
}

onMounted(() => {
  isMounted.value = true
})
</script>

<template>
  <header class="sticky top-3 z-30 mx-auto w-full max-w-5xl px-4 sm:top-4 sm:px-6">
    <LiquidGlassSurface variant="bar" rounded="full">
      <div class="flex items-center justify-between gap-3 px-4 py-2 sm:px-5">
        <div class="flex items-center gap-3.5">
          <NuxtLink
            to="/"
            class="text-sm font-semibold tracking-tight text-[var(--ios-text-primary)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ios-tint)]"
          >
            Bees in Kube
          </NuxtLink>

          <div class="hidden items-center gap-2.5 sm:flex">
            <span
              class="inline-flex items-center gap-1 text-[var(--ios-text-secondary)]"
              :title="
                apiHealthy === null ? 'API: проверка' : apiHealthy ? 'API: online' : 'API: offline'
              "
              :aria-label="
                apiHealthy === null ? 'API checking' : apiHealthy ? 'API online' : 'API offline'
              "
            >
              <Server class="h-3.5 w-3.5" aria-hidden="true" />
              <span
                :class="[
                  'h-1.5 w-1.5 rounded-full',
                  apiHealthy === null
                    ? 'bg-slate-400'
                    : apiHealthy
                      ? 'bg-emerald-500'
                      : 'bg-rose-500',
                ]"
              />
            </span>

            <span
              class="inline-flex items-center gap-1 text-[var(--ios-text-secondary)]"
              :title="
                rancherHealthy === null
                  ? 'Rancher: проверка'
                  : rancherHealthy
                    ? 'Rancher: connected'
                    : 'Rancher: unavailable'
              "
              :aria-label="
                rancherHealthy === null
                  ? 'Rancher checking'
                  : rancherHealthy
                    ? 'Rancher connected'
                    : 'Rancher unavailable'
              "
            >
              <Cloud class="h-3.5 w-3.5" aria-hidden="true" />
              <span
                :class="[
                  'h-1.5 w-1.5 rounded-full',
                  rancherHealthy === null
                    ? 'bg-slate-400'
                    : rancherHealthy
                      ? 'bg-sky-500'
                      : 'bg-rose-500',
                ]"
              />
            </span>
          </div>
        </div>

        <div class="flex items-center gap-1">
          <template v-if="isMounted">
            <span
              v-if="user"
              class="hidden max-w-32 truncate text-xs font-medium text-[var(--ios-text-secondary)] sm:inline"
              :title="user.email"
            >
              {{ user.name }}
            </span>

            <button
              v-if="isAuthenticated"
              type="button"
              class="flex h-8 w-8 cursor-pointer items-center justify-center rounded-full text-[var(--ios-text-secondary)] transition-colors hover:bg-[var(--ios-bg-fill)] hover:text-[var(--ios-text-primary)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ios-tint)]"
              aria-label="Выйти"
              title="Выйти"
              @click="handleLogout"
            >
              <LogOut class="h-4 w-4" />
            </button>

            <GlassButton
              v-else
              variant="secondary"
              size="sm"
              aria-label="Войти"
              @click="isAuthOpen = true"
            >
              <LogIn class="h-3.5 w-3.5" />
              <span class="hidden sm:inline">Войти</span>
            </GlassButton>
          </template>

          <button
            type="button"
            class="flex h-8 w-8 cursor-pointer items-center justify-center rounded-full text-[var(--ios-text-secondary)] transition-colors hover:bg-[var(--ios-bg-fill)] hover:text-[var(--ios-text-primary)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ios-tint)]"
            :aria-label="theme === 'dark' ? 'Светлая тема' : 'Тёмная тема'"
            :title="theme === 'dark' ? 'Светлая тема' : 'Тёмная тема'"
            @click="toggleTheme"
          >
            <Sun v-if="theme === 'dark'" class="h-4 w-4" />
            <Moon v-else class="h-4 w-4" />
          </button>

          <button
            type="button"
            class="flex h-8 w-8 cursor-pointer items-center justify-center rounded-full text-[var(--ios-text-secondary)] transition-colors hover:bg-[var(--ios-bg-fill)] hover:text-[var(--ios-text-primary)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ios-tint)] disabled:opacity-50"
            :disabled="isRefreshing"
            aria-label="Обновить"
            title="Обновить"
            @click="emit('refresh')"
          >
            <RefreshCw :class="['h-4 w-4', isRefreshing ? 'animate-spin' : '']" />
          </button>

          <GlassButton variant="primary" size="sm" @click="emit('create')">
            <Plus class="h-3.5 w-3.5" />
            <span>Создать</span>
          </GlassButton>
        </div>
      </div>
    </LiquidGlassSurface>

    <AuthModal :open="isAuthOpen" @close="isAuthOpen = false" />
  </header>
</template>
