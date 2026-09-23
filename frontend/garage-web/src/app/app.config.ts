import { ApplicationConfig, provideBrowserGlobalErrorListeners } from '@angular/core';
import { provideRouter } from '@angular/router';

import { provideGarageAuth } from '../core/auth/auth.providers';
import { routes } from './routing/app.routes';

export const appConfig: ApplicationConfig = {
  providers: [provideBrowserGlobalErrorListeners(), provideGarageAuth(), provideRouter(routes)],
};
