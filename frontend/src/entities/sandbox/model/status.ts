import type { SandboxStatus } from './types'

export interface SandboxStatusMeta {
  label: string
  tone: 'blue' | 'emerald' | 'amber' | 'rose' | 'slate'
  pulse: boolean
}

export const SANDBOX_STATUS_META: Record<SandboxStatus, SandboxStatusMeta> = {
  ready: {
    label: 'Готова',
    tone: 'emerald',
    pulse: false,
  },
  provisioning: {
    label: 'Создаётся',
    tone: 'blue',
    pulse: true,
  },
  updating: {
    label: 'Обновляется',
    tone: 'amber',
    pulse: true,
  },
  removing: {
    label: 'Удаляется',
    tone: 'slate',
    pulse: true,
  },
  failed: {
    label: 'Ошибка',
    tone: 'rose',
    pulse: false,
  },
}
