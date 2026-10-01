import { provideHttpClient, withFetch, withInterceptors } from '@angular/common/http';
import {
  ApplicationConfig,
  inject,
  isDevMode,
  provideAppInitializer,
  provideBrowserGlobalErrorListeners,
} from '@angular/core';
import { provideRouter, withInMemoryScrolling } from '@angular/router';
import { provideEffects } from '@ngrx/effects';
import { provideStore } from '@ngrx/store';
import { provideStoreDevtools } from '@ngrx/store-devtools';

import { AuthService } from '../core/auth/auth-service';
import { HttpProjectApiClient } from '../project/shared/http-project-api-client';
import { PROJECT_API_CLIENT } from '../project/shared/project-api-client';
import { routes } from './routing/app.routes';
import { httpFailureInterceptor } from '../core/http/http-failure.interceptor';

export const appConfig: ApplicationConfig = {
  providers: [
    provideBrowserGlobalErrorListeners(),
    provideRouter(
      routes,
      withInMemoryScrolling({ anchorScrolling: 'enabled', scrollPositionRestoration: 'enabled' }),
    ),
    provideHttpClient(withFetch(), withInterceptors([httpFailureInterceptor])),
    // Starts session recovery without delaying first render; callers await restoreSession().
    provideAppInitializer(() => {
      void inject(AuthService).restoreSession();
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
  ],
};
