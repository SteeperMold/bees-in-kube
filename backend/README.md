# Backend

Бэкенд-сервис проекта **Bees-In-Kube** на FastAPI.
Отвечает за HTTP API, аутентификацию пользователей, бизнес-логику и
взаимодействие с инфраструктурой (PostgreSQL, Rancher API).

## Стек

- **Python 3.12+**
- **FastAPI** (`fastapi[standard]`) — HTTP API, OpenAPI/Swagger из коробки
- **SQLAlchemy 2** + **asyncpg** — асинхронная работа с PostgreSQL
- **PyJWT** — выпуск и проверка JWT access/refresh токенов
- **pwdlib + Argon2** — хеширование паролей
- **Pydantic Settings** (`pydantic-settings`) — конфигурация из `.env`
- **uv** — управление зависимостями и виртуальным окружением
- **Ruff** — линтер и форматтер
- **pytest** — тесты

## Структура проекта

```text
backend/
├── src/                  # корень исходного кода (src-layout)
│   ├── api/              # HTTP-слой: роутеры, схемы, middleware, зависимости
│   ├── clients/          # клиенты внешних сервисов (Rancher)
│   ├── core/             # настройки, БД, безопасность (JWT, пароли)
│   ├── domain/           # доменные модели, не зависящие от фреймворка
│   ├── models/           # SQLAlchemy ORM-модели
│   └── services/         # бизнес-логика, не зависящая от FastAPI
└── tests/                # pytest
```

## Запуск

Основной способ — из корня проекта:

```bash
docker compose up --build
```

Бэкенд стартует после PostgreSQL и `rancher-init`. Схема БД создаётся при
старте приложения (для MVP миграции не используются).

Для локальной разработки бэкенда нужны PostgreSQL и Rancher:

```bash
# 1. Установить зависимости (создаст/обновит .venv)
uv sync

# 2. Запустить dev-сервер
uv run fastapi dev src/main.py
```

После запуска:

- API: <http://127.0.0.1:8000/api/v1/health>
- Swagger UI: <http://127.0.0.1:8000/docs>
- ReDoc: <http://127.0.0.1:8000/redoc>

Production-запуск (без reload):

```bash
uv run uvicorn main:app --app-dir src --host 0.0.0.0 --port 8000
```

## Аутентификация и роли

В системе три вида пользователей:

| Роль | Как появляется | Права |
| --- | --- | --- |
| Анонимный | Не передаёт токен | Создавать песочницы |
| `user` | `/auth/signup` или `/auth/login` | Создавать песочницы и удалять **свои** |
| `admin` | Единственный администратор из переменных окружения | Создавать и удалять **любые** песочницы |

Пароли зарегистрированных пользователей хранятся в PostgreSQL только в виде
Argon2-хеша. Администратор не хранится в БД: его email, пароль и имя задаются
переменными `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `ADMIN_NAME`. Пароль
администратора из окружения хешируется в памяти при старте приложения.

### `POST /api/v1/auth/signup`

```json
{
  "email": "user@example.com",
  "password": "StrongPassword123",
  "name": "John"
}
```

### `POST /api/v1/auth/login`

```json
{
  "email": "user@example.com",
  "password": "StrongPassword123"
}
```

Оба эндпоинта возвращают:

```json
{
  "user": {
    "id": "123",
    "email": "user@example.com",
    "name": "John",
    "role": "user"
  },
  "accessToken": "eyJhbGciOi...",
  "refreshToken": "eyJhbGciOi..."
}
```

`signup` возвращает `201`, `login` — `200`. Повторный email и email
администратора при регистрации возвращают `409`. Неверные учётные данные —
`401`.

### Защищённые запросы

Access-токен передаётся в заголовке:

```http
Authorization: Bearer <accessToken>
```

Middleware `api/middleware/authentication.py` проверяет подпись, срок действия
и тип токена, затем загружает пользователя из БД и кладёт его в
`request.state.user`. Refresh-токен пока не принимается как access: эндпоинта
обновления токенов нет.

Правила доступа к песочницам:

- `GET /api/v1/sandboxes` — доступен анонимно. Параметры запроса: `q`
  (поиск по имени, владельцу и описанию), `status`
  (`ready`, `provisioning`, `removing`, `failed` или `all`), `sort_by`
  (`created_at`, `name`, `status`), `sort_order` (`asc`, `desc`), `offset`,
  `limit` (1–50). Ответ содержит `items`, `total`, `offset`, `limit`,
  `has_more` и `counts_by_status`; `kubeconfig` в списке не отдаётся;
- `GET /api/v1/sandboxes/{id}` — доступен анонимно; возвращает карточку
  песочницы без `kubeconfig`;
- `GET /api/v1/sandboxes/{id}/kubeconfig` — требует JWT и доступен только
  владельцу песочницы. Возвращает новый kubeconfig пользователя песочницы;
  администратор не может получать kubeconfig чужой песочницы;
- `POST /api/v1/sandboxes` — доступен анонимно. Тело запроса: `name`
  (обязательно), `owner` (обязательно для анонимного пользователя и
  администратора), `description` (необязательно). Для обычного пользователя
  владелец берётся из профиля, а переданный `owner` игнорируется. Ответ
  содержит `name`, `owner`, `description` и `kubeconfig`;
- `DELETE /api/v1/sandboxes/{id}` — требует аутентификации; обычный
  пользователь может удалить только свою песочницу, администратор — любую;
- песочница, созданная анонимно, может быть удалена только администратором.

Владелец песочницы хранится в метках проекта Rancher
`bees-in-kube/owner-id` и `bees-in-kube/owner-role`, а отображаемые имя,
владелец и описание — в аннотациях `bees-in-kube/name`,
`bees-in-kube/owner-name` и `bees-in-kube/description`. Отдельной таблицы
песочниц нет: источник истины — Rancher.

При повторной выдаче kubeconfig бэкенд временно меняет пароль служебного
пользователя Rancher, получает его токен и вызывает `generateKubeconfig`.
Пароль и временный токен не сохраняются и не попадают в логи. Новый kubeconfig
выдаётся вместо повторной передачи ранее созданного секрета.

## Слои и правила

Проект разделён на слои, чтобы бизнес-логику можно было тестировать и
переиспользовать независимо от HTTP.

### `api/` — HTTP-слой

- Роутеры FastAPI, эндпоинты, Pydantic-схемы запросов и ответов.
- Хендлеры — валидация входных данных, вызов сервиса и формирование ответа.
- При необходимости HTTP-статус пробрасывается через `HTTPException`.
- Нет прямого доступа к бизнес-логике и БД.
- Один модуль на ресурс/фичу — хорошая отправная точка.
- Новый модуль подключается в `api/router.py` через
  `api_router.include_router(...)`.
- Всё, что подключено к `api_router`, монтируется в `main.py` под префиксом
  `/api/v1`.

### `clients/` — клиенты сторонних сервисов

- Используются в сервисах для обращения к сторонним сервисам.
- Для реализации используется `httpx` (нет связи с `FastAPI`).
- Предоставляет публичные типизированные модели и ошибки ответов запросов к
  сервисам.

### `domain/` — доменные модели

- `User`, `UserRole` и другие модели, не зависящие от БД и FastAPI.
- Используются сервисами и `api/` для передачи данных между слоями.

### `models/` — ORM-модели

- SQLAlchemy-модели, привязанные к схеме PostgreSQL.
- Не содержат HTTP-логики и валидации запросов.

### `services/` — бизнес-логика

- Переиспользуемая логика, не зависящая от фреймворка: доменные модели,
  вычисления, оркестрация внешних API/БД.
- **Не импортирует FastAPI** (`Request`, `HTTPException`, роутеры и т. п.).
- Легко тестируется без запущенного сервера.
- Сервисы вызываются из `api/`; сами сервисы хендлеры не вызывают.

### `core/` — инфраструктура

- Настройки приложения и всё, что связано с внешним окружением:
  конфигурация, подключение к БД, безопасность, логирование.
- `settings.py` — `Settings` на базе `pydantic-settings`, читает `.env`.
- `database.py` — асинхронный engine и фабрика сессий.
- `security.py` — хеширование паролей и JWT.

### `main.py` — точка входа

- Создаёт приложение через `create_app()`.
- Настраивает `lifespan` (БД, клиент Rancher, сервисы).
- Подключает `api_router` с префиксом `/api/v1`.
- Экспортирует модульную переменную `app` — её ищет FastAPI CLI/uvicorn.

## Конфигурация

Настройки описаны в `src/core/settings.py` и читаются из переменных
окружения или файла `.env` в папке `backend/`.

| Переменная | По умолчанию | Описание |
| --- | --- | --- |
| `APP_TITLE` | `Bees-In-Kube API` | Заголовок приложения в `/docs` |
| `APP_ENV` | `development` | Окружение: `development`, `production`, `test` |
| `RANCHER_BASE_URL` | `https://localhost` | URL, на котором развернут Rancher |
| `RANCHER_API_TOKEN` | `YOUR_API_TOKEN` | API-токен для подключения к Rancher API |
| `RANCHER_API_TOKEN_FILE` | — | Файл с API-токеном (приоритетнее `RANCHER_API_TOKEN`) |
| `RANCHER_VERIFY_SSL` | `false` | Проверка SSL-сертификата Rancher |
| `RANCHER_TIMEOUT` | `10.0` | Тайм-аут запросов к Rancher |
| `RANCHER_PUBLIC_URL` | — | Публичный URL Rancher для endpoint в kubeconfig |
| `RANCHER_CLUSTER_ID` | `local` | ID кластера Rancher |
| `DATABASE_URL` | `postgresql+asyncpg://bees:bees-local-dev@localhost:5432/bees` | Подключение к PostgreSQL |
| `JWT_SECRET` | dev-секрет | Секрет подписи JWT, не короче 32 символов |
| `JWT_ALGORITHM` | `HS256` | Алгоритм подписи: `HS256`, `HS384`, `HS512` |
| `ACCESS_TOKEN_TTL_MINUTES` | `30` | Время жизни access-токена |
| `REFRESH_TOKEN_TTL_DAYS` | `30` | Время жизни refresh-токена |
| `ADMIN_EMAIL` | `admin@example.com` | Email единственного администратора |
| `ADMIN_PASSWORD` | `change-me-admin` | Пароль администратора, не короче 8 символов |
| `ADMIN_NAME` | `Administrator` | Отображаемое имя администратора |

В корне проекта лежит `.env.example` с примером значений. Не коммитьте
реальные секреты и не используйте dev-значения в production.

## Тесты и линтеры

Из корня проекта:

```bash
docker compose --profile test run --rm --build backend-tests
```

Сервис `backend-tests` запускает `ruff check`, `ruff format --check` и
`pytest`. Тесты используют in-memory SQLite и не требуют запущенных Rancher и
PostgreSQL.

Локально:

```bash
uv run ruff check src tests
uv run ruff format --check src tests
uv run pytest
```

## Об `__init__.py`

Пакеты внутри `src/` не требуют файлов `__init__.py`: используются
namespace-пакеты (PEP 420). `src/` — это корень импортов, а не пакет,
поэтому импорты пишутся **без** префикса `src.`:

```python
from api.router import api_router
from core.settings import Settings
from services.auth_service import AuthService
```

## Как добавить новый эндпоинт

1. Создайте сервис в `src/services/` с бизнес-логикой.
2. Создайте модуль в `src/api/endpoints/` с `APIRouter`, схемами и
   хендлерами, которые вызывают сервис.
3. Подключите его роутер в `src/api/router.py`.
4. Проверьте `uv run fastapi dev src/main.py` и `/docs`.
5. Прогоните `uv run ruff check src tests` и `uv run pytest`.

## Как настроить Rancher API

1. Локально разверните Rancher в docker-контейнере.
2. Зарегистрируйтесь / войдите в свой Rancher-аккаунт.
3. Откройте вкладку **Accounts & API Keys**.
4. Нажмите **Create API Key** и оставьте настройки ключа по умолчанию.
5. Нажмите **Create**. После создания вы окажетесь на странице с тремя
   ключами: **Access**, **Secret**, **Bearer**.
   **ВАЖНО:** сохраните ключи **Secret** и **Bearer**, т. к. после перехода со
   страницы их больше нигде нельзя получить (придётся заново создавать ключ).
6. Настройте `.env`-файл: в качестве `RANCHER_BASE_URL` укажите адрес своего
   ПК, в `RANCHER_API_TOKEN` положите свой **Bearer-токен**, полученный на
   предыдущем шаге.
