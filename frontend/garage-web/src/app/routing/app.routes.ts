import { Routes } from '@angular/router';
import { provideEffects } from '@ngrx/effects';
import { provideState } from '@ngrx/store';

import { ProjectDetailsEffects } from '../../project/store/project-details/project-details.effects';
import { projectDetailsFeature } from '../../project/store/project-details/project-details.reducer';

import { ProjectListEffects } from '../../project/store/project-list/project-list.effects';
import { projectListFeature } from '../../project/store/project-list/project-list.reducer';

import { CreateProjectEffects } from '../../project/store/create-project/create-project.effects';
import { createProjectFeature } from '../../project/store/create-project/create-project.reducer';
import { registerUserFeature } from '../../user/store/register-user/register-user.reducer';
import { userPreferencesFeature } from '../../user/store/user-preferences/user-preferences.reducer';
import { userProfileFeature } from '../../user/store/user-profile/user-profile.reducer';

export const routes: Routes = [
  {
    path: '',
    pathMatch: 'full',
    title: 'Garage | A clearer view of your cloud',
    loadComponent: () => import('../landing/landing').then((component) => component.Landing),
  },
  {
    path: 'projects',
    title: 'Projects | Garage',
    providers: [provideState(projectListFeature), provideEffects(ProjectListEffects)],
    loadComponent: () =>
      import('../../project/project-list/project-list').then(
        (component) => component.ProjectListPage,
      ),
  },
  {
    path: 'projects/new',
    title: 'Create project | Garage',
    providers: [provideState(createProjectFeature), provideEffects(CreateProjectEffects)],
    loadComponent: () =>
      import('../../project/create-project/create-project').then(
        (component) => component.CreateProjectPage,
      ),
  },
  {
    path: 'projects/:projectId',
    title: 'Project details | Garage',
    providers: [provideState(projectDetailsFeature), provideEffects(ProjectDetailsEffects)],
    loadComponent: () =>
      import('../../project/project-details/project-details').then(
        (component) => component.ProjectDetailsPage,
      ),
  },
  {
    path: 'user/register',
    title: 'Register | Garage',
    providers: [provideState(registerUserFeature)],
    loadComponent: () =>
      import('../../user/register-user/register-user').then(
        (component) => component.RegisterUserPage,
      ),
  },
  {
    path: 'user/profile',
    title: 'Profile | Garage',
    providers: [provideState(userProfileFeature)],
    loadComponent: () =>
      import('../../user/user-profile/user-profile').then((component) => component.UserProfilePage),
  },
  {
    path: 'user/preferences',
    title: 'Preferences | Garage',
    providers: [provideState(userPreferencesFeature)],
    loadComponent: () =>
      import('../../user/user-preferences/user-preferences').then(
        (component) => component.UserPreferencesPage,
      ),
  },
  {
    path: '**',
    redirectTo: 'projects',
  },
];
