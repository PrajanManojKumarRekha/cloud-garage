import { Routes } from '@angular/router';
import { provideEffects } from '@ngrx/effects';
import { provideState } from '@ngrx/store';

import { provideProjectDomain } from './project.providers';
import { selectedProjectResolver } from './selected-project.resolver';
import { CreateProjectEffects } from './store/create-project/create-project.effects';
import { createProjectFeature } from './store/create-project/create-project.reducer';
import { ProjectListEffects } from './store/project-list/project-list.effects';
import { projectListFeature } from './store/project-list/project-list.reducer';

export const PROJECT_CATALOG_ROUTES: Routes = [
  {
    path: '',
    pathMatch: 'full',
    title: 'Projects | Garage',
    providers: [provideState(projectListFeature), provideEffects(ProjectListEffects)],
    loadComponent: () =>
      import('./project-list/project-list').then((component) => component.ProjectListPage),
  },
  {
    path: 'new',
    title: 'Create project | Garage',
    providers: [provideState(createProjectFeature), provideEffects(CreateProjectEffects)],
    loadComponent: () =>
      import('./create-project/create-project').then((component) => component.CreateProjectPage),
  },
];

export const PROJECT_WORKSPACE_ROUTES: Routes = [
  {
    path: ':projectId',
    providers: [provideProjectDomain()],
    resolve: { projectId: selectedProjectResolver },
    children: [
      {
        path: '',
        pathMatch: 'full',
        title: 'Project details | Garage',
        loadComponent: () =>
          import('./project-details/project-details').then(
            (component) => component.ProjectDetailsPage,
          ),
      },
      {
        path: 'diagnoses',
        loadChildren: () =>
          import('../diagnosis/diagnosis.routes').then((routes) => routes.DIAGNOSIS_ROUTES),
      },
      {
        path: 'settings',
        title: 'Project settings | Garage',
        loadComponent: () =>
          import('./project-settings/project-settings').then(
            (component) => component.ProjectSettingsPage,
          ),
        children: [
          {
            path: '',
            pathMatch: 'full',
            title: 'General settings | Garage',
            loadComponent: () =>
              import('./project-settings/project-settings-general').then(
                (component) => component.ProjectSettingsGeneralPage,
              ),
          },
          {
            path: 'integrations',
            title: 'Integrations | Garage',
            loadComponent: () =>
              import('./project-settings/repository-integrations').then(
                (component) => component.RepositoryIntegrationsPage,
              ),
          },
        ],
      },
      {
        path: '',
        outlet: 'sidebar',
        loadComponent: () =>
          import('./project-sidebar/project-sidebar').then((component) => component.ProjectSidebar),
      },
    ],
  },
];
