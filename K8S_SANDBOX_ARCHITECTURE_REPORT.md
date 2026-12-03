# Kubernetes Sandbox Architecture Report

**Project:** `bees-in-kube`  
**Analysis date:** 2026-11-23  
**Scope:** architecture and implementation blueprint only; no feature was implemented and no Kubernetes/Rancher resource was created.

## 1. Executive Summary

`bees-in-kube` is an early-stage educational MVP for a portal that gives a
developer a restricted Kubernetes environment.  The repository's accepted
MVP model is not a new Kubernetes cluster per request.  It is a logical
sandbox on Rancher's embedded `local` cluster:

1. one Rancher project;
2. one Kubernetes namespace associated with that project;
3. one local Rancher user;
4. one `project-member` project binding; and
5. one kubeconfig generated for that user.

The user then uses `kubectl` to create workloads in the namespace.  The portal
does **not** need to create a Deployment, Service, Ingress, PVC, or application
Secret merely to create a sandbox.  Those are workload-level operations and
should be a later, explicitly specified product feature.

The recommended architecture is:

- browser → `portal` (nginx/static frontend and `/api` reverse proxy) →
  `backend` (FastAPI);
- backend → Rancher v3 API for Rancher-managed objects and kubeconfig
  generation;
- backend → Kubernetes API through Rancher's authorized cluster proxy for
  native namespace policies such as `ResourceQuota`, `LimitRange`, and
  `NetworkPolicy`, if those controls are enabled;
- browser never communicates directly with Rancher;
- no database or queue in the current local-only MVP, with Rancher labels and
  deterministic names as the source of truth;
- a durable database and worker/controller are recommended before offering
  authenticated, long-lived, multi-tenant lifecycle management.

The current code cannot execute this flow yet.  `backend/src/main.py` exposes
only the example `/api/v1/test` route, `frontend/app/app.vue` renders
`NuxtWelcome`, and the current `docker-compose.yaml` defines only `rancher` and
`frontend`.  A Rancher client and health endpoints exist on the unmerged
`feature/rancher-client` branch, while a Rancher bootstrap prototype exists on
`rancher_init`/`origin/rancher_init`.  Both are reusable starting points, not
completed implementations.

### Important confidence labels

- **Existing:** directly observed in the checked-out tree or branch history.
- **Documented:** specified in project documentation but not implemented in
  the checked-out tree.
- **Proposed:** architecture recommended by this report.
- **⚠️ Validation required:** exact Rancher payload/response or behavior must be
  checked against the selected Rancher image's local `/v3` schema and a test
  instance before implementation.

The official references consulted are the [Rancher API reference][rancher-api],
[Rancher projects and namespaces guide][rancher-projects], and Kubernetes
documentation for [ResourceQuotas][k8s-quota], [NetworkPolicies][k8s-network],
[RBAC][k8s-rbac], [Pod Security Standards][k8s-pss], and
[Namespaces][k8s-namespaces].  Rancher v3 is an API with version-specific
resource schemas; the official reference does not make the repository's exact
v2.15.3 request bodies safe to assume without local validation.

## 2. Existing Project Architecture

### 2.1 Repository and branch state

The working branch is `task#7`, commit `c54d5f4`, tracking
`origin/task#7`.  The branch is not based on the current `main` tip.  The
following named refs were available locally and inspected: five local branches
(`main`, `task#7`, `rancher_init`, `feature/rancher-client`,
`chore/backend-docker`) and eight remote-tracking branches under `origin`.
`origin/HEAD` is only a symbolic pointer to `origin/main`.

| Ref | Observed purpose and relevance |
| --- | --- |
| `main`, `origin/main` | Current primary line; Rancher/bootstrap merge history, but current tree is still incomplete for the documented MVP |
| `task#7`, `origin/task#7` | Nuxt/frontend setup; checked-out branch; edits Compose to add a frontend only |
| `feature/rancher-client`, `origin/feature/rancher-client` | Adds `httpx` Rancher client, app state/lifecycle cleanup, settings, and health routes; no sandbox orchestration |
| `chore/backend-docker`, `origin/chore/backend-docker` | Adds `backend/Dockerfile` and backend Compose service; no Rancher token handoff or portal |
| `rancher_init` | Local Rancher bootstrap prototype; behind its remote counterpart |
| `origin/rancher_init` | Merged bootstrap prototype with `rancher_init/init.py`, Dockerfile, healthcheck, and token volume; requires security review |
| `origin/chore/documentation` | Historical documentation branch, subsequently represented in later history |
| `origin/feature/new_backend_project` | Historical FastAPI scaffold |
| `origin/fix/upgrade-rancher-2.15.3` | Historical Rancher image upgrade/documentation line |

The working tree also contains untracked `.github/workflows/ci.yml`,
`backend/tests/test_api.py`, `backend/tests/test_service.py`, and the previous
`SPRINT_PLAN.md`.  They are not part of the committed application baseline.

### 2.2 Frontend

Observed files:

- `frontend/package.json`: Nuxt `^4.6.4`, Vue `^3.5.45`, Vue Router `^5.4.0`.
- `frontend/app/app.vue`: only `NuxtRouteAnnouncer` and `NuxtWelcome`.
- `frontend/nuxt.config.ts`: minimal config with devtools enabled.
- `frontend/Dockefile`: Node 22 Alpine, `npm install`, and a development
  server on port 3000.  The filename is intentionally observed as `Dockefile`,
  so Compose currently references that spelling.
- no frontend API client, composables, stores, auth integration, route guard,
  UI state model, test runner, ESLint, or Prettier configuration exists in the
  committed tree.

The frontend therefore has no existing UI pattern to extend.  The first
product component should be a simple request/result state machine, not a new
client-side architecture.

### 2.3 Backend

Observed files and functions:

- `backend/src/main.py:create_app()` creates FastAPI, loads
  `infra.settings.Settings`, installs a lifespan that only prints startup and
  shutdown messages, and mounts `api_router` under `/api/v1`.
- `backend/src/api/router.py` registers only `api.test_handler.router`.
- `backend/src/api/test_handler.py` defines `GET /test` and its temporary
  `TestResponse` schema.
- `backend/src/services/test_service.py` contains the temporary,
  framework-independent `TestService`.
- `backend/src/infra/settings.py` contains only `APP_TITLE` and `APP_ENV`.
- `backend/src/infra/config.py` is empty.
- `backend/pyproject.toml` targets Python 3.12+, FastAPI, pydantic-settings,
  and Ruff; there is no database driver, migration tool, Kubernetes client, or
  Rancher client on the checked-out branch.

The current backend has no controllers in the domain sense, repositories,
authentication middleware, authorization dependency, database session,
background worker, event bus, or Kubernetes integration.

The `feature/rancher-client` branch is useful but incomplete.  It introduces
`clients/rancher.py:RancherClient`, `api/deps.py:get_rancher_client`, health
routes, `httpx`, and `core/settings.py` settings for Rancher URL/token/TLS and
timeout.  It also renames `infra` to `core`, which conflicts with the current
`AGENTS.md` examples and must be decided before selectively porting the work.

### 2.4 Infrastructure and deployment

The committed `docker-compose.yaml` currently contains:

- `rancher`, image `rancher/rancher:v2.15.3`, privileged, host port `8443:443`,
  and `rancher-data` mounted at `/var/lib/rancher`;
- `frontend`, built from `frontend/Dockefile`, exposed on host port 3000.

There is no `backend`, `portal`, `rancher-init`, shared token volume, health
dependency, test profile, or public portal port in the checked-out Compose
file.  The root `.env.example` describes `PORTAL_PORT=8080` and
`RANCHER_PORT=8443`, but says `RANCHER_VERSION=v2.9.3` while Compose hard-codes
v2.15.3.  This version drift must be resolved before API payloads are frozen.

### 2.5 Documentation versus implementation

The following documents define the intended product, not completed behavior:

- `docs/decisions/0001-sandbox-model.md`: project + namespace + user + project
  member + kubeconfig; no database for MVP; Rancher labels as state.
- `docs/decisions/0002-bootstrap-and-tls.md`: `rancher-init`, token file,
  `service_completed_successfully`, and local self-signed TLS strategy.
- `docs/rancher-api.md`: proposed Rancher call sequence with several ⚠️ items.
- `docs/case.md`: target deliverables, API, test profile, and demo.
- `AGENTS.md`: backend-only Rancher access, no admin secrets to frontend,
  namespace-scoped users, Docker-only development, and no external DB/queue in
  the MVP.

### 2.6 Authentication and authorization reality

There is currently no portal authentication.  A caller cannot be mapped to an
existing application user because no user model or identity provider exists.
The Rancher sandbox user is a Kubernetes/Rancher identity, not a portal user.
This means the MVP can demonstrate isolation of the issued kubeconfig, but
cannot safely enforce "only the creator can read/delete this sandbox".  A
production lifecycle API must add portal authentication before accepting
`user_id` or ownership claims from a browser.

## 3. Recommended Sandbox Architecture

### 3.1 Definition

For this project, a sandbox should mean:

```text
Sandbox
├── internal sandbox ID
├── Rancher project: local:p-xxxxx
├── Kubernetes namespace: sandbox-<id>
├── local Rancher user: sandbox-<id>
├── project-member binding for that user
├── optional namespace guardrails (quota, limits, network policy, PSS labels)
└── user kubeconfig generated by Rancher
```

The backend creates the control boundary.  The sandbox user creates and manages
their own application workloads through the kubeconfig.  The backend should
not accept arbitrary Kubernetes manifests from an unauthenticated browser.

### 3.2 Alternatives

| Approach | Isolation | Cost/complexity | Fit here |
| --- | --- | --- | --- |
| Namespace only | Namespaced RBAC and resource boundaries; weak if cluster roles or host escape controls are wrong | Low | Insufficient alone for the documented kubeconfig/Rancher user model |
| One namespace per user/project | Better ownership model, but users can share resources and lifecycle | Low–medium | Possible, but less clean for one-click disposable sandboxes |
| Rancher project + namespace + user | Project membership maps to namespace access; separate kubeconfig; easy labels and cleanup | Medium | **Recommended MVP** |
| Dedicated Kubernetes cluster per sandbox | Stronger control-plane boundary, but still needs node/runtime isolation | Very high; slow and resource-heavy | Conflicts with Docker-only 6–8 GB MVP |
| Virtual cluster or nested cluster | Stronger API isolation, operationally complex and adds controllers/storage | High | Future option only after product requirements justify it |
| VM/microVM per sandbox | Strongest practical boundary | Very high; not supported by current stack | Not an MVP option |

### 3.3 Isolation guarantee

The recommended model provides **logical namespace/project isolation**, not a
VM boundary.  It can enforce that the sandbox user cannot list namespaces or
access another namespace if the Rancher binding and Kubernetes RBAC are
correct.  It does not protect against:

- a privileged pod or hostPath escape;
- a vulnerable kernel/container runtime;
- node-level compromise;
- a misconfigured CNI or NetworkPolicy provider;
- cluster-wide resources visible through an accidentally broad role;
- resource exhaustion without quotas and limit ranges.

For an educational local MVP, this is a conscious trade-off.  It must not be
described as hostile multi-tenant isolation.

### 3.4 Recommended boundary components

1. **Portal:** nginx serves a built Nuxt app and proxies `/api` to backend.
2. **Backend API:** the only component allowed to call Rancher and the
   provisioning Kubernetes API.
3. **Sandbox service:** pure business orchestration and state transitions.
4. **Rancher adapter:** version-specific v3 client for projects, users,
   bindings, and kubeconfig.
5. **Kubernetes adapter:** optional dynamic client through Rancher's cluster
   proxy for native resources.
6. **Rancher-init:** one-time startup bootstrap; it is not a request-time
   provisioner.
7. **Rancher:** management API and embedded `local` downstream cluster.
8. **State store:** Rancher labels for MVP; relational database for durable
   lifecycle management.

## 4. Architecture Decisions and Alternatives

### AD-01 — Shared `local` cluster, one Rancher project and namespace per sandbox

Adopt the model in ADR 0001.  It meets the demo objective without starting a
control plane for each click.  Use a project because Rancher project membership
is the intended access boundary, but verify the exact role behavior with
`kubectl auth can-i` before calling it secure.

### AD-02 — No workload provisioning in sandbox creation

The current product context says the user receives kubeconfig and then creates
their own deployment.  Therefore creation must not invent an application
image, service port, ingress host, or storage requirement.  Workload APIs are
future scope and need their own manifest/security contract.

### AD-03 — Synchronous MVP, durable asynchronous evolution

There is no database, queue, or worker in the current project, and the MVP
does not need to create a pod.  A bounded synchronous request can create the
Rancher control objects and return a ready kubeconfig.  If the sequence exceeds
the request timeout, return a safe failure rather than claiming durable
provisioning that cannot survive a backend restart.

For a real multi-tenant system, `POST` should create a database record and
return `202 Accepted`; a durable worker/controller performs the sequence and
the frontend polls `GET /api/v1/sandboxes/{id}`.  FastAPI in-process
`BackgroundTasks` is not a durable queue and should not be the production
solution.

### AD-04 — Rancher v3 for Rancher objects; Kubernetes API for native policies

Rancher v3 is appropriate for Rancher projects, users, role bindings, and
kubeconfig generation.  `ResourceQuota`, `LimitRange`, `NetworkPolicy`,
ServiceAccount, Deployment, Service, PVC, and Ingress are Kubernetes API
resources.  They should be created through a Kubernetes client using the
Rancher authorized cluster proxy or a separately scoped provisioning identity,
not by guessing Rancher v3 endpoints for arbitrary Kubernetes objects.

### AD-05 — MVP labels, future database

The repository explicitly rejects a database for the MVP.  Store stable
labels on project and namespace, for example:

```text
bees-in-kube/sandbox-id: sb_01J...
bees-in-kube/owner: portal-owner-id-or-unknown
bees-in-kube/created-at: 2026-11-23T12:00:00Z
bees-in-kube/schema-version: v1
```

For lifecycle operations, orphan reconciliation, ownership queries, and
auditing, add a relational database later.  Do not introduce one solely to
duplicate Rancher state in the current teaching MVP.

## 5. Rancher Integration

### 5.1 Version and compatibility assumptions

The current Compose image is `rancher/rancher:v2.15.3`, while the repository's
API notes describe Rancher `v2.9.3`.  The implementation must choose one pinned
version and validate all payloads against that version.  The Rancher API
reference is the authoritative general reference, but the local instance's
`GET https://rancher/v3` and `GET https://rancher/v3/schema` responses are the
source of truth for enabled resources and exact fields.

The paths below are the paths documented by the repository and commonly used
by Rancher 2.x.  A path marked ⚠️ must be validated in the selected image; this
report intentionally does not convert an unverified research note into a fact.

### 5.2 Common request conventions

For authenticated management calls:

```http
Authorization: Bearer <server-side-rancher-token>
Accept: application/json
Content-Type: application/json
```

For the public local-auth login endpoint, use `Content-Type` and JSON body but
no pre-existing bearer token.  TLS verification may be disabled only for the
local self-signed Docker setup; production must use a trusted CA.  Neither
Rancher admin credentials nor the backend bearer token may enter a browser
request or API response.

### 5.3 Required Rancher operations

#### R-01 — Wait for Rancher

| Property | Design |
| --- | --- |
| Method/path | `GET /ping`; then `GET /v3` or `GET /v3/schema` |
| Headers/auth | `Accept`; no auth for `/ping`; auth behavior for `/v3` should be checked |
| Body | None |
| Response | `/ping` is expected to return `pong`; `/v3`/schema returns Rancher API metadata |
| Errors | connection refused/timeout, 401/403, 5xx |
| Timing | Synchronous readiness polling during `rancher-init` and backend health checks |

The backend must also verify that cluster `local` is active before creating
resources.  The exact cluster-state response field is version-dependent and
must be read from the selected API schema.

#### R-02 — Login as local admin during bootstrap

| Property | Design |
| --- | --- |
| Method/path | `POST /v3-public/localProviders/local?action=login` |
| Headers/auth | `Content-Type: application/json`; no bearer token |
| Body | `{"username":"admin","password":"<bootstrap-password>","responseType":"json"}` |
| Response | Example shape from repository research: `{"token":"token-..."}`; validate fields |
| Extract | temporary login token used only by init |
| Errors | 401/422 invalid credentials, 429 throttling, 5xx/not ready |
| Timing | Synchronous, bootstrap only |

This token is not the user kubeconfig token and must not be persisted in logs.

#### R-03 — Create backend management token

| Property | Design |
| --- | --- |
| Method/path | `POST /v3/tokens` |
| Headers/auth | `Authorization: Bearer <admin-login-token>` plus JSON headers |
| Body | Repository proposal: `{"type":"token","description":"bees-in-kube backend","ttl":0}` |
| Response | Expected token resource with a secret `token` field; exact schema/meaning of `ttl:0` is ⚠️ |
| Extract | secret token written to protected backend-only volume |
| Errors | 401/403 insufficient rights, 422 schema, 409 duplicate policy, 5xx |
| Timing | Synchronous bootstrap |

The `rancher_init` prototype must be reviewed before reuse: the report observed
fallback passwords and token-related logging concerns in that branch.  The
token file must have restrictive permissions and the backend must fail closed
if it is missing.

#### R-04 — Select target cluster

| Property | Design |
| --- | --- |
| Method/path | `GET /v3/clusters` with a filter, or `GET /v3/clusters/local` |
| Headers/auth | backend token and JSON accept header |
| Body | None; query syntax for filtering is version-specific |
| Response | Cluster resource; the project docs identify `id: "local"` and a state field |
| Extract | cluster ID `local`, active state, management endpoint metadata |
| Errors | 401/403, 404 if `local` is absent, 503 while provisioning |
| Timing | Synchronous before project creation; cache only for short request scope |

Never accept an arbitrary cluster ID from an unauthenticated browser.  A future
multi-cluster product needs an allow-listed server-side placement policy.

#### R-05 — Create Rancher project

| Property | Design |
| --- | --- |
| Method/path | `POST /v3/projects` |
| Headers/auth | backend bearer token and JSON headers |
| Body | Proposed shape from repository research; validate required fields: `type`, `name`, `clusterId`, `description`, `labels` |
| Example body | `{"type":"project","name":"sandbox-sb01","clusterId":"local","description":"Bees-In-Kube sandbox sb01","labels":{"bees-in-kube/sandbox-id":"sb01","bees-in-kube/created-at":"..."}}` |
| Response | Project resource; research expects an ID such as `local:p-xxxxx`, plus state/transition fields |
| Extract/persist | Rancher project ID, name, cluster ID, labels, state |
| Errors | 401/403, 409 name collision, 422 invalid cluster/labels, 5xx |
| Timing | Synchronous API call; project state may become active asynchronously |

The exact request schema and whether the project is immediately usable must be
validated against `/v3/schema` and a real test response.

#### R-06 — Create namespace associated with the project

| Property | Design |
| --- | --- |
| Method/path | Repository proposal: `POST /v3/clusters/local/namespaces` |
| Alternative | `POST /v3/projects/{project-id}/namespaces` is ⚠️ and must not be assumed |
| Headers/auth | backend bearer token and JSON headers |
| Body | Proposed: `{"type":"namespace","name":"sandbox-sb01","clusterId":"local","projectId":"local:p-xxxxx","labels":{"bees-in-kube/sandbox-id":"sb01"}}` |
| Response | Namespace resource; expected name, project ID, state/transitioning fields |
| Extract/persist | namespace name, project ID, state, creation metadata |
| Errors | 401/403, 404 project/cluster, 409 name collision, 422 payload, 5xx |
| Timing | Asynchronous readiness; poll the returned resource until active or timeout |

The project notes explicitly mark the endpoint and payload as requiring
validation.  This call must complete before project membership can be tested.

#### R-07 — Create sandbox Rancher user

| Property | Design |
| --- | --- |
| Method/path | `POST /v3/users` |
| Headers/auth | backend bearer token and JSON headers |
| Body | Proposed: `{"type":"user","username":"sandbox-sb01","password":"<random>","mustChangePassword":false,"enabled":true}` |
| Response | User resource with Rancher user ID; exact fields are version-dependent |
| Extract/persist | user ID and username only; never persist plaintext password |
| Errors | 401/403, 409 duplicate username, 422 password/payload, 5xx |
| Timing | Synchronous creation; user may need propagation before login |

Generate the password with a cryptographically secure generator.  It exists
only long enough to log in as the new user and must never be logged or returned.

#### R-08 — Bind the user to the project

| Property | Design |
| --- | --- |
| Method/path | `POST /v3/projectRoleTemplateBindings` |
| Headers/auth | backend bearer token and JSON headers |
| Body | Proposed: `{"type":"projectRoleTemplateBinding","projectId":"local:p-xxxxx","userId":"u-xxxxx","roleTemplateId":"project-member"}` |
| Alternative | Some versions may require `userPrincipalId: "local://u-xxxxx"`; ⚠️ |
| Response | Binding resource with ID, project/user/role references |
| Extract/persist | binding ID and role; no broader role |
| Errors | 401/403, 404 role/user/project, 409 duplicate binding, 422 payload, 5xx |
| Timing | Synchronous request, but authorization propagation may be asynchronous |

Do not substitute `project-owner`, `cluster-member`, or `cluster-owner` without
a separately reviewed security decision.

#### R-09 — Login as sandbox user

| Property | Design |
| --- | --- |
| Method/path | `POST /v3-public/localProviders/local?action=login` |
| Headers/auth | JSON content type; no bearer token |
| Body | `{"username":"sandbox-sb01","password":"<ephemeral-random-password>","responseType":"json"}` |
| Response | Login/session token; exact response schema must be validated |
| Extract | temporary sandbox login token, held only in memory |
| Errors | 401 if propagation/binding is incomplete, 422, 429, 5xx |
| Timing | Synchronous with bounded retry for eventual consistency |

#### R-10 — Generate user kubeconfig

| Property | Design |
| --- | --- |
| Method/path | `POST /v3/clusters/local?action=generateKubeconfig` |
| Headers/auth | `Authorization: Bearer <sandbox-user-session-token>` and JSON headers |
| Body | No body in repository research; validate request requirements |
| Response | Research expects `{"config":"<yaml>"}`; exact response and token identity are ⚠️ |
| Extract/transform | YAML config, replace internal `https://rancher:443` server with host-visible configured endpoint, set namespace context if safe |
| Errors | 401/403 binding insufficient, 404 cluster, 409 propagation, 5xx |
| Timing | Synchronous; kubeconfig is returned only after authorization works |

The backend must verify that the generated kubeconfig contains the sandbox
user's credential, not the admin token.  It must not parse or print the complete
kubeconfig in logs.

#### R-11 — Read/delete resources for lifecycle management

The repository has no verified lifecycle endpoints.  Likely resource paths are
`GET/DELETE /v3/projects/{id}`, `GET/DELETE
/v3/clusters/local/namespaces/{name}`, `GET/DELETE /v3/users/{id}`, and
`GET/DELETE /v3/projectRoleTemplateBindings/{id}`.  These paths and cascading
deletion behavior are **⚠️ validation required** against the selected image's
`/v3/schema` and live test instance.  Deletion order should normally be
bindings → user/token → namespace → project, with idempotent handling of 404.

### 5.4 Rancher versus Kubernetes API boundary

| Operation | Correct owner/API boundary |
| --- | --- |
| Rancher project | Rancher v3 |
| Rancher local user and project binding | Rancher v3 |
| Generate Rancher user kubeconfig | Rancher v3 |
| Kubernetes namespace association with Rancher project | Rancher v3 endpoint must be validated; direct Kubernetes namespace creation alone does not establish Rancher project membership |
| ResourceQuota, LimitRange, NetworkPolicy | Kubernetes API via Rancher authorized cluster proxy, or a separately verified Rancher project quota feature |
| Deployment, Service, PVC, Ingress, ConfigMap, Secret | Kubernetes API; not Rancher v3 project-management resources |
| Pod readiness/status | Kubernetes API; Rancher may provide an administrative view but is not required |

## 6. Complete Sandbox Creation Flow

The exact requested nine-step flow is described below.  It distinguishes the
current MVP's synchronous path from the future durable asynchronous path.

### Step 1 — User interaction

The future frontend component (proposed location:
`frontend/app/components/SandboxCreateForm.vue`) owns the action.  The current
`app/app.vue` has no such component.

For the MVP, the user supplies no arbitrary Kubernetes manifest.  Optional
input is a display name, validated as a short human-readable string.  The
backend, not the browser, generates the canonical ID and namespace.  A future
authenticated UI may show requested CPU/memory/storage, but those values must
be bounded against server-side policy.

Client validation:

- trim and length-limit display name;
- reject control characters and unsupported Unicode if used in labels;
- prevent a second submission while a request is pending;
- do not accept cluster ID, owner ID, Rancher token, password, namespace, or
  kubeconfig from the user.

Proposed frontend request model:

```json
{
  "display_name": "demo sandbox",
  "requested_profile": "basic"
}
```

`requested_profile` is optional and server allow-listed.  The current MVP can
omit the body entirely.

### Step 2 — Frontend → Backend

Proposed public endpoint:

```http
POST /api/v1/sandboxes
Content-Type: application/json
Accept: application/json
Idempotency-Key: 9e7b...
Authorization: Bearer <portal-user-token>   # future; absent in current MVP
```

Example request:

```json
{
  "display_name": "demo sandbox",
  "requested_profile": "basic"
}
```

The current backend prefix is `/api/v1`; the project README documents a
target `/api/sandboxes`.  This must be resolved once, then reflected in nginx,
OpenAPI, frontend code, tests, and documentation.  The recommended choice is
`/api/v1/sandboxes` because the existing FastAPI app already mounts `/api/v1`.

#### Synchronous MVP response

```http
201 Created
Location: /api/v1/sandboxes/sb_01J...
Content-Type: application/json
```

```json
{
  "id": "sb_01JAZ3QW6F1Y7M8N9P0R2S3T4U",
  "name": "demo sandbox",
  "status": "ready",
  "cluster_id": "local",
  "namespace": "sandbox-sb01",
  "endpoint": "https://localhost:8443/k8s/clusters/local",
  "kubeconfig": "apiVersion: v1\nkind: Config\n...",
  "created_at": "2026-11-23T12:00:00Z",
  "expires_at": null
}
```

The kubeconfig is sensitive.  If the product promise is one-time download,
the backend should return it only on creation and never include it in later
`GET` responses.  The frontend creates a Blob download and clears its in-memory
copy after the user downloads or leaves the page.

#### Durable asynchronous response

If a database and worker are introduced:

```http
202 Accepted
Location: /api/v1/sandboxes/sb_01J...
Content-Type: application/json
```

```json
{
  "id": "sb_01JAZ3QW6F1Y7M8N9P0R2S3T4U",
  "name": "demo sandbox",
  "status": "provisioning",
  "cluster_id": "local",
  "namespace": "sandbox-sb01",
  "created_at": "2026-11-23T12:00:00Z",
  "expires_at": "2026-11-24T12:00:00Z"
}
```

No kubeconfig is returned until a later authorized read/download operation.

### Step 3 — Backend request handling

Proposed layers:

```text
api/endpoints/sandboxes.py
  -> api/schemas/sandbox.py
  -> services/sandbox_service.py
  -> clients/rancher.py and clients/kubernetes.py
  -> optional repositories/sandbox_repository.py
```

The FastAPI handler should:

1. validate the Pydantic request;
2. extract a portal identity from an authentication dependency when auth exists;
3. reject anonymous lifecycle operations in a production profile;
4. use server-side policy for cluster, profile, quota, and expiration;
5. pass a typed command such as `CreateSandboxCommand(owner_id, display_name,
   profile, idempotency_key)` to the service;
6. map domain errors to HTTP status codes; and
7. never contain Rancher request construction or business orchestration.

In the current MVP there is no identity dependency.  The implementation must
explicitly label all sandboxes as anonymous/local-only rather than pretending
the request is associated with a secure user.

### Step 4 — Backend business logic

The service generates:

- an opaque internal sandbox ID, preferably UUID/ULID rather than a sequential
  integer;
- a DNS-1123 namespace/project/user suffix, for example `sb01abc2`;
- a display name after validation;
- server-owned labels and timestamps;
- a fixed cluster selection (`local`) for this MVP;
- a bounded resource profile, if quotas are enabled;
- an idempotency key mapping so retries return the existing operation.

The canonical name must not be derived solely from user input.  The service
should first reserve an operation in a future database, or use a deterministic
idempotency lookup by labels in the no-database MVP.  It then executes the
Rancher sequence in a known order and returns a domain result.

#### Persistence choice

- **Current MVP:** no database; write labels to the Rancher project and
  namespace, and treat the returned response as the only one-time kubeconfig
  delivery.  Listing/reconciliation queries Rancher by the project label.
- **Recommended managed system:** create `sandbox` in `provisioning` before
  external calls, persist each external ID and step, and update status on each
  transition.  This supports retries, ownership, cleanup, and restart recovery.

A queue is not required for the synchronous MVP.  A durable worker is required
once `202 Accepted`, long-running workloads, retries after backend restart, or
automatic expiry are promised.

### Step 5 — Backend → Rancher

The one-time sequence is:

1. health/readiness and target cluster selection;
2. create Rancher project;
3. wait for project readiness if needed;
4. create project-associated namespace;
5. create sandbox user;
6. create project-member binding;
7. wait for authorization propagation;
8. log in as sandbox user;
9. generate kubeconfig;
10. validate the generated config and rewrite its host endpoint;
11. optionally create native Kubernetes guardrails through the Kubernetes API;
12. mark the sandbox ready.

The backend stores IDs and non-secret metadata, never the ephemeral sandbox
password or admin token.  It may return the one-time kubeconfig under the
explicit MVP contract; it must not persist that secret in ordinary logs or a
database column.  A production system should use a secure secret delivery
mechanism or one-time encrypted storage.

### Step 6 — Kubernetes resource provisioning

There are two categories:

1. **Control boundary resources**, created before user access: namespace,
   project association, optional guardrails, and the Rancher user binding.
2. **Application resources**, created later by the sandbox user: Deployment,
   Service, PVC, Ingress, ConfigMap, Secret, and ServiceAccount as required by
   their application.

The default sandbox creation path should create only the first category.  See
section 9 for the exact resource matrix.

### Step 7 — Sandbox status monitoring

For the synchronous MVP, status is derived during the request and the API
returns either `ready` or a failure.  The frontend displays a bounded spinner;
there is no need for WebSockets or SSE.

For durable lifecycle management, use:

- a database status row and provisioning step;
- a worker that polls Kubernetes/Rancher with exponential backoff;
- Kubernetes watches for efficient pod/workload updates where a long-lived
  client is operationally justified;
- periodic reconciliation as the source of truth after missed events.

Do not use Rancher UI events as the only durable state source.  Watches can
disconnect and events can be missed; reconciliation must repair state.

Suggested states:

```text
provisioning -> ready
provisioning -> failed
ready -> stopping -> stopped
stopped -> starting -> ready
ready|stopped -> deleting -> deleted
deleting -> delete_failed -> deleting (retry)
```

`running` should mean an application workload is healthy only if the product
later provisions or tracks a workload.  For a namespace-only sandbox,
`ready` means control resources and access are ready.

### Step 8 — Backend → Frontend response

`GET /api/v1/sandboxes/{id}` should return metadata and current status, but not
the kubeconfig after one-time delivery:

```json
{
  "id": "sb_01JAZ3QW6F1Y7M8N9P0R2S3T4U",
  "name": "demo sandbox",
  "status": "ready",
  "cluster_id": "local",
  "namespace": "sandbox-sb01",
  "resource_profile": {"cpu_limit": "2", "memory_limit": "2Gi", "pods": 20},
  "created_at": "2026-11-23T12:00:00Z",
  "expires_at": null,
  "last_status_at": "2026-11-23T12:00:12Z",
  "error": null
}
```

Provisioning failure should be safe and actionable:

```json
{
  "id": "sb_01JAZ3QW6F1Y7M8N9P0R2S3T4U",
  "status": "failed",
  "error": {
    "code": "RANCHER_NOT_READY",
    "message": "The Kubernetes environment is temporarily unavailable.",
    "retryable": true
  }
}
```

Do not include Rancher response bodies, bearer tokens, passwords, SQL errors,
or stack traces in this payload.  Correlation IDs can be returned for support.

### Step 9 — Frontend updates

The frontend should:

- move from `idle` to `submitting` to `ready` or `error`;
- disable the button while a request is active;
- show a generic progress message, not internal Rancher steps or secrets;
- download kubeconfig once and display namespace/endpoint/status;
- for asynchronous mode, poll the `Location` resource with backoff until
  `ready`/`failed`, stopping after a timeout;
- offer retry only with the same idempotency key when the prior result is
  unknown;
- show a safe error and support correlation ID;
- never call `https://localhost:8443`, Rancher `/v3`, or Kubernetes directly.

## 7. Detailed Frontend-to-Backend-to-Rancher Communication

### 7.1 Proposed backend API surface

These are **proposed**, not existing endpoints.

| Method | Endpoint | Purpose | MVP behavior |
| --- | --- | --- | --- |
| `POST` | `/api/v1/sandboxes` | Create control boundary and optionally return one-time kubeconfig | Synchronous `201` recommended |
| `GET` | `/api/v1/sandboxes/{id}` | Metadata/status | Query Rancher labels in no-DB MVP; DB + reconcile later |
| `GET` | `/api/v1/sandboxes` | List caller-owned sandboxes | Requires portal auth/DB; defer for anonymous MVP |
| `POST` | `/api/v1/sandboxes/{id}/kubeconfig` | One-time or rotated credential delivery | Requires explicit secret policy; do not expose admin token |
| `POST` | `/api/v1/sandboxes/{id}/stop` | Stop app workloads, not namespace | Future; requires workload contract |
| `POST` | `/api/v1/sandboxes/{id}/start` | Resume app workloads | Future |
| `POST` | `/api/v1/sandboxes/{id}/restart` | Restart app workloads | Future |
| `DELETE` | `/api/v1/sandboxes/{id}` | Delete all sandbox resources | Future; cleanup must be idempotent |

The current `GET /api/v1/test` is a scaffold endpoint and should not be used
as a health or sandbox contract.

### 7.2 Request and response headers

Browser-to-portal requests use JSON and, when auth exists, a portal bearer or
session cookie.  Portal-to-backend requests carry the authenticated identity
according to the chosen auth design.  Backend-to-Rancher requests carry only
the server-side Rancher bearer token.  The backend should add a correlation ID
and timeout, but must redact all credential-bearing headers before logging.

### 7.3 Ownership data

The browser must never submit `owner_id`, `cluster_id`, `project_id`,
`namespace`, or `rancher_token` as trusted values.  `owner_id` comes from the
verified portal identity; cluster and resource profile come from server policy;
Rancher IDs come from Rancher responses; namespace comes from backend naming.

## 8. Data Flow and JSON Examples

### 8.1 Transformation table

| Stage | Sender | Receiver | Data sent | Data returned |
| --- | --- | --- | --- | --- |
| User intent | Browser | Nuxt component | Display name/profile; no credentials | Validated local form state |
| Create request | Frontend | Portal/backend | JSON body, auth context, idempotency key | 201 ready or 202 provisioning; safe metadata |
| HTTP command | API handler | Sandbox service | Typed command: owner, display name, policy, request ID | Domain `SandboxResult` or typed error |
| State reservation | Service | Future repository | ID, owner, status, policy, timestamps | Internal record ID/version |
| Cluster selection | Service | Rancher adapter | Allow-listed `local` target | Rancher cluster ID/state |
| Project create | Rancher adapter | Rancher v3 | Project name, cluster ID, labels | Rancher project ID/state |
| Namespace create | Rancher adapter | Rancher v3 | Namespace name, cluster ID, project ID, labels | Namespace name/state |
| User/binding | Rancher adapter | Rancher v3 | Generated username/password; project-member binding | User ID, binding ID; no password persisted |
| Kubeconfig | Rancher adapter | Rancher v3 | Sandbox session token, local cluster ID | YAML config containing user token |
| Guardrails | Kubernetes adapter | Rancher cluster proxy/K8s API | Namespace-scoped policy objects | Kubernetes UIDs/resource versions |
| Persistence | Service | Repository/Rancher labels | IDs, status, non-secret metadata | committed status/version |
| Result | Backend | Frontend | public DTO; one-time config only when explicitly allowed | UI state/download |

### 8.2 Backend command

```json
{
  "request_id": "req_01JAZ3...",
  "idempotency_key": "9e7b...",
  "owner_id": "portal-user-123",
  "display_name": "demo sandbox",
  "cluster_policy": "local-only",
  "resource_profile": "basic",
  "expires_at": null
}
```

`owner_id` is absent or an explicit anonymous marker in the current MVP.  It
must not be accepted as an arbitrary request field.

### 8.3 Internal domain result

```json
{
  "id": "sb_01JAZ3QW6F1Y7M8N9P0R2S3T4U",
  "name": "demo sandbox",
  "cluster_id": "local",
  "rancher_project_id": "local:p-abc12",
  "namespace": "sandbox-sb01",
  "rancher_user_id": "u-abc12",
  "project_binding_id": "local:p-abc12:prtb-xyz",
  "status": "ready",
  "created_at": "2026-11-23T12:00:00Z",
  "kubeconfig": "<in-memory secret; not logged or persisted>"
}
```

### 8.4 Public DTO

```json
{
  "id": "sb_01JAZ3QW6F1Y7M8N9P0R2S3T4U",
  "name": "demo sandbox",
  "status": "ready",
  "cluster_id": "local",
  "namespace": "sandbox-sb01",
  "endpoint": "https://localhost:8443/k8s/clusters/local",
  "created_at": "2026-11-23T12:00:00Z",
  "expires_at": null,
  "kubeconfig": "<one-time YAML if the MVP contract permits it>"
}
```

The `endpoint` is backend-derived from trusted configuration.  It must not be
copied unchanged from an internal Rancher response if that response says
`https://rancher:443`, which is not reachable from a host browser or kubectl.

## 9. Kubernetes Resources

### 9.1 Resource matrix

| Resource | Create in baseline sandbox? | Creator | Purpose and important fields |
| --- | --- | --- | --- |
| Namespace | Yes, through validated Rancher project association | Backend/Rancher adapter | `metadata.name`, labels, optional PSS labels; project association is essential for Rancher RBAC |
| Rancher project | Yes | Backend/Rancher adapter | Logical grouping and membership; not a Kubernetes namespace object |
| ResourceQuota | Recommended after API validation | Backend/Kubernetes adapter or validated Rancher quota API | Hard caps for `requests.cpu`, `requests.memory`, `limits.*`, `pods`, and optionally PVC/storage; prevents noisy neighbors |
| LimitRange | Recommended | Backend/Kubernetes adapter | Default/min/max CPU and memory for containers; prevents unbounded pods and makes quota behavior predictable |
| NetworkPolicy | Recommended when the CNI enforces it | Backend/Kubernetes adapter | Default deny ingress/egress, then allow DNS and explicitly required traffic; policy enforcement must be tested |
| ServiceAccount | Not required for user kubectl access | Kubernetes/user | Workload identity; application-specific and must not receive cluster-admin |
| Role/RoleBinding | Rancher project-member is the baseline access mechanism | Rancher plus Kubernetes RBAC | If native RBAC is added, keep verbs/resources namespace-scoped; never bind a cluster role broadly |
| Deployment/StatefulSet/Job | No | Sandbox user or future workload service | Application workloads; only if product defines a workload API |
| Service | No | Sandbox user or future workload service | Stable in-cluster endpoint; exposure policy must be explicit |
| PVC | No | Sandbox user/future workload service | Persistent storage; requires StorageClass, capacity quota, reclaim policy, and cleanup decision |
| Ingress/Gateway | No | Sandbox user/future workload service | External exposure; requires an installed controller, hostname/TLS policy, and abuse controls |
| Secret | No automatic application secret | User/future service | Sensitive app data; never put Rancher admin credentials here; avoid returning values in API |
| ConfigMap | No | User/future service | Non-secret app configuration |

### 9.2 Guardrail examples

The following are Kubernetes object shapes for design discussion, not resources
created by this analysis.  Exact values are product policy decisions.

```yaml
apiVersion: v1
kind: ResourceQuota
metadata:
  name: sandbox-quota
  namespace: sandbox-sb01
  labels:
    bees-in-kube/sandbox-id: sb01
spec:
  hard:
    requests.cpu: "2"
    requests.memory: 2Gi
    limits.cpu: "4"
    limits.memory: 4Gi
    pods: "20"
    persistentvolumeclaims: "4"
```

```yaml
apiVersion: v1
kind: LimitRange
metadata:
  name: sandbox-defaults
  namespace: sandbox-sb01
spec:
  limits:
    - type: Container
      defaultRequest:
        cpu: 100m
        memory: 128Mi
      default:
        cpu: 500m
        memory: 512Mi
      max:
        cpu: "2"
        memory: 2Gi
```

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: sandbox-default-deny
  namespace: sandbox-sb01
spec:
  podSelector: {}
  policyTypes: [Ingress, Egress]
```

A default-deny policy can break DNS, image pulls, or required ingress if
allowances are not designed.  The CNI in the Rancher embedded cluster must
enforce NetworkPolicy; successful object creation is not proof of enforcement.

### 9.3 Verification

Every created object should be verified by reading it back and checking:

- expected namespace and labels;
- expected project association;
- quota/limit status and no admission error;
- policy existence and CNI support;
- user kubeconfig can create a harmless namespaced resource;
- the same kubeconfig receives `Forbidden` for namespace listing and a second
  namespace.

The backend should not report `ready` until all resources included in the
selected profile are confirmed.

## 10. Database Design

### 10.1 Existing state

No database, ORM, model, migration, or repository exists in the repository.
ADR 0001 intentionally chooses Rancher labels as MVP state.  Introducing a
database now would add a service explicitly excluded by the project rules.

### 10.2 Future relational model

When authenticated ownership and lifecycle operations are required, add a
relational store.  A proposed `sandboxes` table is:

| Field | Type | Required | Purpose/example |
| --- | --- | --- | --- |
| `id` | UUID/ULID | Yes | Internal stable ID, e.g. `sb_01J...` |
| `owner_user_id` | UUID/string FK | Yes in authenticated mode | Portal user owner; never client-supplied blindly |
| `organization_id` | UUID/string FK | Optional | Tenant/project ownership if organizations are added |
| `display_name` | varchar | Yes | Human label |
| `cluster_id` | varchar | Yes | Rancher target, currently `local` |
| `rancher_project_id` | varchar | Yes after project step | `local:p-abc12` |
| `rancher_user_id` | varchar | Yes after user step | `u-abc12`; not a secret |
| `project_binding_id` | varchar | Yes after binding | Rancher binding ID |
| `namespace` | varchar | Yes | `sandbox-sb01`, unique with cluster |
| `status` | enum | Yes | provisioning/ready/failed/etc. |
| `provisioning_step` | enum/string | Yes | Last completed step for recovery |
| `resource_profile` | JSON/normalized columns | Yes | Policy name and effective limits |
| `created_at` | timestamp UTC | Yes | Creation time |
| `expires_at` | timestamp UTC | Optional | Cleanup deadline |
| `last_status_at` | timestamp UTC | Yes | Reconciliation heartbeat |
| `error_code` | varchar | Optional | Safe stable code |
| `error_details` | redacted JSON/text | Optional | Internal diagnostic; access controlled |
| `idempotency_key` | varchar | Optional/unique per owner | Retry deduplication |
| `deleted_at` | timestamp UTC | Optional | Tombstone/audit state |

Do not store plaintext Rancher admin tokens, sandbox passwords, or ordinary
kubeconfig text in this table.  If one-time credential retrieval is needed,
use a dedicated secret manager/encrypted one-time record with a defined
retention and rotation policy.

### 10.3 Synchronization and reconciliation

The database is an intent/status projection, not proof that Kubernetes still
matches it.  A reconciler periodically:

1. finds non-terminal rows;
2. reads Rancher project/namespace by stored ID or label;
3. reads Kubernetes guardrails/workloads by sandbox label;
4. updates status or queues repair/delete;
5. marks missing external objects as drift or failed, never silently ready.

In the no-database MVP, use the `bees-in-kube/*` labels to discover projects
and namespaces.  Label syntax and filtering must be tested against the exact
Rancher version; the repository currently marks this as ⚠️.

## 11. Sandbox Lifecycle Management

The current MVP only requires create and kubeconfig delivery.  The following
is the full target lifecycle and clearly distinguishes workload stop from
sandbox deletion.

### Create

- **Frontend:** `POST /api/v1/sandboxes`, disable duplicate submission.
- **Backend:** validate policy, generate ID/names, run Rancher sequence, create
  optional guardrails, return `ready` or durable `provisioning`.
- **External operations:** R-04 through R-10; optional Kubernetes guardrails.
- **State:** labels in MVP, `sandboxes` row in future DB.
- **Failures:** safe 4xx/5xx or `failed`; cleanup completed objects where safe.

### Read

- **Frontend:** request details on page load/status polling.
- **Backend:** `GET /api/v1/sandboxes/{id}`, authorize owner in DB mode, query
  labels/resources in MVP.
- **External operations:** Rancher project/namespace reads and Kubernetes
  status reads; exact Rancher GET paths require schema validation.
- **Response:** metadata/status only; do not re-send one-time kubeconfig by
  default.

### Update

Only allow explicit, bounded properties:

- display name → database label/name metadata, not namespace rename;
- resource profile → patch quota/limit objects after policy authorization;
- expiry → database/label metadata and cleanup scheduler.

Do not allow a user to change cluster ID, namespace, Rancher project, RBAC
role, or arbitrary manifests through a generic update endpoint.

### Stop

Stopping means stopping application workloads while preserving namespace and
possibly PVC data.  It is not equivalent to deleting a namespace.  In a future
workload API, scale Deployments/StatefulSets to zero or suspend managed Jobs;
record the prior desired replica count.  Do not blindly delete user-created
resources in an MVP that does not own their manifests.

### Start

Restore the recorded desired replicas or reapply only manifests owned by the
backend.  Check quota and PVC state, then report workload readiness.  A
namespace-only sandbox is already "started" once its control boundary exists.

### Restart

For managed workloads, use a rollout restart/patch with an idempotent operation
and observe readiness.  For user-managed workloads, expose restart only after
defining which resources the backend owns.

### Delete

- **Frontend:** `DELETE /api/v1/sandboxes/{id}`, confirmation required.
- **Backend:** authorize owner/admin, mark `deleting`, stop/revoke access,
  delete binding/user/tokens, delete namespace/project according to validated
  cascade policy, then mark `deleted`.
- **External operations:** Kubernetes resources first if needed; Rancher
  binding/user/namespace/project cleanup.  Exact delete paths and cascading
  behavior are ⚠️.
- **Failure:** retain `delete_failed`, retry idempotently, expose a safe error;
  never claim deleted merely because the first request was sent.

### Expiration and cleanup

The current MVP supports `docker compose down -v` as global cleanup, not TTL.
For a managed service, a scheduled reconciler finds `expires_at < now`, marks
the sandbox deleting, and retries with backoff.  It must handle backend restart,
missing resources as successful idempotent cleanup, and finalizer-like stuck
resources with operator alerts.

## 12. Status Monitoring and Asynchronous Processing

### 12.1 Status semantics

| Status | Meaning |
| --- | --- |
| `pending` | Request accepted but not started; future DB/queue only |
| `provisioning` | One or more Rancher/Kubernetes control resources are being created |
| `ready` | Project, namespace, policy profile, binding, and kubeconfig are usable |
| `failed` | Provisioning stopped; `error_code` and retryability are recorded |
| `stopping` | Backend-owned application workloads are being scaled/suspended |
| `stopped` | Backend-owned workloads stopped; namespace and data retained |
| `starting` | Backend-owned workload restart in progress |
| `deleting` | Cleanup in progress |
| `delete_failed` | Cleanup needs retry/operator intervention |
| `deleted` | All tracked external resources absent or cleanup policy accepted |

`running` should not be used for a namespace-only sandbox.  It is meaningful
only when the product owns a specific workload and readiness definition.

### 12.2 Polling, watches, events, and push

**Recommendation:** use synchronous create for the current MVP and periodic
polling/reconciliation for future asynchronous management.

- **Polling:** simple, restart-safe, easy with no queue; adds API load and delay.
- **Kubernetes watches:** efficient near-real-time status; connections must
  reconnect and events must be reconciled.
- **Rancher events:** useful operational signal, but not a sole source of
  truth for downstream Kubernetes readiness.
- **Background worker:** required for durable retries/TTL; must use a durable
  queue or DB claim mechanism, not only in-process tasks.
- **SSE/WebSockets:** not justified for the current single create flow; add
  later if many status updates or interactive workload monitoring are needed.

### 12.3 Backend restart behavior

Without a database/queue, an in-flight synchronous request may leave partial
Rancher objects and cannot be resumed reliably.  This is a known MVP limit.
With a database, each step and external ID is persisted, and a worker resumes
or compensates from the last durable state.

## 13. Security and Isolation

### 13.1 Credential handling

- Store the backend Rancher token in a protected file/secret volume as intended
  by ADR 0002; do not put it in frontend environment variables.
- Rancher admin bootstrap credentials belong only to `rancher-init` and must
  not be printed, committed, or returned.
- Use a separate, least-privilege backend Rancher identity before production.
  The current admin-token MVP is a documented compromise, not an acceptable
  final design.
- Never log `Authorization` headers, passwords, full kubeconfigs, or Rancher
  response bodies containing secrets.
- Use trusted CA verification outside the local self-signed Docker profile.

### 13.2 Portal authentication and ownership

No portal authentication exists today.  Add it before multi-user lifecycle
operations.  The backend should derive the owner from a verified identity,
check owner/organization authorization on every read/update/delete, and rate
limit create requests.  An anonymous MVP should be clearly labelled local/demo
only.

### 13.3 Rancher and Kubernetes permissions

Minimum intended capabilities, subject to Rancher schema validation:

| Identity | Required capabilities | Forbidden capabilities |
| --- | --- | --- |
| `rancher-init` | Bootstrap login and create/validate backend token | Request-time sandbox access; frontend exposure |
| Backend Rancher identity | Read target cluster; create/read/delete projects, associated namespaces, users, project bindings; generate/validate kubeconfig as designed | Unbounded cluster administration in final design |
| Backend K8s provisioning identity | Create/read/patch/delete only approved guardrails in approved namespaces, or narrowly scoped cluster bootstrap operations | Arbitrary cluster-admin, node/secret access |
| Sandbox user | Namespaced workload operations in its own project/namespace | Namespace listing, other namespaces, cluster-scoped roles |
| Browser | Portal API only | Rancher/Kubernetes API direct access |

Rancher `project-member` behavior must be tested with `kubectl auth can-i`.
Do not grant `cluster-member` merely to make kubeconfig generation work; if
Rancher requires a cluster-level permission, define and review the narrowest
custom role and record the reason.

### 13.4 Workload and namespace hardening

Namespaces are not a complete security boundary.  Apply, where supported:

- Pod Security Admission labels at `restricted` or a deliberately reviewed
  profile;
- non-root, seccomp, dropped capabilities, read-only root filesystem, and no
  privileged/host namespace/hostPath workloads by default;
- ResourceQuota and LimitRange;
- default-deny NetworkPolicy with DNS and required egress allowances;
- bounded PVC and pod counts;
- image policy/registry allow-list if the use case allows it;
- audit logs with secrets redacted;
- rate limits and maximum sandboxes per owner.

These controls may restrict educational workloads; they require a product
decision and a compatibility test against the selected Rancher embedded
cluster.

## 14. Error Handling and Rollback

### 14.1 Error matrix

| Failure | Detection | Status | Retry? | Cleanup/response |
| --- | --- | --- | --- | --- |
| Invalid name/profile | Pydantic/policy validation | 400/422 | No until corrected | No external calls; field-safe message |
| Unauthenticated/unauthorized | Auth dependency/ownership check | 401/403 | No | Do not reveal sandbox existence |
| Duplicate click/retry | Idempotency key or deterministic label lookup | Existing 201/202 result | Return existing operation | Never create a second project/user |
| Rancher unavailable | Timeout/connection/5xx | 503 or failed retryable | Yes with bounded exponential backoff | No resource created or reconcile partial state |
| Admin/backend token invalid | 401/403 | 503/operator error | No blind retry; rotate/rebootstrap | Alert; never return credential detail |
| Project failure | Non-2xx/invalid response | failed | Usually retry only idempotently | Delete project if created and safe |
| Namespace failure | Non-2xx or non-active timeout | failed | Retry with same name if safe | Delete project or retain for reconciler |
| User/binding failure | Non-2xx/propagation timeout | failed | Retry idempotently | Remove user/binding/project in reverse order |
| Quota/policy failure | Kubernetes admission/forbidden | failed | Only transient errors | Do not report ready; clean all resources |
| Kubeconfig generation failure | 401/403/missing config/token mismatch | failed | Retry after propagation | Revoke/delete partial user/project; never return admin config |
| Pod scheduling/image pull | Workload status condition | workload failed, not sandbox failed | Policy-specific | Surface reason; quota/image guidance |
| Storage failure | PVC events/conditions | workload/storage failed | Retry after provider issue | Do not delete data automatically |
| Database failure | transaction/connection error | 500 or operation remains uncertain | Idempotent retry | Reconcile external resources before retry |
| Backend restart | worker lease/last heartbeat | provisioning/recovery | Yes with durable state | Resume from step or compensate |
| Delete failure | non-2xx/remaining resources | delete_failed | Yes | Keep retryable task and operator signal |

### 14.2 Transaction and compensation model

Rancher/Kubernetes calls are not part of one ACID transaction.  Use a saga:

```text
reserve -> project -> namespace -> user -> binding -> kubeconfig -> policies -> ready
             |          |          |       |          |
             +----------compensating delete/repair on failure--------------+
```

Each step records the external ID before the next step.  Compensation must be
best-effort, idempotent, and retried.  A 404 during cleanup is success if the
resource is already absent.  Never delete a resource solely by a user-provided
name; use stored IDs and the `bees-in-kube` label.

### 14.3 Timeouts and retries

Use explicit connect/read/request deadlines, bounded retries only for
connection errors, 429, and selected 5xx responses, with jitter.  Do not retry
non-idempotent POST blindly.  Prefer deterministic names plus GET/label lookup
or an idempotency record before repeating a create call.

## 15. Architecture Diagrams

### 15.1 High-level system architecture

```mermaid
flowchart LR
  U[User / kubectl] -->|Browser HTTP| P[portal nginx]
  P -->|Static Nuxt app| F[Frontend]
  P -->|/api reverse proxy| B[FastAPI backend]
  B -->|Rancher v3 HTTPS| R[Rancher server]
  R --> L[Embedded local cluster]
  B -.->|Kubernetes API via Rancher proxy
  optional guardrails| L
  I[rancher-init] -->|bootstrap once| R
  I -->|protected token volume| B
  F -->|relative /api only| P
  U -->|sandbox kubeconfig| R
  U -->|namespaced Kubernetes API| L
```

### 15.2 Sandbox creation sequence

```mermaid
sequenceDiagram
  actor User
  participant FE as Nuxt Frontend
  participant P as Portal nginx
  participant API as FastAPI API
  participant C as Sandbox Controller
  participant S as Sandbox Service
  participant DB as Optional DB/labels
  participant R as Rancher v3
  participant K as Kubernetes API

  User->>FE: Click Create Sandbox
  FE->>P: POST /api/v1/sandboxes + JSON + idempotency key
  P->>API: Proxy request
  API->>C: Validate request/auth
  C->>S: CreateSandboxCommand
  S->>DB: Reserve ID (future) / prepare labels (MVP)
  S->>R: GET /v3/clusters/local
  R-->>S: local cluster state
  S->>R: POST /v3/projects
  R-->>S: local:p-xxxxx
  S->>R: POST /v3/clusters/local/namespaces
  R-->>S: namespace state
  S->>R: POST /v3/users
  R-->>S: u-xxxxx
  S->>R: POST /v3/projectRoleTemplateBindings
  R-->>S: binding ID
  S->>R: POST /v3-public/...: login sandbox user
  R-->>S: temporary user token
  S->>R: POST /v3/clusters/local?action=generateKubeconfig
  R-->>S: user kubeconfig
  opt Guardrails enabled
    S->>K: Create ResourceQuota/LimitRange/NetworkPolicy
    K-->>S: UIDs/status
  end
  S->>DB: Mark ready / labels remain source of truth
  S-->>C: public result + one-time kubeconfig
  C-->>API: response DTO
  API-->>P: 201 JSON
  P-->>FE: result
  FE-->>User: Download kubeconfig
```

### 15.3 Lifecycle state diagram

```mermaid
stateDiagram-v2
  [*] --> pending
  pending --> provisioning
  provisioning --> ready
  provisioning --> failed
  failed --> provisioning: retry/reconcile
  ready --> stopping: stop managed workloads
  stopping --> stopped
  stopped --> starting
  starting --> ready
  ready --> deleting
  stopped --> deleting
  deleting --> deleted
  deleting --> delete_failed
  delete_failed --> deleting: retry cleanup
  deleted --> [*]
```

### 15.4 Component communication

```mermaid
flowchart TB
  subgraph Browser
    UI[Sandbox UI]
  end
  subgraph Portal
    N[nginx proxy]
  end
  subgraph Backend
    H[API handlers]
    SS[Sandbox service]
    RC[Rancher adapter]
    KC[Kubernetes adapter]
    ST[State repository/reconciler]
  end
  UI --> N --> H --> SS
  SS --> RC --> R[Rancher API]
  SS --> KC --> KP[Kubernetes API via Rancher proxy]
  SS --> ST
  ST --> D[(Future relational DB)]
  R --> K[local cluster]
  KP --> K
```

### 15.5 Failure and rollback

```mermaid
flowchart TD
  A[Start request] --> B[Reserve ID/idempotency]
  B --> C[Create project]
  C --> D[Create namespace]
  D --> E[Create user and binding]
  E --> F[Generate kubeconfig]
  F --> G[Apply guardrails]
  G --> H[Ready]
  C -->|failure| X[Record failed; cleanup project]
  D -->|failure| Y[Delete namespace if present; delete project]
  E -->|failure| Z[Delete binding/user/namespace/project]
  F -->|failure| Z
  G -->|failure| Q[Retry policy or compensate all resources]
  X --> R[Reconcile / operator signal]
  Y --> R
  Z --> R
  Q --> R
```

## 16. Implementation Roadmap

The order below is adapted to the actual repository rather than a generic
Kubernetes platform plan.

### Phase 1 — Architecture and infrastructure preparation

- **Tasks:** choose Rancher image version; select `/api/v1/sandboxes`; reconcile
  `main`, `task#7`, `feature/rancher-client`, `chore/backend-docker`, and
  `rancher_init`; add backend/portal/init Compose dependency plan; resolve
  `RANCHER_PORT` and token volume behavior.
- **Owners:** PM/lead, DEVOPS, BE1.
- **Dependencies:** none.
- **Deliverable:** one approved architecture/API contract and Compose graph.
- **Testing:** `docker compose config`, clean-volume startup plan, secret scan.
- **Complexity/blocker:** medium; branch conflicts and Rancher version drift.

### Phase 2 — Rancher integration layer

- **Tasks:** port and harden `RancherClient`; add timeouts, TLS policy, token
  file loading, readiness checks, typed errors, response validation, and
  lifecycle cleanup; validate R-01 through R-10 against local `/v3/schema`.
- **Owners:** BE1, BE2 review, DEVOPS runtime.
- **Dependencies:** Phase 1 and a running pinned Rancher.
- **Deliverable:** testable Rancher adapter with no FastAPI dependency.
- **Testing:** HTTP mocks with `respx`; live disposable Rancher verification.
- **Complexity/blocker:** high; exact v3 payloads and role propagation.

### Phase 3 — State model and reconciliation decision

- **Tasks:** implement no-DB label discovery for MVP; define future `sandbox`
  schema, status transitions, idempotency, and compensation records; decide
  when DB/worker becomes mandatory.
- **Owners:** BE2, PM, BE1.
- **Dependencies:** Phase 2 object IDs and labels.
- **Deliverable:** domain models and state contract; no premature database in
  the local MVP.
- **Testing:** state transition/unit tests and duplicate-request cases.
- **Complexity/blocker:** medium; ownership cannot be complete without portal
  auth.

### Phase 4 — Sandbox creation API

- **Tasks:** remove example registration; add Pydantic schemas, endpoint,
  service dependency, safe HTTP errors, idempotency, one-time kubeconfig DTO,
  and OpenAPI examples.
- **Owners:** BE2 with BE1.
- **Dependencies:** Phase 2/3.
- **Deliverable:** `POST /api/v1/sandboxes` and metadata read contract.
- **Testing:** handler/service tests, secret-redaction assertions, error map.
- **Complexity/blocker:** high; asynchronous durable mode must not be implied
  without state storage.

### Phase 5 — Kubernetes guardrails

- **Tasks:** add optional Kubernetes adapter; create quota, limits, PSS labels,
  and network policy profiles; verify CNI and RBAC behavior.
- **Owners:** BE1, DEVOPS, security review.
- **Dependencies:** namespace/project and a defined provisioning identity.
- **Deliverable:** approved `basic` resource profile and security test.
- **Testing:** object read-back, admission failures, quota exhaustion, network
  policy enforcement.
- **Complexity/blocker:** high; embedded cluster capabilities and permissions.

### Phase 6 — Frontend integration

- **Tasks:** replace `NuxtWelcome`; create request/result/error state; relative
  `/api` client; one-time kubeconfig download; responsive/accessibility pass.
- **Owners:** FE, BE2 contract support.
- **Dependencies:** Phase 4 and portal proxy.
- **Deliverable:** user can create and download one sandbox config.
- **Testing:** component tests, type/build checks, no direct Rancher call.
- **Complexity/blocker:** medium; exact response and one-time secret UX.

### Phase 7 — Lifecycle management

- **Tasks:** only after auth and state persistence: read/list, update profile,
  stop/start/restart managed workloads, delete and compensation, TTL worker.
- **Owners:** BE1/BE2, PM policy, DEVOPS worker/runtime.
- **Dependencies:** database, portal auth, workload ownership contract.
- **Deliverable:** durable lifecycle API and cleanup reconciliation.
- **Testing:** restart recovery, orphan cleanup, expiration, idempotent delete.
- **Complexity/blocker:** very high; intentionally outside current MVP.

### Phase 8 — Monitoring and status updates

- **Tasks:** status reconciler, Kubernetes watches with reconnect, polling
  fallback, health/readiness, structured redacted logs, optional SSE.
- **Owners:** DEVOPS and BE2.
- **Dependencies:** Phase 7 durable state.
- **Deliverable:** trustworthy status and operational diagnostics.
- **Testing:** missed events, watch reconnect, Rancher outage, backend restart.
- **Complexity/blocker:** high; event model and retention decisions.

### Phase 9 — Security hardening and release

- **Tasks:** portal auth, least-privilege Rancher/Kubernetes identities, trusted
  TLS, secret rotation, rate limits, quotas, image policy, audit review,
  dependency scans, and production threat model.
- **Owners:** all, led by DEVOPS/PM.
- **Dependencies:** stable lifecycle and real test environment.
- **Deliverable:** security sign-off; explicit statement of residual namespace
  isolation risk.
- **Testing:** authorization matrix, escape attempts, secret scans, abuse/load
  limits, restore/cleanup tests.
- **Complexity/blocker:** very high; not an MVP acceptance requirement.

## 17. Testing Strategy

### Unit tests

- DNS-1123 name generation and collision handling.
- Resource profile validation and maximum bounds.
- Status transition graph and idempotency behavior.
- Kubeconfig server endpoint rewrite without logging or altering the sandbox
  token.
- Mapping Rancher/Kubernetes errors to safe domain errors.

### Backend integration tests

Use `respx` or an equivalent HTTP mock for Rancher calls.  Assert method, path,
headers, body, call ordering, retries, response field extraction, and that
admin credentials never enter the returned DTO.  The existing untracked
`backend/tests` is only an example test contribution; it does not yet cover a
Rancher workflow.

### Rancher API integration tests

Run against the pinned disposable Rancher Compose stack, not a developer's
shared production-like instance.  Verify:

1. bootstrap token file and readiness;
2. project and namespace association;
3. user and project-member binding;
4. kubeconfig token identity;
5. `kubectl auth can-i` positive and negative checks;
6. host endpoint when `RANCHER_PORT` is overridden;
7. rerun/idempotency and cleanup.

### Kubernetes resource tests

Create one disposable test namespace/profile and verify quota admission,
default limits, PSS behavior, policy enforcement, PVC behavior if enabled,
and read-back UIDs.  Never use cluster-wide destructive tests in CI.  Avoid
assuming a NetworkPolicy is effective merely because its object exists.

### Frontend tests

- request payload and relative URL;
- loading disables duplicate clicks;
- 201/202/failed responses render correct states;
- kubeconfig download filename/content handling;
- no Rancher URL or credential access in browser code;
- accessibility and TypeScript/build checks.

### End-to-end tests

Run the full Compose stack from clean volumes.  Click/create through the portal
or call the portal URL, obtain the one-time kubeconfig, then use `kubectl` to
create a harmless namespaced deployment and assert that namespace listing or
access to another namespace is forbidden.  Delete/reset after the test.

### Failure and security tests

Inject Rancher timeout/401/403/409/5xx, malformed responses, namespace
propagation delay, quota rejection, image pull failure, backend restart, token
file loss, duplicate requests, and cleanup 404/5xx.  Assert safe status,
bounded retries, compensation, no secret output, and no accidental cluster
role grants.

## 18. Infrastructure and DevOps Requirements

### Compose services

The target stack requires:

- `rancher`: pinned version, privileged local-only container, persistent data,
  healthcheck, configurable host port;
- `rancher-init`: one-shot bootstrap, readiness wait, protected token volume,
  no token/password logs;
- `backend`: Python image, token volume read-only, no public host port in the
  portal path, readiness after init;
- `frontend-build`/frontend runtime: static Nuxt output where practical;
- `portal`: nginx static serving and `/api` proxy to backend;
- test services under a Compose `test` profile.

The current `docker-compose.yaml` has only the first and a development
frontend.  The branch `chore/backend-docker` provides a candidate Dockerfile,
but its Compose service publishes backend port 8000 and reads `backend/.env`;
that does not satisfy the final secret/dependency architecture unchanged.

### Configuration

Proposed server-side settings include:

```text
RANCHER_VERSION
RANCHER_INTERNAL_URL=https://rancher
RANCHER_PUBLIC_URL=https://localhost:${RANCHER_PORT}
RANCHER_CLUSTER_ID=local
RANCHER_VERIFY_TLS=false       # local only; true with CA outside local profile
RANCHER_TOKEN_FILE=/run/secrets/rancher-token
RANCHER_TIMEOUT_SECONDS
SANDBOX_DEFAULT_PROFILE=basic
SANDBOX_MAX_PER_OWNER
SANDBOX_TTL
```

Defaults must be safe for local startup but must not be fake production
credentials.  `.env.example` must match the actual selected Rancher image and
ports.

### Observability

Use structured logs with request/sandbox IDs, operation step, duration,
upstream status, retry count, and redacted error class.  Never log raw request
bodies, auth headers, passwords, kubeconfigs, or full Rancher responses.
Expose health separately from readiness: backend process health is not proof
that Rancher or the embedded cluster is ready.

### Resource and availability limits

The local Rancher-in-Docker setup requires privileged containers and roughly
6–8 GB RAM according to project docs.  CI must run one controlled stack at a
time, use clean volumes between tests, and set timeouts large enough for first
bootstrap.  A production design needs redundant Rancher/Kubernetes capacity;
the current single-node Docker arrangement is not HA.

## 19. Open Questions and Assumptions

### Must be validated before implementation

1. Is the selected image really v2.15.3, or should the project pin the
   documented v2.9.3?  `.env.example` and Compose currently disagree.
2. Does `POST /v3/clusters/local/namespaces` accept `projectId` in the selected
   version, or is a project-scoped path required?
3. Does the binding accept `userId` or require `userPrincipalId`?
4. Is `project-member` alone sufficient to generate a kubeconfig and perform
   the required namespace workload operations?
5. Does `ttl: 0` mean non-expiring for the selected token API, and what token
   lifetime is suitable for backend operations?
6. Does the generated kubeconfig contain the sandbox credential and what exact
   server/CA fields are returned?
7. What is the exact cluster state field/value for the embedded `local` cluster?
8. What are the exact read/delete paths and cascade semantics for project,
   namespace, user, binding, and tokens?
9. Does the embedded cluster's CNI enforce NetworkPolicy?
10. Is a StorageClass available and what reclaim policy should disposable PVCs
    use?
11. Is an Ingress/Gateway controller installed?  The current MVP does not need
    one because it does not provision applications.
12. Which portal authentication mechanism is expected, if this moves beyond a
    local anonymous demo?
13. Is a one-time kubeconfig response acceptable, or must it be downloaded via
    a separate authenticated endpoint?
14. Which fields are allowed in `requested_profile`, and what quotas are safe
    for a 6–8 GB local environment?

### Explicit assumptions in this design

- The only target cluster for MVP is Rancher's embedded cluster `local`.
- The product's first user journey is kubeconfig delivery, not application
  deployment through backend-supplied manifests.
- No portal authentication and no database are available in the current tree;
  therefore ownership and durable lifecycle are not claimed for MVP.
- `project-member` is a candidate, not a verified security guarantee, until
  the positive/negative `kubectl` tests pass.
- Local self-signed TLS is accepted only in the Docker development profile.
- Any future database/worker is a deliberate scope expansion beyond the
  current `AGENTS.md` MVP constraints.

## 20. Final Recommendations

1. **Choose and pin one Rancher version first.** Validate the complete R-01 to
   R-10 sequence against the local `/v3/schema`; update `docs/rancher-api.md`
   with actual responses and remove guesswork.
2. **Integrate selectively from existing branches.** Reuse the client/health
   and Docker patterns, but do not merge `rancher_init` unchanged because of
   fallback credentials, token handling, logging, and Compose overlap.
3. **Implement the vertical slice around the existing FastAPI structure.** Add
   a sandbox API router, typed service, Rancher adapter, and optional Kubernetes
   adapter; remove the temporary test handler/service.
4. **Keep browser traffic behind portal nginx.** The frontend must call only a
   relative `/api/v1/sandboxes` endpoint and must never know Rancher URLs or
   admin credentials.
5. **Use project + namespace + sandbox Rancher user for the MVP.** Do not
   create a cluster per sandbox and do not grant cluster-wide roles to make
   the workflow appear to work.
6. **Create no application workloads by default.** Return a kubeconfig and let
   the user create workloads; add workload APIs only after defining ownership,
   images, exposure, storage, and security policies.
7. **Add quotas, limits, PSS, and tested network policy before calling the
   system multi-tenant.** Namespace isolation alone is not a strong escape
   boundary or an anti-abuse mechanism.
8. **Use synchronous creation for the no-DB local MVP.** Do not promise
   asynchronous status recovery without durable state.  Add a database,
   durable worker, reconciliation, and owner authentication before lifecycle
   operations and TTL cleanup.
9. **Make failure compensation and idempotency first-class.** External API
   calls are not one transaction; store step/external IDs in the future state
   model and retry cleanup safely.
10. **Gate acceptance on evidence:** clean Compose startup, one sandbox, user
    kubeconfig token verification, positive namespace access, negative
    namespace access, no secret leakage, and successful reset.

[rancher-api]: https://ranchermanager.docs.rancher.com/api/api-reference
[rancher-projects]: https://ranchermanager.docs.rancher.com/how-to-guides/new-user-guides/manage-clusters/projects-and-namespaces
[k8s-quota]: https://kubernetes.io/docs/concepts/policy/resource-quotas/
[k8s-network]: https://kubernetes.io/docs/concepts/services-networking/network-policies/
[k8s-rbac]: https://kubernetes.io/docs/reference/access-authn-authz/rbac/
[k8s-pss]: https://kubernetes.io/docs/concepts/security/pod-security-standards/
[k8s-namespaces]: https://kubernetes.io/docs/concepts/overview/working-with-objects/namespaces/
