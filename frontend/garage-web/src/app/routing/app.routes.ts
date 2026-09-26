import { Routes } from '@angular/router';

export const routes: Routes = [
  {
    path: '',
    pathMatch: 'full',
    title: 'Garage | A clearer view of your cloud',
    loadComponent: () => import('../landing/landing').then((component) => component.Landing),
  },
  {
    path: 'projects',
    children: [
      {
        path: '',
        pathMatch: 'full',
        title: 'Projects | Garage',
        loadComponent: () =>
          import('../../project/project-list/project-list').then(
            (component) => component.ProjectListPage,
          ),
      },
      {
        path: 'new',
        title: 'Create project | Garage',
        loadComponent: () =>
          import('../../project/create-project/create-project').then(
            (component) => component.CreateProjectPage,
          ),
      },
      {
        path: ':projectId',
        title: 'Project details | Garage',
        loadComponent: () =>
          import('../../project/project-details/project-details').then(
            (component) => component.ProjectDetailsPage,
          ),
      },
    ],
  },
  {
    path: 'user',
    children: [
      {
        path: 'register',
        title: 'Register | Garage',
        loadComponent: () =>
          import('../../user/register-user/register-user').then(
            (component) => component.RegisterUserPage,
          ),
      },
      {
        path: 'profile',
        title: 'Profile | Garage',
        loadComponent: () =>
          import('../../user/user-profile/user-profile').then(
            (component) => component.UserProfilePage,
          ),
      },
      {
        path: 'preferences',
        title: 'Preferences | Garage',
        loadComponent: () =>
          import('../../user/user-preferences/user-preferences').then(
            (component) => component.UserPreferencesPage,
          ),
      },
    ],
  },
  {
    path: '**',
    title: 'Page not found | Garage',
    loadComponent: () => import('./not-found/not-found').then((component) => component.NotFound),
  },
];
