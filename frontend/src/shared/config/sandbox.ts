export const DEFAULT_PAGE_SIZE = 9

export const SANDBOX_SORT_OPTIONS = [
  { value: 'createdAt:desc', label: 'Сначала новые' },
  { value: 'createdAt:asc', label: 'Сначала старые' },
  { value: 'name:asc', label: 'По имени (A → Z)' },
  { value: 'name:desc', label: 'По имени (Z → A)' },
  { value: 'status:asc', label: 'По статусу' },
] as const

export const SANDBOX_STATUS_OPTIONS = [
  { value: 'all', label: 'Все' },
  { value: 'ready', label: 'Готовы' },
  { value: 'provisioning', label: 'Создаются' },
  { value: 'updating', label: 'Обновляются' },
  { value: 'removing', label: 'Удаляются' },
  { value: 'failed', label: 'Ошибки' },
] as const
