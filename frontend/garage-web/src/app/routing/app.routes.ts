import { Routes } from '@angular/router';
import { provideState } from '@ngrx/store';

import { registerUserFeature } from '../../user/store/register-user/register-user.reducer';
import { userPreferencesFeature } from '../../user/store/user-preferences/user-preferences.reducer';
import { userProfileFeature } from '../../user/store/user-profile/user-profile.reducer';
import { authenticatedGuard } from '../../core/auth/authenticated.guard';

export const routes: Routes = [
  {
    path: 'projects',
    canActivate: [authenticatedGuard],
    children: [
      {
        path: '',
        loadComponent: () =>
          import('../public-shell/public-shell').then((component) => component.PublicShell),
        loadChildren: () =>
          import('../../project/project.routes').then((routes) => routes.PROJECT_CATALOG_ROUTES),
      },
      {
        path: '',
        loadComponent: () => import('../app-shell/app-shell').then((component) => component.AppShell),
        loadChildren: () =>
          import('../../project/project.routes').then((routes) => routes.PROJECT_WORKSPACE_ROUTES),
      },
    ],
  },
  {
    path: '',
    loadComponent: () =>
      import('../public-shell/public-shell').then((component) => component.PublicShell),
    children: [
      {
        path: '',
        pathMatch: 'full',
        title: 'Garage | A clearer view of your cloud',
        data: { flush: true },
        loadComponent: () => import('../landing/landing').then((component) => component.Landing),
      },
      {
        path: 'login',
        title: 'Sign in | Garage',
        loadComponent: () =>
          import('../../user/login/login').then((component) => component.LoginPage),
      },
      {
        path: 'user',
        children: [
          {
            path: 'register',
            title: 'Register | Garage',
            providers: [provideState(registerUserFeature)],
            loadComponent: () =>
              import('../../user/register-user/register-user').then(
                (component) => component.RegisterUserPage,
              ),
          },
          {
            path: 'profile',
            title: 'Profile | Garage',
            providers: [provideState(userProfileFeature)],
            loadComponent: () =>
              import('../../user/user-profile/user-profile').then(
                (component) => component.UserProfilePage,
              ),
          },
          {
            path: 'preferences',
            title: 'Preferences | Garage',
            providers: [provideState(userPreferencesFeature)],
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
    ],
  },
];
