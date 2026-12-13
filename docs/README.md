# Документация

Индекс документов проекта «Портал запроса Kubernetes-песочниц».

| Документ | О чём |
| --- | --- |
| [`rancher-api.md`](rancher-api.md) | Исследование Rancher API: логин, токены, создание проекта/namespace/пользователя, RBAC, kubeconfig, подводные камни |
| [`decisions/0001-sandbox-model.md`](decisions/0001-sandbox-model.md) | ADR: что такое песочница и почему выбран проект + namespace + пользователь |
| [`decisions/0002-bootstrap-and-tls.md`](decisions/0002-bootstrap-and-tls.md) | ADR: автоматическая настройка Rancher, выпуск токена и доверие TLS |
| [`decisions/0003-auth-and-users.md`](decisions/0003-auth-and-users.md) | ADR: пользователи в PostgreSQL, JWT, роли и права на песочницы |
| [`case.md`](case.md) | Карточка учебного кейса: цель, ограничения, план на 6 недель, критерии оценки |
| [`bpmn/user-sandbox-lifecycle.puml`](bpmn/user-sandbox-lifecycle.puml) | Создание песочницы и получение данных для подключения |
| [`bpmn/sandbox-deletion.puml`](bpmn/sandbox-deletion.puml) | Удаление песочницы: вход, подтверждение и проверка прав |
| [`bpmn/README.md`](bpmn/README.md) | Роли, матрица прав и рендеринг PlantUML-диаграмм |
| [`sequence/stack-bootstrap.puml`](sequence/stack-bootstrap.puml) | Запуск Rancher, выпуск API-токена и старт backend |
| [`sequence/authentication.puml`](sequence/authentication.puml) | Регистрация, вход и проверка access-токена |
| [`sequence/sandbox-creation.puml`](sequence/sandbox-creation.puml) | Создание песочницы, выдача kubeconfig и работа через `kubectl` |
| [`sequence/sandbox-deletion.puml`](sequence/sandbox-deletion.puml) | Проверка прав и удаление ресурсов песочницы |
| [`sequence/README.md`](sequence/README.md) | Пояснения к sequence-диаграммам и рендеринг |

См. также:

- [`../README.md`](../README.md) — обзор проекта, быстрый старт и архитектура;
- [`../AGENTS.md`](../AGENTS.md) — правила архитектуры и соглашения для
  участников;
- [`../backend/README.md`](../backend/README.md) — устройство бэкенда.

## Как поддерживать документацию

- Описывайте **фактические** вызовы API и ответы, а не предположения.
- Непроверенные места помечайте ⚠️ и заводите открытый вопрос.
- Принятые архитектурные решения фиксируйте отдельными ADR в
  `decisions/NNNN-краткое-название.md`.
- При изменении контракта API или состава сервисов обновляйте README и эту
  страницу.
