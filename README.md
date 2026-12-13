# Портал запроса Kubernetes-песочниц

Учебный продуктовый проект в формате «учимся, создавая»: веб-портал, через
который пользователь может запросить изолированное Kubernetes-окружение
(песочницу) для запуска своего приложения.

> [!IMPORTANT]
> Репозиторий находится в активной разработке. Бэкенд уже умеет создавать и
> удалять песочницы через Rancher API, регистрировать пользователей и
> проверять JWT. Фронтенд пока работает с демонстрационным in-memory
> хранилищем и ещё не подключён к бэкенду. Команды и адреса ниже описывают
> **целевое состояние MVP**; фактический прогресс — в разделе
> [«Текущее состояние»](#текущее-состояние).

## Содержание

- [Цель](#цель)
- [Ключевое требование: только Docker](#ключевое-требование-только-docker)
- [Требования к хосту](#требования-к-хосту)
- [Быстрый старт](#быстрый-старт)
- [Адреса после запуска](#адреса-после-запуска)
- [Аутентификация](#аутентификация)
- [Использование песочницы](#использование-песочницы)
- [Что такое песочница](#что-такое-песочница)
- [Архитектура](#архитектура)
- [MVP](#mvp)
- [Документация](#документация)
- [Тесты](#тесты)
- [Решение проблем](#решение-проблем)
- [Подход](#подход)
- [Сроки и инструменты](#сроки-и-инструменты)
- [Структура репозитория](#структура-репозитория)
- [Текущее состояние](#текущее-состояние)

## Цель

Сделать работающий портал, в котором пользователь одним
нажатием получает Kubernetes-песочницу и данные для подключения к ней.

### Ключевое требование: только Docker

Все компоненты, включая Rancher, работают в обычном Docker. Весь проект
поднимается **одной командой** вместе со сборкой:

```bash
docker compose up --build
```

### Требования к хосту

- Docker Engine или Docker Desktop с Compose v2;
- разрешены привилегированные контейнеры (Rancher в Docker без этого не
  работает; rootless Docker и Podman могут не подойти);
- Docker доступно не меньше 6–8 ГБ ОЗУ.

## Быстрый старт

> Целевой сценарий MVP.

```bash
docker compose up --build          # первый запуск занимает несколько минут (настройка Rancher)
# или: docker compose up --build -d --wait   (возвращает управление, когда все сервисы healthy)
```

1. Откройте <http://localhost:8080> и нажмите **Create sandbox**.
2. Скачайте kubeconfig (токен показывается только один раз).
3. Используйте его с хоста:

   ```bash
   export KUBECONFIG=$PWD/sandbox-<id>.kubeconfig.yaml
   kubectl -n sandbox-<id> create deployment web --image=nginx
   kubectl -n sandbox-<id> get pods
   kubectl get namespaces            # Forbidden: доступ ограничен namespace песочницы
   ```

То же самое без UI:

```bash
curl -s -X POST http://localhost:8080/api/sandboxes
# {"id": "...", "namespace": "sandbox-...", "status": "ready",
#  "endpoint": "https://localhost:8443/k8s/clusters/local",
#  "token": "kubeconfig-u-...", "kubeconfig": "...", "created_at": "..."}
```

В UI Rancher по адресу <https://localhost:8443> можно войти как
`admin` / `local-dev-only-change-me` (только для локальной разработки;
переопределяется через `RANCHER_BOOTSTRAP_PASSWORD`). Браузер предупредит о
самоподписанном сертификате — это ожидаемо.

Администратор портала по умолчанию — `admin@example.com` /
`change-me-admin`. Логин и пароль задаются через `ADMIN_EMAIL` и
`ADMIN_PASSWORD` и предназначены только для локального запуска.

Полный сброс:

```bash
docker compose down -v
```

У всех настроек есть значения по умолчанию. Что можно переопределить, описано
в [`.env.example`](.env.example).

## Адреса после запуска

| Что | Адрес |
| --- | --- |
| Портал | <http://localhost:8080> |
| Backend API (Swagger) | <http://localhost:8000/docs> |
| UI Rancher (для исследования и отладки) | <https://localhost:8443> |

## Аутентификация

В системе три вида пользователей:

| Роль | Как появляется | Права |
| --- | --- | --- |
| Анонимный | Не передаёт JWT | Создавать песочницы |
| `user` | Регистрация или вход | Создавать песочницы и удалять свои |
| `admin` | Единственный администратор из env | Создавать и удалять любые песочницы |

Регистрация и вход возвращают пару JWT-токенов:

```bash
curl -s -X POST http://localhost:8000/api/v1/auth/signup \
  -H 'Content-Type: application/json' \
  -d '{"email":"user@example.com","password":"StrongPassword123","name":"John"}'

curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"user@example.com","password":"StrongPassword123"}'
```

Ответ:

```json
{
  "user": {"id": "...", "email": "user@example.com", "name": "John", "role": "user"},
  "accessToken": "eyJhbGciOi...",
  "refreshToken": "eyJhbGciOi..."
}
```

Access-токен передаётся в защищённые эндпоинты:

```http
Authorization: Bearer <accessToken>
```

Пароли пользователей хранятся в PostgreSQL в виде Argon2-хеша. Администратор
не хранится в БД: его учётные данные задаются переменными `ADMIN_EMAIL`,
`ADMIN_PASSWORD` и `ADMIN_NAME`. Значения по умолчанию предназначены только
для локальной разработки. Refresh-токен возвращается, но эндпоинта его
обновления пока нет.

Подробности — в [`backend/README.md`](backend/README.md) и
[ADR 0003](docs/decisions/0003-auth-and-users.md).

## Использование песочницы

После создания песочницы портал отдаёт:

- `id` — идентификатор песочницы;
- `namespace` — namespace в кластере `local`;
- `status` — состояние (`ready`, `failed`, ...);
- `endpoint` — адрес Kubernetes API для kubeconfig;
- `token` — токен пользователя песочницы (показывается один раз);
- `kubeconfig` — готовый kubeconfig для скачивания;
- `created_at` — время создания.

Дальше пользователь работает обычным `kubectl`, не имея доступа к другим
namespace и к ресурсам кластера.

## Что такое песочница

Создавать полноценный отдельный Kubernetes-кластер на каждый запрос в обычном
Docker непрактично. Поэтому в MVP песочница — это:

- **проект Rancher** во встроенном кластере `local`;
- **namespace** внутри этого проекта;
- **отдельный пользователь Rancher** с правами только на этот проект;
- **kubeconfig** этого пользователя, который выдаёт портал.

В kubeconfig есть и endpoint, и токен, поэтому пользователь может сразу начать
работать с песочницей через `kubectl`. Точную последовательность вызовов API
команда исследует сама; текущие заметки — в
[`docs/rancher-api.md`](docs/rancher-api.md).

Изоляция в MVP — на уровне namespace и RBAC, а не отдельной виртуальной
машины: все песочницы живут в общем кластере `local`. Это осознанный
компромисс, зафиксированный в
[ADR 0001](docs/decisions/0001-sandbox-model.md).

## Архитектура

| Сервис | Назначение | Порт на хосте |
| --- | --- | --- |
| `portal` | nginx: раздаёт собранный фронтенд и проксирует `/api` в бэкенд | 8080 |
| `backend` | API портала; единственный компонент, который обращается к Rancher | 8000 |
| `postgres` | PostgreSQL: пользователи портала и хеши паролей | не публикуется |
| `rancher` | Rancher со встроенным кластером `local`; данные в именованном volume | 8443 |
| `rancher-init` | Одноразовый контейнер: ждёт Rancher, выполняет первичную настройку, выпускает API-токен для бэкенда | — |

```mermaid
flowchart LR
    U[Браузер] -->|http://localhost:8080| P[portal<br/>nginx + фронтенд]
    P -->|/api| B[backend]
    B -->|SQL| DB[(postgres)]
    B -->|Rancher API| R[rancher<br/>кластер local]
    I[rancher-init] -->|первичная настройка| R
    I -->|API-токен через общий volume| B
    K[kubectl пользователя] -->|kubeconfig через https://localhost:8443| R
```

```mermaid
sequenceDiagram
    actor User as Пользователь
    participant FE as portal
    participant BE as backend
    participant R as Rancher API

    User->>FE: Нажимает «Create sandbox»
    FE->>BE: POST /api/sandboxes
    BE->>R: Создать проект и namespace
    BE->>R: Создать пользователя и выдать доступ к проекту
    BE->>R: Получить kubeconfig пользователя
    R-->>BE: kubeconfig
    BE-->>FE: Endpoint, токен, kubeconfig
    FE-->>User: Данные для подключения
```

## MVP

1. **Исследование Rancher API**: какие вызовы нужны, чтобы создать песочницу и
   выдать к ней доступ.
2. **Автоматический запуск**: `docker compose up --build` поднимает всё,
   включая первичную настройку Rancher.
3. **Создание песочницы в бэкенде**: проект, namespace, пользователь, права,
   kubeconfig.
4. **Пользователи и права**: регистрация, JWT, роли аноним/пользователь/админ,
   удаление только своих или любых песочниц.
5. **Фронтенд**: страница с кнопкой «Create sandbox».
6. **Выдача результата**: endpoint, токен и kubeconfig для скачивания.

### Вне рамок MVP

- сложный интерфейс;
- удаление по TTL, квоты, дополнительные модули.

### Возможные следующие шаги

- квоты ресурсов на проект песочницы;
- удаление песочниц и автоматическая очистка по сроку жизни;
- отдельный k3s-кластер в соседнем контейнере, импортированный в Rancher,
  чтобы отделить управление от пользовательских нагрузок;
- обновление access-токена по refresh-токену и отзыв токенов.

## Документация

- [`docs/rancher-api.md`](docs/rancher-api.md) — исследование Rancher API: все
  используемые вызовы, форматы запросов и ответов, подводные камни, выводы о
  минимальных привилегиях.
- [`docs/decisions/0001-sandbox-model.md`](docs/decisions/0001-sandbox-model.md)
  — что такое песочница и какую роль получает её пользователь.
- [`docs/decisions/0002-bootstrap-and-tls.md`](docs/decisions/0002-bootstrap-and-tls.md)
  — автоматическая настройка Rancher, работа с токеном и доверие TLS.
- [`docs/case.md`](docs/case.md) — карточка кейса для студентов.
- [`docs/bpmn/README.md`](docs/bpmn/README.md) — BPMN-диаграммы
  бизнес-процессов создания и удаления песочниц с ролями пользователей.
- [`docs/sequence/README.md`](docs/sequence/README.md) — sequence-диаграммы
  обращений между сервисами: запуск, аутентификация, создание и удаление.
- [`AGENTS.md`](AGENTS.md) — правила архитектуры и соглашения для участников.

## Тесты

```bash
docker compose --profile test run --rm --build backend-tests    # ruff + pytest
docker compose --profile test run --rm --build frontend-tests   # eslint + prettier + tsc + vitest
```

Тесты бэкенда не требуют запущенных Rancher и PostgreSQL: используется
in-memory SQLite, а Rancher-сервис подменяется тестовым двойником. E2E
smoke-тест против работающего стека пока не реализован.

## Решение проблем

| Симптом | Что делать |
| --- | --- |
| `rancher` не становится healthy | Выделите Docker не меньше 6–8 ГБ ОЗУ; смотрите `docker compose logs rancher`. Привилегированные контейнеры должны быть разрешены. |
| `rancher-init` падает с «admin login failed» | Пароль администратора сменили в UI, а volume с токеном потерян. Выполните `docker compose down -v`. |
| Порт 8080 или 8443 занят | `PORTAL_PORT=9080 RANCHER_PORT=9443 docker compose up --build` (URL в kubeconfig следует за `RANCHER_PORT`). |
| Браузер ругается на сертификат Rancher | Самоподписанный сертификат; для локальной разработки это ожидаемо. Не отключайте проверку TLS в production-сценариях. |
| `kubectl` получает `Forbidden` на чужие namespace | Так и должно быть: доступ песочницы ограничен её проектом и namespace. |

## Структура репозитория

```text
.
├── backend/              # FastAPI: API, auth, клиент Rancher, тесты
├── frontend/             # Nuxt: интерфейс портала (пока с demo-хранилищем)
├── rancher_init/         # одноразовая настройка Rancher и выпуск токена
├── docs/                 # исследование, ADR и карточка кейса
├── docker-compose.yaml   # Rancher, PostgreSQL, backend, frontend, тестовые профили
└── .env.example          # значения по умолчанию и переопределения
```

## Текущее состояние

| Компонент | Статус |
| --- | --- |
| `docker-compose.yaml` с Rancher и PostgreSQL | ✅ есть |
| Бэкенд FastAPI: песочницы | ✅ создание и удаление |
| Регистрация, вход, JWT и роли | ✅ есть |
| Пользователи в PostgreSQL | ✅ есть |
| `rancher-init` | ✅ есть |
| Фронтенд | 🚧 есть UI, но работает с demo-хранилищем |
| Интеграция фронтенда с бэкендом | ⏳ не реализована |
| `portal` (nginx) | ⏳ не реализован |
| Профиль `test` | ✅ backend и frontend; e2e — ⏳ |
| Документация | ✅ этот README, `docs/`, `AGENTS.md` |

## Лицензия

Проект распространяется по лицензии Apache 2.0 — см. [`LICENSE`](LICENSE).
