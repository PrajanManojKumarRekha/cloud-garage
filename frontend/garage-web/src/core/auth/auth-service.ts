import { computed, Injectable, signal } from '@angular/core';
import type { Auth0DecodedHash, WebAuth } from 'auth0-js';

import { environment } from '../../environments/environment';
import { AuthSession, AuthUser } from './auth-types';

/**
 * Embedded Auth0 login: the Angular sign-in form talks to Auth0 through auth0.js, so the user never
 * leaves the app for a hosted login page.
 *
 * auth0.js is loaded on first use rather than bundled with the app, because it adds roughly 150 kB
 * to the initial download.
 *
 * Tokens are kept in memory only. After a page reload the session is recovered with
 * checkSession, which relies on the Auth0 session cookie. Cross-origin authentication and
 * checkSession are blocked by third-party-cookie restrictions (Safari, some Chrome settings)
 * unless the Auth0 tenant uses a custom domain under the same top-level domain as this app.
 */
@Injectable({ providedIn: 'root' })
export class AuthService {
  private webAuthClient: Promise<WebAuth> | null = null;

  private readonly session = signal<AuthSession | null>(null);

  readonly user = computed(() => this.session()?.user ?? null);
  readonly isAuthenticated = computed(() => this.session() !== null);

  private webAuth(): Promise<WebAuth> {
    this.webAuthClient ??= import('auth0-js').then(
      ({ WebAuth }) =>
        new WebAuth({
          domain: environment.auth0.domain,
          clientID: environment.auth0.clientId,
          audience: environment.auth0.audience,
          redirectUri: window.location.origin,
          responseType: 'token id_token',
          scope: 'openid profile email',
        }),
    );
    return this.webAuthClient;
  }
}

function toSession(result: Auth0DecodedHash): AuthSession | null {
  const payload = result.idTokenPayload;
  if (!result.accessToken || !payload) {
    return null;
  }
  const user: AuthUser = {
    id: payload.sub,
    email: payload.email ?? null,
    name: payload.name ?? null,
    picture: payload.picture ?? null,
  };
  return {
    accessToken: result.accessToken,
    expiresAt: Date.now() + (result.expiresIn ?? 0) * 1000,
    user,
  };
}
