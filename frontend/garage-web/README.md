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
`http://127.0.0.1:8080` using `proxy.conf.json`. Requests keep their original path,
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
