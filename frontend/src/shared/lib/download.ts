export function downloadTextFile(
  filename: string,
  content: string,
  mimeType = 'application/yaml',
): void {
  if (typeof document === 'undefined' || typeof URL === 'undefined') {
    return
  }
  const blob = new Blob([content], { type: `${mimeType};charset=utf-8` })
  const url = URL.createObjectURL(blob)
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = filename
  document.body.appendChild(anchor)
  anchor.click()
  document.body.removeChild(anchor)
  URL.revokeObjectURL(url)
}
