---
name: garage-angular
description: Angular development guidelines for the Garage frontend. Use when creating or modifying Angular components, services, routes, domain models, state, or frontend architecture.
---

# Garage Angular Development

Garage is an Angular application for diagnosing bottlenecks in distributed and microservice-based systems.

## Technology

- Angular 21
- TypeScript
- SCSS
- Standalone Angular components
- Angular Router

## Architecture

Organize application code by domain / bounded context.

src/app/
├── core/
├── shared/
├── user/
└── project/

### Core

Application-wide infrastructure belongs in:

src/app/core/

Examples:
- authentication
- HTTP interceptors
- application-wide services
- guards

Do not put feature-specific code in core.

### Shared

Domain-agnostic reusable code belongs in:

src/app/shared/

Structure:

shared/
├── components/
│   └── ui/
├── utils/
└── types/

Examples include generic buttons, inputs, cards, loading indicators,
utility functions, and types genuinely shared by multiple domains.

Do not place User-specific or Project-specific logic here.

### User Domain

User-related functionality belongs in:

src/app/user/

Features include:

user/
├── shared/
├── register-user/
├── user-profile/
├── user-preferences/
└── store/

Code shared only by User features belongs in user/shared/.

Keep feature-specific components and services inside their feature.

### Project Domain

Project-related functionality belongs in:

src/app/project/

Features include:

project/
├── shared/
├── create-project/
├── project-details/
└── store/

Code shared only by Project features belongs in project/shared/.

## Angular Components

Use Angular standalone components.

Generate components using Angular CLI:

npx ng generate component <path>

Do not manually create component boilerplate when Angular CLI can generate it.

Keep components focused on presentation and user interaction.

Avoid putting HTTP/API logic directly inside UI components.

## Services

Generate services using:

npx ng generate service <path>

Services should contain reusable application logic and API communication.

Feature-specific services should remain inside their feature.

Domain-wide services may live inside that domain's shared directory.

## Types and Models

Use TypeScript interfaces or types for API and domain data.

Generate interfaces when appropriate using:

npx ng generate interface <path>

Do not use `any` unless there is a specific reason.

## Routing

Application-level routes are defined through:

src/app/app.routes.ts

Use Angular Router for application navigation.

Feature routes should correspond to their domain and feature.

## State Management

Do not introduce NgRx or another external state-management library
unless the team has explicitly decided to use it.

Prefer Angular's built-in state mechanisms for simple local state.

If centralized domain state becomes necessary, keep it inside the
domain's store directory.

## API Communication

Frontend components should not directly implement backend communication.

Preferred flow:

Component
  -> Service
  -> HTTP Client
  -> Garage API Gateway

Keep API concerns separated from presentation concerns.

## Code Generation

Prefer Angular CLI generators:

npx ng generate component <name>
npx ng generate service <name>
npx ng generate interface <name>
npx ng generate guard <name>
npx ng generate interceptor <name>

After generation, modify the generated files for Garage's requirements.

## General Rules

- Follow the existing Garage architecture.
- Keep features inside their owning domain.
- Prefer small focused components.
- Avoid duplicated code.
- Keep domain boundaries clear.
- Use descriptive TypeScript names.
- Do not create abstractions until they are actually needed.
- Do not introduce new dependencies without a clear reason.
- Preserve existing tests unless intentionally changing behavior.
- Run the Angular build after meaningful structural changes.