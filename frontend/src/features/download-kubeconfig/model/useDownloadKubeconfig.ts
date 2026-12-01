import { ref } from 'vue'
import { fetchSandboxKubeconfig } from '@entities/sandbox'
import { copyToClipboard, downloadTextFile } from '@shared/lib'
import { useToast } from '@shared/ui'

export function useDownloadKubeconfig() {
  const isDownloading = ref(false)
  const { push } = useToast()

  async function downloadById(sandboxId: string) {
    if (isDownloading.value) {
      return
    }
    isDownloading.value = true
    try {
      const payload = await fetchSandboxKubeconfig(sandboxId)
      downloadTextFile(payload.filename, payload.content)
      push(`Файл ${payload.filename} скачан`, 'success')
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Не удалось скачать kubeconfig'
      push(message, 'error')
    } finally {
      isDownloading.value = false
    }
  }

  function downloadRaw(namespace: string, content: string) {
    const filename = `${namespace}.kubeconfig.yaml`
    downloadTextFile(filename, content)
    push(`Файл ${filename} скачан`, 'success')
  }

  async function copyKubeconfigById(sandboxId: string) {
    if (isDownloading.value) {
      return
    }
    isDownloading.value = true
    try {
      const payload = await fetchSandboxKubeconfig(sandboxId)
      const ok = await copyToClipboard(payload.content)
      push(
        ok ? 'Kubeconfig скопирован в буфер обмена' : 'Не удалось скопировать kubeconfig',
        ok ? 'success' : 'error',
      )
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Не удалось получить kubeconfig'
      push(message, 'error')
    } finally {
      isDownloading.value = false
    }
  }

  return {
    isDownloading,
    downloadById,
    downloadRaw,
    copyKubeconfigById,
  }
}
