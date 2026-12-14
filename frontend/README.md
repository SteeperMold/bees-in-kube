# Frontend

UI портала песочниц на Nuxt 4, Vue 3 и Tailwind CSS. Приложение работает с
реальным FastAPI-бэкендом через собственный серверный прокси.

## Запуск

Основной способ — из корня проекта:

```bash
docker compose up --build
docker compose up -d --build frontend   # пересобрать только фронтенд
```

Портал будет доступен на <http://localhost:3000>. Порт можно переопределить
переменной `PORTAL_PORT`.

Для локальной разработки нужен только Node.js:

```bash
npm install
npm run dev
```

Dev-сервер стартует на <http://localhost:3000> и проксирует `/api/**` в
`http://127.0.0.1:8000` (бэкенд из compose).

## Связь с бэкендом

- `server/api/[...path].ts` — catch-all прокси: запросы `/api/**` уходят в
  бэкенд, адрес берётся из `runtimeConfig.backendBaseUrl`
  (переменная `NUXT_BACKEND_BASE_URL`, в compose — `http://backend:8000`).
- `src/shared/api/client.ts` — обёртка над `fetch`: база `/api/v1`,
  Bearer-токен из сессии, обработка `204` и ошибок FastAPI (`detail`).
- `src/shared/session/store.ts` — хранение сессии и токена в `localStorage`.
- `src/entities/sandbox/api/sandboxApi.ts` — список, карточка, создание и
  удаление песочниц.
- `src/features/auth/ui/AuthModal.vue` — вход и регистрация.

Прокси сохраняет same-origin, поэтому CORS на бэкенде не нужен. Браузер не
обращается к Rancher напрямую.

## Проверки

Из корня проекта:

```bash
docker compose --profile test run --rm --build frontend-tests
```

Сервис запускает `eslint`, `prettier --check`, `nuxt typecheck` и `vitest`.

Локально:

```bash
npm run lint
npm run format:check
npm run typecheck
npm run test
```
