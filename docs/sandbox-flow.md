# Поток создания Kubernetes-песочницы

> Целевая схема MVP. Эндпоинты пока не реализованы. Тела и ответы Rancher
> нужно проверить на выбранной версии через `/v3/schema` и тестовый стенд.

## Общая цепочка

```text
Пользователь → Frontend → POST /api/v1/sandboxes → Backend
→ Rancher: project → namespace → user → project-member
→ login пользователя → generateKubeconfig → Backend → Frontend
→ скачивание kubeconfig → kubectl пользователя
```

## 1. Frontend: нажатие Create Sandbox

Текущий `frontend/app/app.vue` — Nuxt-заготовка. Целевой компонент должен:

- проверить имя песочницы;
- отключить кнопку на время запроса;
- не принимать от пользователя cluster ID, namespace, Rancher-токены или
  пароли.

Пример данных формы:

```json
{"display_name": "Моя песочница"}
```

## 2. Frontend → Backend

```http
POST /api/v1/sandboxes
Content-Type: application/json
Accept: application/json
Idempotency-Key: <уникальный ключ>
```

Префикс `/api/v1` уже используется в `backend/src/main.py`; сам endpoint пока
не существует.

```json
{"display_name": "Моя песочница"}
```

Для MVP backend может работать синхронно и вернуть `201 Created`:

```json
{
  "id": "sb_01JAZ3QW6F1Y7M8N9P0R2S3T4U",
  "name": "Моя песочница",
  "status": "ready",
  "cluster_id": "local",
  "namespace": "sandbox-sb01",
  "endpoint": "https://localhost:8443/k8s/clusters/local",
  "kubeconfig": "apiVersion: v1\nkind: Config\n...",
  "created_at": "2026-11-23T12:00:00Z"
}
```

В production-варианте запрос может вернуть `202 Accepted` со статусом
`provisioning`, а frontend будет опрашивать `GET /api/v1/sandboxes/{id}`.

## 3. Backend: обработка запроса

Предлагаемая цепочка модулей:

```text
api/endpoints/sandboxes.py
  → services/sandbox_service.py
  → clients/rancher.py
  → optional clients/kubernetes.py
```

Handler валидирует запрос и вызывает сервис. Сервис генерирует ID, DNS-имя
`sandbox-sb01`, timestamp и выбирает разрешённый кластер `local`.

В текущем проекте нет portal authentication, поэтому владелец запроса пока
не определяется. Это только локальный/demo-сценарий.

## 4. Backend → Rancher: проверка готовности

```http
GET /ping
GET /v3
GET /v3/clusters/local
Authorization: Bearer <backend-rancher-token>
```

Пример результатов:

```text
pong
```

```json
{"id": "local", "state": "active"}
```

Если Rancher или кластер не готовы, backend возвращает `503` или повторяет
запрос с ограниченным числом попыток.

## 5. Создание Rancher project

```http
POST /v3/projects
Authorization: Bearer <backend-rancher-token>
Content-Type: application/json
```

```json
{
  "type": "project",
  "name": "sandbox-sb01",
  "clusterId": "local",
  "description": "Bees-In-Kube sandbox sb01",
  "labels": {
    "bees-in-kube/sandbox-id": "sb01",
    "bees-in-kube/created-at": "2026-11-23T12:00:00Z"
  }
}
```

Пример ответа:

```json
{
  "id": "local:p-abc12",
  "name": "sandbox-sb01",
  "clusterId": "local",
  "state": "active"
}
```

Backend сохраняет `project.id`. Точные обязательные поля нужно проверить.

## 6. Создание namespace в project

Основной предполагаемый путь:

```http
POST /v3/clusters/local/namespaces
Authorization: Bearer <backend-rancher-token>
Content-Type: application/json
```

```json
{
  "type": "namespace",
  "name": "sandbox-sb01",
  "clusterId": "local",
  "projectId": "local:p-abc12",
  "labels": {"bees-in-kube/sandbox-id": "sb01"}
}
```

```json
{
  "id": "local://sandbox-sb01",
  "name": "sandbox-sb01",
  "projectId": "local:p-abc12",
  "state": "active"
}
```

⚠️ Нужно проверить этот endpoint и `projectId` на конкретной версии Rancher.
Возможен другой project-scoped endpoint. До следующего шага namespace должен
перейти в готовое состояние.

## 7. Создание пользователя песочницы

```http
POST /v3/users
Authorization: Bearer <backend-rancher-token>
Content-Type: application/json
```

```json
{
  "type": "user",
  "username": "sandbox-sb01",
  "password": "<криптографически случайный пароль>",
  "mustChangePassword": false,
  "enabled": true
}
```

```json
{"id": "u-abc12", "username": "sandbox-sb01", "enabled": true}
```

Пароль используется только для следующего login-запроса. Его нельзя логировать
или сохранять в базе.

## 8. Выдача project-member

```http
POST /v3/projectRoleTemplateBindings
Authorization: Bearer <backend-rancher-token>
Content-Type: application/json
```

```json
{
  "type": "projectRoleTemplateBinding",
  "projectId": "local:p-abc12",
  "userId": "u-abc12",
  "roleTemplateId": "project-member"
}
```

```json
{
  "id": "local:p-abc12:prtb-xyz",
  "projectId": "local:p-abc12",
  "userId": "u-abc12",
  "roleTemplateId": "project-member"
}
```

⚠️ На некоторых версиях Rancher может требоваться `userPrincipalId` вместо
`userId`. Нельзя выдавать `cluster-member` или `cluster-owner` без проверки.

## 9. Login пользователем песочницы

```http
POST /v3-public/localProviders/local?action=login
Content-Type: application/json
```

```json
{
  "username": "sandbox-sb01",
  "password": "<временный пароль>",
  "responseType": "json"
}
```

```json
{"token": "token-user-session-..."}
```

Токен хранится только в памяти backend и используется для генерации
kubeconfig от имени пользователя.

## 10. Получение kubeconfig

```http
POST /v3/clusters/local?action=generateKubeconfig
Authorization: Bearer <sandbox-user-session-token>
Content-Type: application/json
```

Предполагаемый ответ:

```json
{"config": "apiVersion: v1\nkind: Config\n..."}
```

Backend проверяет, что конфигурация содержит пользовательский, а не admin-токен,
и заменяет внутренний адрес Rancher на адрес, доступный с хоста:

```yaml
clusters:
  - name: local
    cluster:
      server: https://localhost:8443/k8s/clusters/local
users:
  - name: sandbox-sb01
    user:
      token: kubeconfig-u-xxxxx
contexts:
  - name: sandbox-sb01
    context:
      cluster: local
      user: sandbox-sb01
      namespace: sandbox-sb01
```

Порт должен браться из `RANCHER_PORT`, а не быть жёстко зашитым `8443`.

## 11. Backend → Frontend

Backend отдаёт только публичные данные и одноразовый kubeconfig:

```json
{
  "id": "sb_01JAZ3QW6F1Y7M8N9P0R2S3T4U",
  "status": "ready",
  "namespace": "sandbox-sb01",
  "endpoint": "https://localhost:8443/k8s/clusters/local",
  "kubeconfig": "<YAML пользователя sandbox>"
}
```

Frontend показывает статус и namespace, затем скачивает файл
`sandbox-sb01.kubeconfig.yaml`. Kubeconfig не следует сохранять в localStorage
или отправлять обратно на backend.

При ошибке:

```json
{
  "status": "failed",
  "error": {
    "code": "RANCHER_UNAVAILABLE",
    "message": "Песочницу временно невозможно создать.",
    "retryable": true
  }
}
```

## Что создаётся в MVP

Создаются:

- Rancher project;
- Kubernetes namespace;
- Rancher user;
- `project-member` binding;
- kubeconfig пользователя.

Не создаются автоматически:

- Deployment, Service, Ingress;
- PVC, ConfigMap, application Secret.

Пользователь создаёт workload-ресурсы сам через `kubectl`. `ResourceQuota`,
`LimitRange` и `NetworkPolicy` можно добавить отдельными Kubernetes API
операциями после проверки прав backend и поддержки CNI.

## Проверка результата

```bash
export KUBECONFIG=./sandbox-sb01.kubeconfig.yaml
kubectl -n sandbox-sb01 create deployment web --image=nginx
kubectl -n sandbox-sb01 get pods
kubectl get namespaces                 # ожидается Forbidden
kubectl -n another-sandbox get pods    # ожидается Forbidden
```

Связанные файлы: `backend/src/main.py`, `frontend/app/app.vue`,
`docker-compose.yaml`, `docs/rancher-api.md`,
`docs/decisions/0001-sandbox-model.md` и
[официальная документация Rancher API](https://ranchermanager.docs.rancher.com/api/api-reference).
