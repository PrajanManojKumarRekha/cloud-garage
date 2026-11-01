import { EnvironmentProviders } from '@angular/core';
import { provideAuth0 } from '@auth0/auth0-angular';

import { environment } from '../../environments/environment';

/** Auth0 wiring for the whole application, so auth concerns stay out of feature code. */
export function provideGarageAuth(): EnvironmentProviders {
  return provideAuth0({
    domain: environment.auth0.domain,
    clientId: environment.auth0.clientId,
    authorizationParams: {
      redirect_uri: window.location.origin,
      audience: environment.auth0.audience,
      scope: 'openid profile email',
    },
    // Survives a page refresh so a reload does not bounce the user back to Auth0.
    cacheLocation: 'localstorage',
    useRefreshTokens: true,
    // GitHub and Bitbucket return their own code and state to this path; Auth0 must not consume them.
    skipRedirectCallback: window.location.pathname.startsWith('/integrations/callback'),

    // Scopes token-attaching to our own gateway; authHttpInterceptorFn in app.config.ts
    // is what actually applies this list to outgoing requests.
    httpInterceptor: {
      allowedList: ['/api/*'],
    },
  });
}
