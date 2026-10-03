import { provideHttpClient, withFetch, withInterceptors } from '@angular/common/http';
import {
  ApplicationConfig,
  ErrorHandler,
  inject,
  isDevMode,
  provideAppInitializer,
  provideBrowserGlobalErrorListeners,
} from '@angular/core';

import { provideRouter, withInMemoryScrolling, withNavigationErrorHandler } from '@angular/router';
import { provideEffects } from '@ngrx/effects';
import { provideStore } from '@ngrx/store';
import { provideStoreDevtools } from '@ngrx/store-devtools';
import { AuthService, authHttpInterceptorFn } from '@auth0/auth0-angular';

import { provideGarageAuth } from '../core/auth/auth.providers';
import { HttpProjectApiClient } from '../project/shared/http-project-api-client';
import { PROJECT_API_CLIENT } from '../project/shared/project-api-client';
import { routes } from './routing/app.routes';
import { httpFailureInterceptor } from '../core/http/http-failure.interceptor';
import { AppNotice } from '../core/errors/app-notice';
import { GlobalErrorHandler } from '../core/errors/global-error-handler';

export const appConfig: ApplicationConfig = {
  providers: [
    provideBrowserGlobalErrorListeners(),
    provideRouter(
      routes,
      withInMemoryScrolling({ anchorScrolling: 'enabled', scrollPositionRestoration: 'enabled' }),
      // A lazy route chunk that fails to download would otherwise leave a blank page.
      withNavigationErrorHandler(() => {
        inject(AppNotice).show('We couldn’t open that page. Check your connection, then reload.');
      }),
    ),
    provideHttpClient(
      withFetch(),
      withInterceptors([authHttpInterceptorFn, httpFailureInterceptor]),
    ),
    provideGarageAuth(),
    provideAppInitializer(() => {
    inject(AuthService);
      }),
    // Feature reducers are registered close to their routes; this initializes the root store.
    provideStore(),
    provideEffects(),
    provideStoreDevtools({
      maxAge: 25,
      logOnly: !isDevMode(),
      autoPause: true,
    }),
    {
      provide: PROJECT_API_CLIENT,
      useClass: HttpProjectApiClient,
    },
    { provide: ErrorHandler, useClass: GlobalErrorHandler },
  ],
};
