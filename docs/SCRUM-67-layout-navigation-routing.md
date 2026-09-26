# SCRUM-67: Application Layout, Navigation, and Routing

## Overview

**Branch:** `SCRUM-67Implementtheapplicationlayout,navigation,androuting`  
**Goal:** Create a maintainable application shell, improve navigation across screen sizes, organize Angular routes, and verify routing behavior with automated tests.

I completed this work in five steps. The first four steps implemented and tested the feature. The fifth step was a final quality check and did not change application code.

## Outcome at a Glance

| Area               | Before                                                       | After                                                                              |
| ------------------ | ------------------------------------------------------------ | ---------------------------------------------------------------------------------- |
| Application shell  | Header markup, state, and styles lived in the root component | Header is an independent standalone `SiteHeader` component                         |
| Mobile navigation  | Links were hidden with an `href`-based CSS selector          | Accessible menu button exposes all navigation links                                |
| Active navigation  | Only Projects had a basic active style                       | Product, Projects, About, Profile, and Dashboard have route-aware states           |
| Route organization | Project and user routes were listed individually             | Routes are grouped by the `projects` and `user` domains                            |
| Unknown URLs       | Redirected silently to Projects                              | Display a dedicated lazy-loaded 404 page                                           |
| Route verification | Only two root-component tests existed                        | Eleven tests cover the shell, navigation, routes, parameters, titles, and fallback |

## Architecture Change

```text
Before
App
├── announcement state and markup
├── header and navigation markup
├── header and responsive styles
└── RouterOutlet

After
App
├── Skip link
├── SiteHeader
│   ├── Announcement
│   ├── Desktop navigation
│   ├── Accessible mobile menu
│   └── Active-link behavior
└── RouterOutlet
    ├── Landing
    ├── Projects
    │   ├── Project list
    │   ├── Create project
    │   └── Project details
    ├── User
    │   ├── Register
    │   ├── Profile
    │   └── Preferences
    └── Not found
```

## Work Completed

### Step 1: Extract the Application Layout

I moved the announcement bar, primary header, navigation markup, decorative bird state, responsive styling, and router imports out of the root component and into a standalone `SiteHeader` component.

The root application component is now focused on three responsibilities:

1. Providing the accessibility skip link.
2. Rendering the site header.
3. Rendering the active route through `RouterOutlet`.

This makes the shell easier to understand, maintain, and test without changing the existing visual design.

### Step 2: Improve Navigation

I replaced the previous mobile behavior, which hid selected anchors through an `href` CSS selector, with an explicit mobile navigation menu.

The navigation now includes:

- A menu button with `aria-controls`, a descriptive label, and `aria-expanded`.
- Access to Product, Projects, About, and Profile on small screens.
- Menu closing after a navigation choice.
- Menu closing when the user presses Escape.
- Active styling and `aria-current="page"` for the current destination.
- Exact fragment matching so Product and About are active only for their corresponding landing-page sections.
- Active states for Profile and Dashboard.

### Step 3: Organize Application Routes

I reorganized the route configuration around the existing bounded contexts:

```text
/
├── projects
│   ├── ""          -> project list
│   ├── new         -> create project
│   └── :projectId  -> project details
├── user
│   ├── register
│   ├── profile
│   └── preferences
└── **              -> not-found page
```

The static `projects/new` route is defined before `projects/:projectId`. This ensures Angular treats `new` as the create page rather than as a project ID.

All pages remain lazy-loaded. I also replaced the wildcard redirect with a dedicated 404 page. An invalid address now stays visible, explains the problem, and gives the user links to Home and Projects.

### Step 4: Add Automated Tests

I added routing tests with Angular's `RouterTestingHarness` and extended the root-component navigation test.

The tests verify:

- The landing page renders at `/`.
- The project list renders at `/projects`.
- `/projects/new` selects the create page instead of the dynamic ID route.
- A project ID is passed to the project-details page.
- Registration, profile, and preferences routes render correctly.
- Unknown URLs remain unchanged and render the not-found page.
- Every tested route sets the expected browser title.
- The mobile menu opens and closes with Escape.

The final suite contains **11 passing tests across 2 test files**.

### Step 5: Final Quality Check

Step 5 was verification only; it introduced no source-code changes.

I completed the following checks:

- Prettier formatting check on every file changed by SCRUM-67.
- Full Angular test suite.
- Git whitespace-error check.
- Angular production build using the repository's required Node 24 environment.
- Final working-tree review.

All required checks passed.

## Blockers and Resolutions

| Blocker                                                                      | Impact                                                                   | Resolution                                                                                                                     |
| ---------------------------------------------------------------------------- | ------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------ |
| The repository did not have a root `AGENTS.md`                               | The frontend-specific development rules were not immediately visible     | I located and followed `frontend/garage-web/.agents/skills/garage-angular/SKILL.md`                                            |
| The first Angular generator path included an extra `app` segment             | It generated an empty component under `src/app/app/layout`               | I removed only those newly generated files and regenerated the component at `src/app/layout/site-header` before implementation |
| The shell initially used Node 23.9.0, while the project pins Node 24         | Angular warned that the active odd-numbered Node release was unsupported | I used the locally installed Node 24.12.0 for verification                                                                     |
| Angular production builds exited with code 134 inside the restricted sandbox | The optimizer stopped without a compiler error                           | I reran the same build outside the sandbox with Node 24; it completed successfully                                             |
| `landing.scss` exceeds the Angular component-style budget                    | Production builds finish with a warning                                  | I documented it as an existing, non-blocking warning because the landing-page stylesheet was outside SCRUM-67's scope          |

## Files Changed

### Application shell and navigation

- `frontend/garage-web/src/app/app.ts`
- `frontend/garage-web/src/app/app.html`
- `frontend/garage-web/src/app/app.scss`
- `frontend/garage-web/src/app/layout/site-header/site-header.ts`
- `frontend/garage-web/src/app/layout/site-header/site-header.html`
- `frontend/garage-web/src/app/layout/site-header/site-header.scss`

### Routing and fallback page

- `frontend/garage-web/src/app/routing/app.routes.ts`
- `frontend/garage-web/src/app/routing/not-found/not-found.ts`
- `frontend/garage-web/src/app/routing/not-found/not-found.html`
- `frontend/garage-web/src/app/routing/not-found/not-found.scss`

### Tests

- `frontend/garage-web/src/app/app.spec.ts`
- `frontend/garage-web/src/app/routing/app.routes.spec.ts`

## Branch Evidence

Compared with the preceding landing-page commit (`ef9e462`), the SCRUM-67 branch contains:

- **4 commits**
- **12 changed files**
- **712 additions**
- **318 deletions**

The branch commits are:

1. `bc61eb4` — extracted the application header and layout.
2. `d4ccf7f` — improved responsive navigation and active states.
3. `43c98f9` — reorganized routes and added the not-found page.
4. `3082e53` — added navigation and routing tests.

## Verification Results

| Check                        | Result                                                      |
| ---------------------------- | ----------------------------------------------------------- |
| Prettier                     | Passed                                                      |
| Unit and routing tests       | 11 passed                                                   |
| Test files                   | 2 passed                                                    |
| Production build             | Passed                                                      |
| Lazy-loaded not-found bundle | Confirmed                                                   |
| Git whitespace check         | Passed                                                      |
| Known warning                | `landing.scss` is 3.19 kB above its configured style budget |

## My Contribution

I refactored the existing application shell into a focused standalone header component while preserving the established Garage design. I implemented accessible desktop and mobile navigation, added route-aware active states, grouped routes by project and user domains, and introduced a useful 404 experience instead of silently redirecting invalid URLs.

I also created automated coverage for the route hierarchy, dynamic project IDs, create-route precedence, page titles, wildcard handling, and mobile-menu behavior. Finally, I verified formatting, all tests, and the production build in the project's required Node 24 environment.

## Follow-up Work

- Reduce or split `landing.scss` if the team wants a warning-free production build.
- Consider closing the mobile menu when focus moves outside it.
- Add authentication guards to user and project routes when authentication is connected.
- Add end-to-end tests when the team introduces a browser-testing framework.
