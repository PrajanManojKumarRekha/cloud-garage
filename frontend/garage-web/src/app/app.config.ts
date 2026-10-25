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
import { provideState, provideStore } from '@ngrx/store';
import { provideStoreDevtools } from '@ngrx/store-devtools';
import { AuthService, authHttpInterceptorFn } from '@auth0/auth0-angular';

import { provideGarageAuth } from '../core/auth/auth.providers';
import { routes } from './routing/app.routes';
import { httpFailureInterceptor } from '../core/http/http-failure.interceptor';
import { AppNotice } from '../core/errors/app-notice';
import { GlobalErrorHandler } from '../core/errors/global-error-handler';
import { GarageUserInitializer } from '../user/shared/garage-user-initializer';
import { HttpUserApiClient, USER_API_CLIENT } from '../user/shared/user-api-client';
import { userProfileFeature } from '../user/store/user-profile/user-profile.reducer';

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
      inject(GarageUserInitializer);
    }),
    // Feature reducers are registered close to their routes; this initializes the root store.
    provideStore(),
    provideState(userProfileFeature),
    provideEffects(),
    provideStoreDevtools({
      maxAge: 25,
      logOnly: !isDevMode(),
      autoPause: true,
    }),
    { provide: ErrorHandler, useClass: GlobalErrorHandler },
    { provide: USER_API_CLIENT, useExisting: HttpUserApiClient },
  ],
};
