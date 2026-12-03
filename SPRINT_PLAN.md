# Sprint Plan — Kubernetes Sandbox Portal

**Planning basis:** repository state inspected on 2026-11-23.  This document is
planning output only; no application code, branch, or configuration was changed.

## 1. Executive Summary

The project is an educational MVP for requesting a namespace-scoped Kubernetes
sandbox from a web portal.  The intended user journey is: open the portal,
click **Create sandbox**, receive a kubeconfig, and use `kubectl` only inside
the assigned namespace.

The repository is not yet at that vertical slice.  The checked-out branch
`task#7` has a Nuxt starter and a frontend development container, but no portal
nginx, sandbox API, Rancher integration, or working end-to-end Compose stack.
The current `main` tip has the documented Rancher/bootstrap direction, but the
working tree's application files still expose only a FastAPI example endpoint
and a Rancher-only Compose service.  Several useful implementations exist on
unmerged branches, particularly the Rancher client/health endpoints and the
Rancher-init prototype.

The recommended one-week sprint should deliver one tested vertical slice rather
than begin secondary features such as TTL, quotas, portal authentication, or a
database.  The plan contains **38 nominal story points** across five people;
the final integration task is the release gate, and frontend polish or
non-blocking CI refinements are explicitly the first work to defer if Rancher
integration consumes the contingency.

## 2. Project Overview and Current State

### Product and constraints

- Product: self-service Kubernetes sandbox portal.
- Sandbox model: Rancher project + namespace + separate Rancher user +
  `project-member` binding + generated kubeconfig.
- Runtime constraint: a clean host must need only Docker Compose v2; the target
  command is `docker compose up --build`.
- Infrastructure: Rancher runs in a privileged container with the embedded
  `local` cluster; the documented estimate is 6–8 GB RAM.
- MVP deliberately excludes portal authentication, a database, queues, TTL,
  quotas, and production HA.
- Security boundary: only backend code may call Rancher; admin credentials and
  admin tokens must never reach the browser, API response, or logs.

### Evidence-based baseline

| Area | Observed state | Assessment |
| --- | --- | --- |
| Rancher | `docker-compose.yaml` currently defines Rancher `v2.15.3`, a privileged container, and `rancher-data` volume | Runs as a standalone dependency, but no complete application dependency chain is present |
| Backend | FastAPI app in `backend/src`, mounted under `/api/v1`; only `/test` is registered | Scaffold only; no sandbox endpoint or Rancher client on the checked-out branch |
| Frontend | Nuxt 4 starter; `app/app.vue` renders `NuxtWelcome` | No product UI or API call |
| Portal | No `portal/` directory or nginx configuration | Required for the documented public entry point is missing |
| Bootstrap | `rancher-init` exists on `rancher_init`/`origin/rancher_init`, not in the checked-out tree | Useful prototype needs review and secure integration |
| Tests | Two untracked backend tests exist; no tracked test profile, frontend tests, or e2e suite | CI cannot be considered reproducible until Compose test services exist |
| Database | None | Consistent with MVP; Rancher labels are intended as state |
| Documentation | README, ADRs, Rancher API research, and case definition are extensive | Some statements describe target state rather than current behavior |

The current working tree is not clean.  Untracked files are `.github/workflows/ci.yml`,
`backend/tests/test_api.py`, and `backend/tests/test_service.py`.  They were not
part of the committed baseline and should be reviewed before inclusion.

## 3. Repository and Architecture Analysis

### Structure and responsibilities

```text
.
├── backend/
│   ├── src/main.py                 FastAPI application factory/lifespan
│   ├── src/api/                    HTTP routers and example handler
│   ├── src/services/               example business service
│   ├── src/infra/                  settings/configuration scaffold
│   ├── pyproject.toml, uv.lock     Python 3.12+, FastAPI, pydantic-settings, Ruff
│   └── tests/                      currently untracked local tests
├── frontend/
│   ├── app/app.vue                 Nuxt starter page
│   ├── nuxt.config.ts              minimal Nuxt config
│   ├── Dockefile                    Node 22 dev container (filename is nonstandard)
│   └── package.json/package-lock.json
├── docs/
│   ├── rancher-api.md              proposed Rancher call sequence and caveats
│   ├── decisions/0001...           sandbox/RBAC decision
│   ├── decisions/0002...           bootstrap/TLS decision
│   └── case.md                     deliverables and evaluation criteria
├── docker-compose.yaml             currently Rancher plus frontend only
└── .env.example                    root port/password examples
```

### Backend

`backend/src/main.py` builds a FastAPI app, loads `infra.settings.Settings`,
and includes `api_router` at `/api/v1`.  `api/router.py` registers only
`api.test_handler`.  The example service and handler are explicitly marked for
deletion on the first real backend commit.  There is no database model or
migration system, which is correct for the stated MVP.

The useful design guidance in `AGENTS.md` requires API handlers to validate and
translate HTTP concerns, services to contain business orchestration without
FastAPI imports, and Rancher access to be isolated in backend code.  The
unmerged `feature/rancher-client` branch adds an `httpx.AsyncClient`, settings
for Rancher URL/token/TLS/timeout, app-lifecycle cleanup, and health endpoints,
but it does not implement sandbox creation and its default credentials are
placeholders that require security/configuration review.

### Rancher integration

`docs/rancher-api.md` defines the intended sequence:

1. wait for `/ping`, `/v3`, and the `local` cluster to become active;
2. create a labeled project;
3. create a labeled namespace associated with that project;
4. create a unique sandbox user with `mustChangePassword: false`;
5. bind only `project-member`;
6. log in as that user and call `generateKubeconfig`;
7. rewrite the kubeconfig server to the host-visible `${RANCHER_PORT}` endpoint.

The document correctly marks several calls as unverified for the actual
Rancher version: namespace endpoint/payload, whether `userId` or
`userPrincipalId` is accepted, whether `project-member` is sufficient, and the
exact kubeconfig token/endpoint behavior.  These are sprint blockers for a
credible acceptance test, not reasons to add cluster-wide permissions.

### Frontend and delivery path

The Nuxt app is currently a generated starter.  The checked-out Compose file
builds it with `frontend/Dockefile`, publishes port 3000, and runs `npm run dev`.
There is no production/static build, nginx, `/api` proxy, loading/error state,
download action, or frontend lint/test tooling.  The documented architecture
expects `portal` to serve the frontend and proxy `/api` to backend; this is a
missing integration boundary, not an optional polish item.

### Configuration and security

The root `.env.example` says Rancher defaults to `v2.9.3`, while the current
Compose file uses `v2.15.3`; this must be resolved to avoid untested version
drift.  The current Compose environment also interpolates the bootstrap
password without the documented default.  The checked-in local `.env` files
must not be copied into images, logs, responses, or the sprint diff.

The `rancher_init` prototype has important issues to address before reuse: it
contains development fallback passwords, prints a token file path and success
messages, does not visibly enforce `0600` on the token file, and its
`service_completed_successfully`/shared-volume behavior is not present in the
checked-out Compose file.  It also changes Rancher server settings, which needs
an explicit decision because host port overrides must flow into generated
kubeconfigs.

### CI, tests, and tooling

The untracked `.github/workflows/ci.yml` invokes `backend-tests` through a
Compose profile, but the current Compose file defines no such service.  The
documented quality bar also requires frontend ESLint/Prettier/TypeScript/Vitest
and an e2e smoke test, none of which are configured in the checked-out
frontend.  The first sprint should establish the smallest executable contract:
mocked backend Rancher calls plus one real-stack smoke path, while avoiding
secret-bearing snapshots or logs.

## 4. Git Branch Analysis

### Scope and limitations

The local repository has an `origin` remote and local remote-tracking refs.  No
fresh network fetch was performed; this analysis covers every branch/ref
available locally at inspection time.  `origin/HEAD` is a symbolic pointer to
`origin/main`, not a separate branch.  The checked-out branch is
`task#7`, which is based on an older merge base and is not descended from the
current `main` tip.

### Branch inventory

| Branch/ref | Purpose and state | Useful work / action |
| --- | --- | --- |
| `main`, `origin/main` | Primary development branch; current tip `1cc23fc`, Rancher automatic-init merge | Baseline for integration; its current tree still needs verification against README target claims |
| `task#7`, `origin/task#7` | Frontend setup; current checkout | Keep Nuxt dependency setup, but rebase/integrate deliberately because it predates current `main` and Compose work |
| `rancher_init` | Local prototype, `843dd02`; two commits behind `origin/rancher_init` | Review against remote; do not merge blindly because of credentials, logging, and TLS/health concerns |
| `origin/rancher_init` | Remote merge result `750f88e` | Best source for bootstrap prototype, but conflicts are likely with newer backend/Compose changes |
| `chore/backend-docker`, `origin/chore/backend-docker` | Adds `backend/Dockerfile` and backend service to Compose | Reusable container pattern; must be reconciled with token volume, health, and no public backend port requirements |
| `feature/rancher-client`, `origin/feature/rancher-client` | Eight-commit backend client/health implementation | Valuable starting point for `httpx` client and lifecycle cleanup; requires security/default/config review and tests |
| `origin/chore/documentation` | Documentation branch based on the backend scaffold | Superseded by its content being merged into later history; useful historical reference only |
| `origin/feature/new_backend_project` | Initial FastAPI src-layout scaffold | Historical ancestor; no unique sprint work needed |
| `origin/fix/upgrade-rancher-2.15.3` | Rancher image version upgrade plus documentation/backend ancestry | Version choice is relevant, but its branch is behind the current main history |

### Branch relationships and merge risks

- `task#7` and `chore/backend-docker` are parallel branches from the same older
  line; both edit `docker-compose.yaml`, so a direct merge is likely to
  conflict.
- `feature/rancher-client` changes the backend package layout from `infra` to
  `core` and deletes the example endpoints.  Current `AGENTS.md` still uses
  `infra` in examples, so the team must choose one naming convention before
  integrating it.
- `rancher_init` changes root Compose, `.env.example`, and adds
  `rancher_init/`; it overlaps with backend Docker and current `main` Compose.
  Treat it as code to port/review, not as an automatic merge candidate.
- The current branch’s frontend work is not integrated with the current
  `main`/bootstrap line.  A PM/lead decision is needed on the integration base
  before implementation starts.
- No branch contains the complete documented MVP.  There is no dormant branch
  that can simply be promoted to release.

## 5. Identified Problems, Risks, and Opportunities

### Confirmed problems

1. **No user-facing vertical slice:** no `POST /api/sandboxes`, no real UI, no
   portal proxy, and no end-to-end Compose path.
2. **Compose is incomplete:** current services are Rancher and frontend only;
   backend, init, portal, shared token volume, readiness ordering, and test
   profile are absent.
3. **Frontend is a starter:** `NuxtWelcome` is the only product UI and the
   container runs a development server.
4. **Backend is a scaffold:** only `/api/v1/test` is registered; the documented
   example files are intentionally temporary.
5. **Test pipeline is disconnected:** CI refers to a missing `backend-tests`
   service; no frontend or e2e commands are executable from Compose.
6. **Configuration drift:** `.env.example` and Compose disagree on Rancher
   version and documented public ports/URLs.
7. **Version-control integration risk:** useful work is split across branches
   with overlapping Compose and backend changes.

### Security and reliability risks

- An admin Rancher token is acceptable only as an explicit local MVP
  compromise; it must remain server-side and should eventually be replaced by
  a least-privilege service identity.
- The sandbox user must not receive cluster-scoped roles.  The actual
  `Forbidden` behavior must be proven, not inferred from the role name.
- Partial Rancher provisioning can leave a project, user, or binding behind.
  The sprint should define observable failure behavior and avoid returning
  partial secrets; full cleanup can remain outside MVP.
- Token, password, and full kubeconfig leakage through logs, test output, or
  browser state is a release blocker.
- Long Rancher startup and self-signed TLS require health checks, retry/timeouts,
  and a clear local-only TLS decision.

### Deferred opportunities

Quotas, TTL cleanup, sandbox deletion, portal authentication, audit/metrics,
production TLS, and separate clusters are explicitly deferred.  They should
not compete with the first working sandbox flow.

## 6. Recommended Sprint Goal

> **Deliver and demonstrate a secure, Docker-only vertical slice that creates a
> namespace-scoped Rancher sandbox through the backend and lets a user view and
> download its kubeconfig from the portal, with mocked backend tests and a real
> Compose smoke test.**

The goal is met only if the result is demonstrable from a clean volume and the
issued kubeconfig proves both positive access in the assigned namespace and
negative access to cluster namespaces.  If Rancher API uncertainty prevents a
real sandbox by midweek, the team should preserve the mocked contract and
escalate the exact failing API response rather than silently granting broader
RBAC.

## 7. Sprint Backlog

### Summary

| Task ID | Title | Assignee | Priority | Story Points | Status |
| --- | --- | --- | --- | ---: | --- |
| PM-01 | Freeze integration base and API/security contract | PM (with BE1/BE2) | Critical | 2 | To Do |
| DEVOPS-01 | Assemble the reproducible Compose runtime | DEVOPS (with BE1) | Critical | 8 | To Do |
| BE1-01 | Implement Rancher client and sandbox orchestration | BE1 (with BE2) | Critical | 8 | To Do |
| BE2-01 | Expose the sandbox API contract and error mapping | BE2 (with BE1) | Critical | 5 | To Do |
| FE-01 | Build create-result-download UI | FE (with BE2) | High | 5 | To Do |
| QA-01 | Add mocked backend and real-stack smoke coverage | BE2 (owner), DEVOPS/FE support | Critical | 5 | To Do |
| DEVOPS-02 | Make quality checks executable in Compose/CI | DEVOPS (with FE/BE2) | High | 3 | To Do |
| PM-02 | Accept the demo and update operational documentation | PM (with all) | High | 2 | To Do |
|  | **Committed total** |  |  | **38** |  |

The nominal total is high for a one-week sprint because it is a coordinated
vertical slice with five people and substantial infrastructure uncertainty.
`FE-01` visual polish and `DEVOPS-02` non-blocking lint refinements are the
first items to cut if the Rancher acceptance path slips.  The release gate is
`QA-01`, not completion of every optional polish item.

### PM-01 — Freeze integration base and API/security contract

- **Description:** Select current `main` as the integration target; decide how
  to port, rather than blindly merge, `feature/rancher-client`,
  `rancher_init`, `chore/backend-docker`, and `task#7`.  Freeze the endpoint
  path, response fields, one-time token handling, host endpoint construction,
  error states, and the `project-member` security rule.  Resolve the Rancher
  version used for the sprint and record any API fields still requiring a live
  check.
- **Value:** Prevents four branches from producing incompatible Compose,
  package-layout, and API contracts and prevents insecure RBAC shortcuts.
- **Assignee:** PM; BE1 and BE2 support; DEVOPS consulted for Compose.
- **Priority / effort:** Critical / 2 points (about 3–4 hours).
- **Acceptance criteria:** A short decision is recorded in the PR or linked
  issue; one authoritative API example lists `id`, `namespace`, `status`,
  `endpoint`, `token`, `kubeconfig`, and `created_at`; `RANCHER_VERSION`,
  `RANCHER_PORT`, token location, and local TLS behavior are unambiguous; no
  decision grants a cluster-scoped sandbox role.
- **Dependencies:** None; must precede conflicting integration work.
- **Locations:** `README.md`, `AGENTS.md`, `docs/rancher-api.md`, `docs/decisions/`,
  all overlapping branch diffs.
- **Definition of Done:** Decision reviewed by both backend developers and
  DEVOPS; unresolved Rancher facts are marked ⚠️ rather than presented as
  verified.

### DEVOPS-01 — Assemble the reproducible Compose runtime

- **Description:** Port the useful backend Docker and Rancher-init work onto
  the chosen base.  Add `rancher`, `rancher-init`, `backend`, `portal`, and
  required frontend build/runtime services; add readiness and completion
  dependencies, persistent volumes, host port overrides, and a backend health
  check.  Provide the backend access to a file/volume token without exposing
  it as a frontend variable or public port.  Use a production-like static
  frontend served by nginx for the portal path, while retaining a practical
  development workflow if needed.
- **Value:** Makes the product runnable using the project’s defining one-command
  constraint and provides the dependency graph required by every acceptance
  test.
- **Assignee:** DEVOPS; BE1 supports token/lifecycle contract.
- **Priority / effort:** Critical / 8 points (about 1.5–2 days).
- **Acceptance criteria:** On a clean volume, `docker compose up --build` starts
  the stack without manual Rancher UI steps; `http://localhost:${PORTAL_PORT}`
  serves the portal; backend waits for successful init; the backend can read
  only the intended token file; `RANCHER_PORT` is reflected in returned
  kubeconfig endpoint construction; `docker compose down -v` removes state;
  container logs contain no admin token/password/full kubeconfig; health and
  dependency failures are actionable.
- **Dependencies:** PM-01; BE1-01’s token/client expectations can be developed
  in parallel but must be integrated before QA-01.
- **Locations:** `docker-compose.yaml`, `backend/Dockerfile`,
  `rancher_init/`, new `portal/`, `.env.example`, `frontend/Dockefile`.
- **Definition of Done:** Compose config is reviewed on a clean Docker host or
  equivalent clean volume; secrets are excluded from Git and images; startup
  and reset steps are documented.

### BE1-01 — Implement Rancher client and sandbox orchestration

- **Description:** Build the backend service/client boundary for the documented
  project → namespace → user → project binding → user login → kubeconfig
  sequence.  Use cryptographically random unique IDs/passwords, wait for
  Rancher resource readiness, apply required labels, rewrite the kubeconfig
  server to the configured public endpoint, and return a domain result without
  leaking admin credentials.  Map Rancher failures to typed service errors and
  ensure the HTTP client and token-file handle are closed on shutdown.
- **Value:** Implements the product’s core automation and preserves the
  namespace-only security model.
- **Assignee:** BE1; BE2 pairs on API shape and error cases.
- **Priority / effort:** Critical / 8 points (about 2 days).
- **Acceptance criteria:** Service creates all five required Rancher objects in
  order; generated names satisfy DNS-1123 and are unique; namespace is linked
  to the created project; binding uses only `project-member`; generated
  kubeconfig contains a sandbox token, configured host port, and sandbox
  namespace context; admin token never appears in result/logging; readiness,
  timeout, and non-2xx responses produce safe errors; actual Rancher API
  uncertainties are verified against the selected image or explicitly reported.
- **Dependencies:** PM-01; DEVOPS-01 supplies the runtime/token contract for
  full-stack verification.
- **Locations:** `backend/src/clients/` (or the approved equivalent),
  `backend/src/services/`, `backend/src/infra/` or `backend/src/core/`,
  `docs/rancher-api.md`.
- **Definition of Done:** Unit/service tests cover success and partial failure;
  no FastAPI imports in services; Ruff passes; implementation is reviewed by
  BE2 and checked against the ADR.

### BE2-01 — Expose the sandbox API contract and error mapping

- **Description:** Replace the example route registration with a sandbox router
  under the agreed public prefix (documented target is `/api/sandboxes`, while
  the existing app uses `/api/v1`; PM-01 must resolve this).  Define strict
  Pydantic response models, invoke BE1’s service, return safe status values,
  and translate validation, Rancher readiness, conflict, and upstream errors
  into stable HTTP responses.  Do not return admin settings, passwords, or
  internal Rancher responses.
- **Value:** Gives frontend and e2e work a stable contract and makes failures
  understandable to users instead of exposing implementation details.
- **Assignee:** BE2; BE1 supports service dependency injection.
- **Priority / effort:** Critical / 5 points (about 1 day).
- **Acceptance criteria:** POST with no body creates a sandbox request; success
  response contains exactly the approved public fields; malformed/upstream
  failures have documented status and safe messages; OpenAPI shows the final
  contract; admin token/password are absent from responses; route is registered
  in `backend/src/api/router.py`.
- **Dependencies:** PM-01 and BE1-01’s service interface.
- **Locations:** `backend/src/api/router.py`, new `backend/src/api/endpoints/`
  or approved API module, Pydantic schemas, `backend/src/services/`.
- **Definition of Done:** Handler tests pass, API review confirms no business
  logic in the handler, and frontend receives a versioned example payload.

### FE-01 — Build create-result-download UI

- **Description:** Replace `NuxtWelcome` with a focused page containing a
  Create Sandbox button, disabled/loading state, success result, failure state,
  kubeconfig download, and safe display of endpoint/namespace/status.  Call
  only the portal/backend relative `/api` URL; never call Rancher directly.
  Make clear that the kubeconfig is sensitive and is shown/downloaded once in
  the UI flow.  Handle repeated clicks and malformed responses.
- **Value:** Completes the user-facing MVP path without coupling the browser to
  Rancher or exposing server-only credentials.
- **Assignee:** FE; BE2 supplies contract examples and reviews integration.
- **Priority / effort:** High / 5 points (about 1–1.5 days).
- **Acceptance criteria:** Button issues one backend request; loading prevents
  duplicate submissions; success renders namespace/status/endpoint; download
  creates a correctly named YAML file from the returned kubeconfig; error is
  visible and retryable; no Rancher URL or admin secret appears in frontend
  source/network calls; layout is usable on a narrow viewport.
- **Dependencies:** PM-01 and BE2-01 contract; can begin with a fixture before
  backend is ready.
- **Locations:** `frontend/app/app.vue`, new Nuxt components/composables,
  `frontend/nuxt.config.ts`, portal proxy configuration.
- **Definition of Done:** TypeScript/build checks pass; FE/BE review confirms
  relative API routing and no secret logging; manual acceptance performed via
  portal URL.

### QA-01 — Add mocked backend and real-stack smoke coverage

- **Description:** Create deterministic `respx`/HTTP-mocked tests for the
  Rancher call sequence, response mapping, security-sensitive kubeconfig
  rewriting, and failure paths.  Add a real-stack smoke test that starts from
  the Compose profile, creates one sandbox, checks the response does not expose
  admin secrets, and verifies positive namespace access plus `Forbidden` for
  cluster namespace listing.  Ensure test output redacts kubeconfig/token.
- **Value:** Proves the most important product and security behavior and stops
  a green unit suite from masking a broken Compose integration.
- **Assignee:** BE2 (owner); DEVOPS owns test service wiring; FE supports a
  browser/manual smoke checklist.
- **Priority / effort:** Critical / 5 points (about 1–1.5 days, distributed).
- **Acceptance criteria:** Backend tests run without Rancher; mocked tests cover
  every documented Rancher operation and at least one upstream failure; smoke
  test runs against `http://portal` from the documented Compose profile; a
  returned kubeconfig can create/read a workload only in its namespace and
  `kubectl get namespaces` is forbidden; secrets are not printed or snapshotted.
- **Dependencies:** BE1-01, BE2-01, DEVOPS-01; test scaffolding can start in
  parallel.
- **Locations:** `backend/tests/`, `tests/e2e/`, `docker-compose.yaml`,
  `docs/case.md`, `.github/workflows/ci.yml`.
- **Definition of Done:** Tests are repeatable from clean containers, pass in
  CI/profile commands, and results are reviewed by the PM against the demo
  checklist.

### DEVOPS-02 — Make quality checks executable in Compose/CI

- **Description:** Add or reconcile `backend-tests` and `frontend-tests`
  Compose profiles, pin/verify commands for Ruff, pytest, frontend build/
  TypeScript/lint/format checks, and update CI to run the same commands.  Do
  not broaden this into a dependency upgrade project.
- **Value:** Converts the documented quality bar and currently untracked CI
  intent into repeatable gates on a host with Docker only.
- **Assignee:** DEVOPS; FE owns frontend command choices, BE2 owns backend
  command choices.
- **Priority / effort:** High / 3 points (about 0.5–1 day).
- **Acceptance criteria:** Each documented test command resolves to a defined
  service and exits nonzero on failure; backend lint/tests and frontend
  build/type checks pass; CI uses the checked-in Compose/test contract; test
  services do not require host Python or Node.
- **Dependencies:** DEVOPS-01; BE2/FE test files may land incrementally.
- **Locations:** `docker-compose.yaml`, `backend/` Docker/test files,
  `frontend/package.json`, `.github/workflows/ci.yml`.
- **Definition of Done:** CI is green on the integration branch and command
  names in README/AGENTS are accurate.

### PM-02 — Accept the demo and update operational documentation

- **Description:** Run the clean-volume demo, record actual Rancher API
  responses/limitations, update README addresses and current-state table, and
  document troubleshooting for startup, TLS, port overrides, reset, and
  kubeconfig handling.  Prepare the sprint review script and explicitly list
  deferred features.
- **Value:** Prevents target-state documentation from being mistaken for a
  working system and leaves the next team with reproducible instructions.
- **Assignee:** PM; all engineers provide evidence and review relevant sections.
- **Priority / effort:** High / 2 points (about 3–4 hours).
- **Acceptance criteria:** README’s service table and commands match the
  delivered Compose stack; `docs/rancher-api.md` marks verified versus
  unverified calls; demo steps include positive and negative RBAC checks;
  secrets are absent from screenshots/log excerpts; known limitations and
  next-sprint candidates are recorded.
- **Dependencies:** DEVOPS-01, BE1-01, BE2-01, QA-01.
- **Locations:** `README.md`, `docs/rancher-api.md`, `docs/case.md`, ADRs,
  `.env.example`.
- **Definition of Done:** PM signs acceptance with BE/DEVOPS review and the
  documented clean-volume demo has been completed.

## 8. Team Assignment Overview

| Team member | Primary commitment | Supporting work | Load guidance |
| --- | --- | --- | --- |
| **FE** | FE-01 (5) | QA-01 manual UI checks; DEVOPS-02 frontend commands | Start with a mocked payload so backend integration does not block UI |
| **BE1** | BE1-01 (8) | DEVOPS-01 token/lifecycle review; BE2-01 interface pairing | Focus on Rancher API correctness and security, not a second API design |
| **BE2** | BE2-01 (5), QA-01 (5) | BE1-01 pairing; DEVOPS-02 backend commands | Own contract and test seam; raise Rancher uncertainties early |
| **DEVOPS** | DEVOPS-01 (8), DEVOPS-02 (3) | QA-01 test service and clean-volume run | Integrate branch artifacts rather than merge all branches unchanged |
| **PM** | PM-01 (2), PM-02 (2) | Acceptance decisions, daily dependency removal, review preparation | Keep decisions time-boxed; do not become an implementation bottleneck |

The nominal point allocation is BE1 8, BE2 10, FE 5, DEVOPS 11, and PM 4.
The backend and DevOps loads are intentionally heavier because the project’s
critical path is Rancher/Compose integration.  FE-01 can be reduced to a
functional rather than polished UI, and DEVOPS-02 can be partially deferred if
the real-stack acceptance test is at risk.

## 9. Task Dependencies and Suggested Execution Order

```mermaid
flowchart LR
  PM1[PM-01 contract/base] --> D1[DEVOPS-01 Compose runtime]
  PM1 --> B1[BE1-01 Rancher orchestration]
  PM1 --> B2[BE2-01 API contract]
  B1 --> B2
  B2 --> FE[FE-01 portal UI]
  B1 --> QA[QA-01 mocked + smoke]
  B2 --> QA
  D1 --> QA
  FE --> QA
  D1 --> D2[DEVOPS-02 CI/test profiles]
  QA --> PM2[PM-02 acceptance/docs]
```

Suggested sequencing:

1. Monday morning: PM-01 freezes the base, route, response, Rancher image,
   token contract, and API uncertainties.
2. Monday: BE1 and BE2 define interfaces and mocked fixtures in parallel;
   DEVOPS ports the runtime skeleton; FE starts from the approved response
   fixture.
3. Tuesday: BE1 completes the core call sequence; BE2 wires API validation and
   safe errors; DEVOPS brings backend/init/portal up; FE implements loading and
   success states.
4. Wednesday: first integration on a clean volume.  Stop feature expansion and
   resolve actual Rancher responses, readiness, TLS, and endpoint rewriting.
5. Thursday: QA-01 runs the full smoke path; DEVOPS-02 closes Compose/CI gaps;
   FE completes download/error behavior; all work receives review.
6. Friday: fix only release-blocking defects, run clean-volume demo, update
   docs, and conduct acceptance/review.  Defer polish or secondary features.

## 10. Suggested Day-by-Day Sprint Plan (Monday–Friday)

### Monday — Align and de-risk

- PM: conduct planning, choose integration base, resolve route/version/token
  decisions, and publish acceptance checklist.
- BE1/BE2: agree domain result and client interfaces; convert Rancher notes into
  mocked fixtures; identify exact live API checks.
- DEVOPS: compare branch Compose changes and create the service/volume/health
  dependency plan without merging unreviewed secrets.
- FE: replace starter assumptions with a fixture-driven page skeleton.
- Exit condition: PM-01 accepted; all engineers can work in parallel against
  one contract.

### Tuesday — Implement the vertical slice pieces

- BE1: implement project, namespace, user, binding, login, kubeconfig flow and
  safe error boundaries.
- BE2: implement API schemas/router and initial mocked tests.
- DEVOPS: build backend/init/portal images and token handoff; ensure backend is
  not publicly exposed.
- FE: add request/loading/error/success states and download behavior.
- Exit condition: mocked backend path is green; Compose images build.

### Wednesday — First real integration

- Run from `docker compose down -v` and rebuild.  Validate Rancher readiness,
  namespace payload, binding field, kubeconfig endpoint, and token identity.
- BE1 fixes only verified integration failures; BE2 maps them safely; DEVOPS
  fixes dependency/health/volume behavior; FE integrates the actual response.
- PM records actual responses in `docs/rancher-api.md` and makes fast decisions
  on any documented uncertainty.
- Exit condition: one sandbox can be created from the API, or a named blocker
  with response evidence exists by end of day.

### Thursday — Security and quality gate

- QA-01 runs positive namespace workload and negative cluster namespace checks.
- DEVOPS wires backend/frontend test services and CI; BE2 adds failure and
  redaction coverage; FE runs type/build checks and verifies no direct Rancher
  request; BE1 reviews RBAC and secret handling.
- Exit condition: release-blocking tests pass in containers; any cut is
  explicitly recorded.

### Friday — Stabilize and accept

- Fix only failures affecting startup, creation, kubeconfig, RBAC isolation,
  secret safety, or documented commands.
- Run clean-volume demo twice if time permits, including non-default portal and
  Rancher ports where supported.
- PM-02 updates docs and leads review; team holds retrospective and identifies
  next-sprint backlog.
- Exit condition: Sprint Goal accepted or transparently failed with evidence,
  blockers, and a re-planned next step.

## 11. Risks, Blockers, and Mitigation Strategies

| Risk/blocker | Probability / impact | Mitigation and trigger |
| --- | --- | --- |
| Rancher API payload differs from research | High / Critical | Verify against the selected image on Wednesday; keep `respx` fixtures; never widen RBAC without evidence |
| Branches have incompatible Compose/package layouts | High / High | PM-01 selects one base; port commits selectively and review one integration PR |
| Rancher startup exceeds sprint test time | High / High | Use health checks, `start_period`, cached Docker images where allowed, and run a clean-volume startup early Tuesday |
| Self-signed TLS breaks internal/host clients | Medium / High | Keep insecure verification local-only, distinguish internal URL from host URL, test `${RANCHER_PORT}` override |
| Partial creation leaves orphan Rancher objects | Medium / High | Return safe failure, log only correlation-safe metadata, document reset behavior; schedule full compensating cleanup after MVP |
| Token/password leaks through logs or UI | Medium / Critical | Redaction review, no full response logging, secret scans, and explicit QA assertion |
| Missing test tooling expands scope | High / Medium | Prioritize mocked backend + one real smoke; defer broad frontend visual tests if needed |
| Frontend is blocked by backend contract | Medium / Medium | FE uses fixture first; BE2 publishes example response Monday |
| Resource exhaustion on developer Docker hosts | Medium / High | Confirm 6–8 GB requirement, document cleanup, use one shared integration environment, and avoid parallel Rancher stacks |
| Current untracked tests/CI conflict with implementation | Medium / Medium | Review ownership and either adopt, revise, or leave them uncommitted; do not assume they are baseline |

## 12. Sprint Definition of Done

A task is done only when its acceptance criteria are met and the change is
reviewed.  The sprint increment is done when all of the following are true:

- `docker compose up --build` is the only host setup command for the demo;
- portal, backend, Rancher, init, and required proxy dependencies have healthy,
  understandable startup behavior;
- portal UI creates a sandbox through the backend and does not call Rancher;
- API response contains only the approved public sandbox fields;
- kubeconfig uses the configured host-visible Rancher endpoint and sandbox
  credentials, not an admin credential;
- a user can work in its assigned namespace and receives `Forbidden` for
  cluster namespace listing/other namespace access as defined by the MVP;
- admin password/token, sandbox password, and full kubeconfig are not in logs,
  CI output, snapshots, or frontend source;
- mocked backend tests pass without a running Rancher;
- the Compose test profile runs backend checks, frontend build/type checks, and
  the real-stack smoke test (or an explicitly documented blocker is accepted);
- Ruff and applicable frontend checks pass in containers;
- `docker compose down -v` returns the environment to a clean state;
- README, `.env.example`, Rancher API notes, and troubleshooting describe the
  actual delivered behavior, with uncertainty marked ⚠️;
- code review, security review, PM acceptance, and a clean-volume demo are
  complete.

## 13. Recommendations for the Next Sprint

Prioritize the following only after this sprint’s vertical slice is stable:

1. **Compensating cleanup and sandbox lifecycle:** delete project, namespace,
   user, bindings, and tokens safely after failed creation; then add explicit
   sandbox deletion and TTL policy.
2. **Least privilege:** replace the backend admin token with a narrowly scoped
   service identity and document the exact Rancher permissions.
3. **Resource protection:** add project quotas/limits and test noisy-neighbor
   behavior before broadening access.
4. **Operational visibility:** structured redacted logs, correlation IDs,
   health/readiness semantics, and basic metrics without exposing secrets.
5. **Security hardening:** portal authentication, proper CA/TLS instead of
   local-only `insecure-skip-tls-verify`, secret rotation, and container user
   hardening.
6. **Frontend quality:** accessibility review, clearer one-time credential
   handling, retry UX, and component/Vitest coverage.
7. **Branch hygiene:** integrate useful branch work into the primary line,
   close or explicitly abandon duplicate branches, and keep one authoritative
   Compose/API contract.

Do not add a database merely to track sandbox state unless the product changes
the current Rancher-label decision.  Do not create a cluster per sandbox; that
would violate the accepted MVP model and the Docker resource constraint.
