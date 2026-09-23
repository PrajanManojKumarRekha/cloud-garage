import { provideHttpClient, withFetch } from '@angular/common/http';
import { ApplicationConfig, provideBrowserGlobalErrorListeners } from '@angular/core';
import { provideRouter } from '@angular/router';
import { provideStore } from '@ngrx/store'; 

import { HttpProjectApiClient } from '../project/shared/http-project-api-client';
import { PROJECT_API_CLIENT } from '../project/shared/project-api-client';
import { routes } from './routing/app.routes';

export const appConfig: ApplicationConfig = {
  providers: [
    provideBrowserGlobalErrorListeners(),
    provideRouter(routes),
    provideHttpClient(withFetch()),
    {
      provide: PROJECT_API_CLIENT,
      useClass: HttpProjectApiClient,
    },
  ],
};