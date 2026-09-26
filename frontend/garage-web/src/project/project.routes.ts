import { Routes } from '@angular/router';
import { provideEffects } from '@ngrx/effects';
import { provideState } from '@ngrx/store';

import { CreateProjectEffects } from './store/create-project/create-project.effects';
import { createProjectFeature } from './store/create-project/create-project.reducer';
import { ProjectDetailsEffects } from './store/project-details/project-details.effects';
import { projectDetailsFeature } from './store/project-details/project-details.reducer';
import { ProjectListEffects } from './store/project-list/project-list.effects';
import { projectListFeature } from './store/project-list/project-list.reducer';

export const PROJECT_ROUTES: Routes = [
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
  {
    path: ':projectId',
    title: 'Project details | Garage',
    providers: [provideState(projectDetailsFeature), provideEffects(ProjectDetailsEffects)],
    loadComponent: () =>
      import('./project-details/project-details').then((component) => component.ProjectDetailsPage),
  },
];
