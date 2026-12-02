import { ref } from 'vue'

export interface ToastMessage {
  id: string
  title: string
  tone: 'info' | 'success' | 'error'
}

const toasts = ref<ToastMessage[]>([])

export function useToast() {
  function push(title: string, tone: ToastMessage['tone'] = 'info', durationMs = 3400) {
    const id = `${Date.now()}-${Math.random().toString(16).slice(2, 7)}`
    toasts.value = [...toasts.value, { id, title, tone }]
    if (typeof window !== 'undefined') {
      window.setTimeout(() => {
        dismiss(id)
      }, durationMs)
    }
  }

  function dismiss(id: string) {
    toasts.value = toasts.value.filter((item) => item.id !== id)
  }

  return {
    toasts,
    push,
    dismiss,
  }
}
