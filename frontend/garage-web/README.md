# Garage Web

The Garage frontend is an Angular standalone-component application organized by
business domain and feature.

## Run locally

The repository pins Node 24 LTS in `.nvmrc`. If you use nvm, then run:

```bash
cd frontend/garage-web
nvm install
nvm use
npm ci
npm start
```

Open `http://localhost:4200`.

For live project data, start the backend from the repository root:

```bash
docker compose -f infrastructure/docker/compose.yml up --build -d
```

The Angular development server forwards `/api/**` requests to the API Gateway at
`http://127.0.0.1:8080` using `proxy.dev-local.json` (the default `dev-local`
configuration). `npm run start:dev-cloud` uses `proxy.dev-cloud.json` instead and
forwards to the shared Azure gateway over HTTPS; see
[docs/development/environments.md](../../docs/development/environments.md).
Requests keep their original path,
so `/api/v1/projects` reaches the gateway's project route. Restart `npm start`
after changing proxy configuration. This proxy applies only to the development
server; production hosting must route `/api` to the deployed gateway separately.

With both servers running, check the complete local request path:

```bash
curl 'http://localhost:4200/api/v1/projects?page=0&size=20'
```

An empty `content` array means the database has no projects. If the gateway is
unavailable, the dashboard displays an error with a retry button.

Other useful commands:

```bash
npm test
npm run build
```

## Diagnosis confirmation

Ordinary API requests time out after 15 seconds. Confirming a diagnosis allows
75 seconds because the server collects repository code before responding (the
repository-fetch budget and gateway response timeout are 60 seconds).
Confirmation POST requests are not automatically retried on network failure.
After a confirmation error, the page reads the saved diagnosis status and resumes
progress/results when the server has already advanced. If the status check also
fails, reopen the diagnosis to check its status before trying confirmation again.

## Source structure

```text
src/
├── app/                  # Bootstrap shell, global routing, and theme
│   ├── routing/
│   └── theme/
├── shared/               # Domain-independent UI, types, and utilities
│   ├── components/ui/
│   ├── types/
│   └── utils/
├── project/              # Project bounded context
│   ├── shared/
│   ├── create-project/
│   │   └── components/
│   ├── project-details/
│   └── store/
└── user/                 # User bounded context
    ├── shared/
    ├── register-user/
    ├── user-profile/
    └── user-preferences/
```

Feature entry points are smart page components. They coordinate feature state
and services, while components below `components/` receive data through inputs
and emit user actions through outputs. Routes lazy-load each feature.

Dependencies should flow in one direction:

```text
feature page -> store / feature services / feature components
store        -> feature services / domain shared
services     -> domain shared
components   -> global shared UI
domain shared -> global shared
global shared -> no domain code
```

Do not import another feature's internal components, services, or store. Promote
truly reusable domain code to that domain's `shared/` folder, and promote only
domain-independent code to the root `shared/` folder.

The current create-project store uses Angular signals so the initial structure
does not depend on a state library. If NgRx is adopted, keep its actions,
reducers, effects, and selectors inside the owning domain's `store/` folder.

## Styling and theme

Shared design tokens are defined as CSS custom properties in
`src/app/theme/_tokens.scss`. They cover the dark/lavender color palette,
Inter UI typography (`--font-size-*`, `--font-weight-*`, and `--line-height-*`),
spacing (`--space-*`), radii (`--radius-*`), and button dimensions. Global
defaults, focus and selection colors, and accessibility helpers are in
`src/styles.scss`.

Opt-in button styles are in `src/app/theme/_buttons.scss`. Add `.btn` with one
visual variant; size modifiers are optional:

```html
<a class="btn btn--primary" routerLink="/projects/new">Create project</a>
<button class="btn btn--secondary" type="button">Cancel</button>
<button class="btn btn--primary btn--sm" type="button">Add item</button>
<button class="btn btn--secondary btn--lg" type="button">Continue</button>
```

Use anchors for navigation and buttons for actions. Native disabled buttons use
`:disabled`; `.btn[aria-disabled='true']` supplies disabled styling for links,
but `aria-disabled` alone does not prevent link activation. Keep disabled
behavior and accessible semantics explicit.

Angular component styles should use the shared custom properties for typography,
colors, spacing, and radii rather than repeating theme values. Keep selectors
and layout rules scoped to the component. Page-specific styles are appropriate
for unique composition or brand treatment (such as the landing hero); use them
for local variations rather than changing global defaults or duplicating shared
tokens. Preserve responsive layouts with component-level responsive rules and
fluid values where needed. Keep keyboard focus visible, respect disabled and
loading states, and avoid removing reduced-motion support.

## Auth0 configuration

The app signs users in with an in-app form through `auth0-js` (`src/core/auth/auth-service.ts`),
not the hosted Universal Login page. `AuthService` exposes `login`, `signUp`, `logout`,
`restoreSession`, `getAccessToken`, and the `user` and `isAuthenticated` signals. Keep Auth0 code in
`src/core/auth/`.

### Environment settings

Set these in `src/environments/environment.ts` and `environment.development.ts`. The client ID and
domain are public identifiers, not secrets. The team is using one shared Auth0 tenant for both
environments for now, so both files should point at the same tenant and Application — not separate
dev/prod tenants.

| Setting            | Meaning                                                                                                                                                                                      |
| ------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `auth0.domain`     | Auth0 tenant domain, or the custom domain (see below)                                                                                                                                        |
| `auth0.clientId`   | Client ID of the Auth0 application                                                                                                                                                           |
| `auth0.audience`   | Identifier of the Auth0 API the access token is issued for. Remove it if no API exists                                                                                                       |
| `auth0.connection` | Name of the Auth0 username/password connection used for sign-in and sign-up. Auth0 hosts these users; Garage has no user database of its own. Defaults to `Username-Password-Authentication` |

### Tenant setup

Create a **Single Page Application** in the Auth0 dashboard, then configure it:

- **Allowed Callback URLs**, **Allowed Logout URLs**, and **Allowed Web Origins**: the app origin,
  for example `http://localhost:4200` for development and the deployed origin for production.
- **Allowed Origins (CORS)**: the same origins.
- **Cross-origin authentication**: enable it for the application. In-app login uses
  `auth0.js` `webAuth.login()`, which depends on it.
- **Connections**: enable the connection named in `auth0.connection` for this application. Auth0
  calls it a "database connection", but the users are stored by Auth0, not in Garage's Postgres.
- **API**: create an API and use its identifier as `auth0.audience` so access tokens are issued
  for the Garage API.

Dashboard labels change over time, so check the current Auth0 documentation for the exact names.

### Custom domain

In-app login and silent session recovery use third-party cookies. Safari's tracking prevention and
some browser settings block them, and login then fails. The fix is an Auth0 custom domain under the
same top-level domain as the app (for example app at `https://garage.example.com` and Auth0 at
`https://login.garage.example.com`). Without one, expect sign-in to work in some browsers and fail
in others. Use the custom domain as `auth0.domain`.

### Behavior to know

- The session is cached in `localStorage` with refresh tokens (`cacheLocation: 'localstorage'`,
  `useRefreshTokens: true` in `src/core/auth/auth.providers.ts`), so a page reload keeps the user
  signed in instead of bouncing them to the sign-in page.
- `/projects` and every route under it require authentication. `authenticatedGuard`
  (`src/core/auth/authenticated.guard.ts`) sends a signed-out visitor to `/login` with a
  `returnUrl` query parameter, and the sign-in page returns them there after Auth0 redirects
  back. Routes outside `/projects` stay public, including `/user/register`.

### API identity

Development and production both send requests to `/api/**`. The Auth0 HTTP interceptor
attaches the bearer token, and the API gateway validates it, resolves the user, and
injects `X-User-Id`. The frontend does not set that header.

### Optional benchmark target

`DiagnosisService.createProjectDiagnosis(projectId, goal, sandbox?)` accepts a
benchmark target matching `contracts/sandbox-target.schema.json`. When supplied,
the API client sends it as `request_payload.sandbox` alongside `goal`. When omitted,
the request contains only the goal. The backend validates target values.
Commands such as `testCommand` are argument arrays; ordinary settings must not
contain credentials. The form described below supplies this optional target.
Benchmark duration, user count, warmup, and run count are handled separately.

### Configure a benchmark in Run diagnosis

Enable **Benchmark this service**, select a linked repository, and optionally
select a saved component. The component list is filtered by repository; selecting
one attaches its component ID and suggests its source folder as the Docker build
folder. Check that suggestion: Docker build folders can differ from source folders.
Manual setup is available without a component ID.

Enter the container port, readiness health path, and correctness-test arguments
(one per line, without shell parsing). Tests must be available inside the built
image and exit with code 0 to pass. Add 1–5 workload requests with method, path,
expected status, traffic weight, and optional JSON body. No credential fields are
provided; use test data and do not include credentials in these values.

For the Garage monorepo sample, use component `slow-orders-api`, build folder
`samples/slow-orders-api`, Dockerfile `Dockerfile`, port `8000`, health `/health`,
and test arguments `python`, `-m`, `unittest`, `-q` on separate lines. Add GET paths
`/customers/17/orders`, `/customers/423/orders`, `/customers/999/orders`, all expecting
200, with weights 3, 2, 1. For a standalone sample repository use build folder `.`.
The repository must already be linked; this form does not link repositories.

Turning benchmarking off omits the target. Switching projects closes and clears
the form. For new benchmark-enabled diagnoses, the backend saves a draft with
30-second measurements, 4 virtual users and 3 runs per variant. Review these
values before confirming. The harness uses a 10-second warmup per variant.
Existing confirmed diagnoses retain their saved workload and run count.

### Benchmark result sources

The result type follows `contracts/diagnosis-result.schema.json`: `sandbox`
identifies real measurements, `simulated` identifies generated test measurements,
and `none` identifies a result without measurements. Tests cover displaying
sandbox run counts, medians, variance and the selected winner, and retaining the
Not measured display with hidden metrics for results without measurements.
These fixture-based UI tests do not replace a live linked-repository benchmark.
