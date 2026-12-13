# Документация

Индекс документов проекта «Портал запроса Kubernetes-песочниц».

| Документ | О чём |
| --- | --- |
| [`rancher-api.md`](rancher-api.md) | Исследование Rancher API: логин, токены, создание проекта/namespace/пользователя, RBAC, kubeconfig, подводные камни |
| [`decisions/0001-sandbox-model.md`](decisions/0001-sandbox-model.md) | ADR: что такое песочница и почему выбран проект + namespace + пользователь |
| [`decisions/0002-bootstrap-and-tls.md`](decisions/0002-bootstrap-and-tls.md) | ADR: автоматическая настройка Rancher, выпуск токена и доверие TLS |
| [`decisions/0003-auth-and-users.md`](decisions/0003-auth-and-users.md) | ADR: пользователи в PostgreSQL, JWT, роли и права на песочницы |
| [`case.md`](case.md) | Карточка учебного кейса: цель, ограничения, план на 6 недель, критерии оценки |
| [`bpmn/user-sandbox-lifecycle.bpmn`](bpmn/user-sandbox-lifecycle.bpmn) | Получение песочницы: создание, исправление данных и повторная попытка |
| [`bpmn/sandbox-deletion.bpmn`](bpmn/sandbox-deletion.bpmn) | Удаление песочницы: подтверждение, ошибка и повторная попытка |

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
