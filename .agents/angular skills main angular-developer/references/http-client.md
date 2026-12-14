# HTTP Communication with HttpClient and API Clients

Use Angular's `HttpClient` for backend communication. Separate HTTP requests from business logic using **API Clients and Services**.

## Architecture

Follow this communication pattern:

```text
Smart Component
    ↓ Dispatch Action
NgRx Effect
    ↓
Domain Service
    ↓
Domain API Client
    ↓
Angular HttpClient
    ↓
Backend API
```

Responses flow back through NgRx Effects, Actions, Reducers, and Selectors.

### Responsibilities

**API Clients**
- Own backend HTTP communication.
- Define endpoint URLs, HTTP methods, query parameters, and request bodies.
- Return typed `Observable` responses using shared DTOs.
- Handle API-specific response mapping when necessary.
- Do not manage NgRx state or application business logic.

**Domain Services**
- Contain application business logic.
- Coordinate multiple API client operations when necessary.
- Perform domain-specific transformations and calculations.
- Inject API clients rather than `HttpClient`.
- Do not directly dispatch NgRx actions.

**NgRx Effects**
- Listen for dispatched actions.
- Invoke domain services.
- Map responses into success and failure actions.
- Handle asynchronous orchestration and errors.
- Never contain raw HTTP endpoint definitions.

**Components**
- Dispatch actions to request data or trigger mutations.
- Read state through NgRx selectors.
- Do not call API clients directly when the operation is managed by NgRx.
- Keep presentational components independent of HTTP and NgRx when possible.

## Folder Structure

Organize API clients, services, and DTOs by backend domain.

```text
src/app/
├── project/
│   ├── project.providers.ts
│   └── store/
│       ├── project.actions.ts
│       ├── project.effects.ts
│       ├── project.reducer.ts
│       └── project.selectors.ts
│
├── diagnosis/
│   ├── diagnosis.providers.ts
│   └── store/
│
└── shared/
    └── data-access/
        ├── project/
        │   ├── project-api.client.ts
        │   ├── project.service.ts
        │   └── project.types.ts
        │
        └── diagnosis/
            ├── diagnosis-api.client.ts
            ├── diagnosis.service.ts
            └── diagnosis.types.ts
```

- API request/response DTOs belong in `shared/data-access/<domain>/`.
- NgRx state interfaces remain within their owning domain.
- UI-specific models belong near their consuming components.
- Reuse existing clients rather than duplicating backend calls across features.
- Avoid creating Angular NgModules solely to share services.

## Dependency Injection

API Clients and Services should use `providedIn: 'root'` so they can be injected throughout the application without repeated provider registration.

```ts
@Injectable({ providedIn: 'root' })
export class ProjectApiClient {
  private readonly http = inject(HttpClient);
}
```

```ts
@Injectable({ providedIn: 'root' })
export class ProjectService {
  private readonly api = inject(ProjectApiClient);
}
```

Domain provider functions should register NgRx state and effects, not root-provided services and clients.

```ts
export function provideProjectDomain(): EnvironmentProviders {
  return makeEnvironmentProviders([
    provideState(projectDetailsFeature),
    provideEffects(ProjectDetailsEffects),
  ]);
}
```

Register the domain provider at the appropriate parent route.

Descendant routes can access the registered NgRx feature state through selectors and actions.

## HttpClient Setup

Use the application's existing HTTP configuration.

In Angular v21 and later, `HttpClient` is available for injection by default. Use `provideHttpClient(...)` when configuring interceptors or other HTTP features.

```ts
import { provideHttpClient, withInterceptors } from '@angular/common/http';

export const appConfig = {
  providers: [
    provideHttpClient(
      withInterceptors([authInterceptor])
    ),
  ],
};
```

- Prefer functional interceptors.
- Configure shared interceptors centrally.
- Avoid configuring duplicate HTTP providers unnecessarily.
- Use `withRequestsMadeViaParent()` when child injectors need to delegate requests to the parent HTTP chain.
- Follow the installed Angular version's HTTP configuration requirements.

## API Client Implementation

All direct backend HTTP requests should be implemented inside API client classes.

```ts
import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { ProjectContextResponse } from './project.types';

@Injectable({ providedIn: 'root' })
export class ProjectApiClient {
  private readonly http = inject(HttpClient);

  getContext(
    projectId: string
  ): Observable<ProjectContextResponse> {
    return this.http.get<ProjectContextResponse>(
      `/api/v1/projects/${encodeURIComponent(projectId)}/context`
    );
  }
}
```

### API Client Rules

- Use Angular `HttpClient` for requests.
- Return typed `Observable` results.
- Keep endpoint URLs inside API clients.
- Reuse request/response DTOs.
- Use interceptors for shared HTTP concerns such as authentication.
- Do not inject NgRx Store into API clients.
- Do not perform application-specific business logic inside API clients.
- Use configured API base URLs rather than hardcoding deployment hostnames.

## Service Implementation

Services use API clients to implement domain operations.

```ts
import { Injectable, inject } from '@angular/core';
import { map } from 'rxjs';

import { ProjectApiClient } from './project-api.client';

@Injectable({ providedIn: 'root' })
export class ProjectService {
  private readonly api = inject(ProjectApiClient);

  getArchitecture(projectId: string) {
    return this.api.getContext(projectId).pipe(
      map(context => ({
        nodes: context.components,
        edges: context.relationships,
      }))
    );
  }

  getContext(projectId: string) {
    return this.api.getContext(projectId);
  }
}
```

### Service Rules

- Keep business logic and transformations in services.
- Services can coordinate operations across multiple API clients.
- Services should not manage NgRx state directly.
- Do not duplicate HTTP endpoint implementations in services.
- Do not add business logic to API clients.
- Avoid unnecessary pass-through methods unless required by established architectural conventions.

## NgRx Integration

Effects handle asynchronous operations by calling services.

```ts
@Injectable()
export class ProjectDetailsEffects {
  private readonly actions$ = inject(Actions);
  private readonly projectService = inject(ProjectService);

  readonly loadContext$ = createEffect(() =>
    this.actions$.pipe(
      ofType(ProjectDetailsActions.loadContext),
      switchMap(({ projectId }) =>
        this.projectService.getContext(projectId).pipe(
          map(context =>
            ProjectDetailsActions.loadContextSuccess({
              context,
            })
          ),
          catchError(error =>
            of(ProjectDetailsActions.loadContextFailure({
              error: error.message,
            }))
          )
        )
      )
    )
  );
}
```

### NgRx Rules

- Smart components dispatch actions.
- Effects call services rather than implementing HTTP requests.
- Reducers update state through pure functions.
- Selectors expose stored or derived application data.
- Use `switchMap` for requests where newer selections should cancel older ones.
- Choose `concatMap`, `exhaustMap`, or `mergeMap` when their concurrency behavior is more appropriate.
- Handle loading, success, and failure states.
- Do not manually subscribe inside effects.
- Avoid duplicate requests when data is already available and valid.

## Sharing Data Across Domains

Stores remain inside their owning domain folders.

When multiple routes require Project state, register the Project feature at a shared parent route.

```text
/projects/:projectId
    ├── Overview
    ├── Predeployment Diagnoses
    └── Settings
```

All child routes can read the registered Project state through selectors.

- The Project domain owns Project state.
- The Diagnosis domain owns Diagnosis state.
- Diagnosis can import Project selectors and actions.
- Avoid circular dependencies between domains.
- Keep shared clients and services independent of feature stores.
- Register feature state through domain-specific provider functions.

## HTTP Request Behavior

- `HttpClient` returns cold Observables; requests execute upon subscription.
- Multiple subscriptions can result in multiple backend requests.
- NgRx Effects subscribe to their returned streams automatically.
- Use typed request and response DTOs.
- TypeScript generic response types do not validate runtime JSON.
- Validate untrusted API responses when necessary.
- `HttpHeaders` and `HttpParams` are immutable.
- Handle failures through `HttpErrorResponse`.
- Network and timeout failures commonly have status `0`.
- Use `async` pipes or signals for component state consumption, especially with NgRx selectors.

## Interceptors

Use functional interceptors for cross-cutting HTTP behavior.

```ts
import { HttpRequest, HttpHandlerFn } from '@angular/common/http';

export function authInterceptor(
  req: HttpRequest<unknown>,
  next: HttpHandlerFn
) {
  return next(req);
}
```

- Authentication headers should be added through the configured authentication interceptor.
- Interceptors run in their configured order.
- Clone requests before modifying headers or options.
- Use `HttpContextToken` for request-specific interceptor metadata.
- Avoid modifying request bodies in place.

## Security

- Never hardcode authentication tokens.
- Use the existing authentication integration and HTTP interceptors.
- Preserve Angular's XSRF protections where applicable.
- Ensure backend authorization is enforced independently of frontend route guards.
- Never assume a user can access a project merely because they know its project ID.
- Avoid logging sensitive authentication headers or credentials.

## httpResource

Angular's `httpResource` is suitable for signal-driven HTTP reads, but Garage uses NgRx for domain-level asynchronous state management.

**For NgRx-managed data:**
- Prefer Actions → Effects → Services → API Clients.
- Avoid independently fetching the same data through `httpResource`.
- Use NgRx selectors to expose reactive state to components.

Use `httpResource` only for isolated UI data where NgRx state management is unnecessary and where it fits the existing architecture.

For mutations, use `HttpClient` through API clients.

## General Principles

1. Maintain domain ownership.
2. Reuse API clients and services across domains.
3. Keep HTTP requests separate from business logic.
4. Use NgRx Effects for state-driven asynchronous work.
5. Keep API DTOs in shared data-access.
6. Register feature stores with domain-level providers.
7. Prefer Angular dependency injection over manually constructing dependencies.
8. Keep components focused on presentation and user interaction.
9. Avoid introducing duplicate API requests or unnecessary abstraction.
10. Follow existing project conventions when integrating new functionality.
