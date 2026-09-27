import { computed, inject, Injectable, signal } from '@angular/core';
import { Router } from '@angular/router';
import type { Auth0DecodedHash, Auth0Error, CheckSessionOptions, WebAuth } from 'auth0-js';

import { environment } from '../../environments/environment';
import { AuthError, AuthSession, AuthUser } from './auth-types';

// Renew slightly early so a token does not expire while a request is in flight.
const EXPIRY_SKEW_MS = 30_000;
// Bounds app start-up when Auth0 is unreachable; checkSession otherwise waits 60 seconds.
// auth0.js honours `timeout` but its published typings omit it.
const SILENT_AUTH_OPTIONS: CheckSessionOptions & { timeout: number } = { timeout: 5_000 };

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
  private readonly router = inject(Router);
  private webAuthClient: Promise<WebAuth> | null = null;

  private readonly session = signal<AuthSession | null>(null);
  private restoring: Promise<void> | null = null;

  readonly user = computed(() => this.session()?.user ?? null);
  readonly isAuthenticated = computed(() => this.session() !== null);

  /** Recovers an existing session. Never rejects; an unauthenticated user is a normal outcome. */
  restoreSession(): Promise<void> {
    this.restoring ??= window.location.hash.includes('access_token')
      ? this.completeRedirect()
      : this.renewSession().then(() => undefined);
    return this.restoring;
  }

  async login(email: string, password: string): Promise<void> {
    const webAuth = await this.webAuth();
    return new Promise((resolve, reject) => {
      // On success Auth0 redirects the browser back to the app with tokens in the URL hash.
      webAuth.login({ realm: environment.auth0.connection, username: email, password }, (error) =>
        error ? reject(toAuthError(error)) : resolve(),
      );
    });
  }

  async signUp(email: string, password: string): Promise<void> {
    const webAuth = await this.webAuth();
    await new Promise<void>((resolve, reject) => {
      webAuth.signup({ connection: environment.auth0.connection, email, password }, (error) =>
        error ? reject(toAuthError(error)) : resolve(),
      );
    });
    await this.login(email, password);
  }

  async logout(): Promise<void> {
    this.session.set(null);
    const webAuth = await this.webAuth();
    webAuth.logout({ clientID: environment.auth0.clientId, returnTo: window.location.origin });
  }

  /** Returns a valid access token, renewing it silently when it is about to expire. */
  async getAccessToken(): Promise<string | null> {
    const current = this.session();
    if (current && current.expiresAt - EXPIRY_SKEW_MS > Date.now()) {
      return current.accessToken;
    }
    return (await this.renewSession())?.accessToken ?? null;
  }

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

  private async completeRedirect(): Promise<void> {
    const webAuth = await this.webAuth();
    await new Promise<void>((resolve) => {
      webAuth.parseHash({ hash: window.location.hash }, (error, result) => {
        if (!error && result) {
          this.session.set(toSession(result));
        }
        // Navigating (rather than rewriting history) removes the tokens from the address bar
        // and keeps the router in step with the URL.
        void this.router.navigateByUrl('/', { replaceUrl: true });
        resolve();
      });
    });
  }

  private async renewSession(): Promise<AuthSession | null> {
    const webAuth = await this.webAuth();
    return new Promise((resolve) => {
      webAuth.checkSession(SILENT_AUTH_OPTIONS, (error, result) => {
        const session = !error && result ? toSession(result) : null;
        this.session.set(session);
        resolve(session);
      });
    });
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

function toAuthError(error: Auth0Error): AuthError {
  const detail = error.description ?? error.errorDescription;
  // On network failures auth0.js reports the failed request as a JSON string, not a message.
  if (typeof detail === 'string' && detail && !detail.startsWith('{')) {
    return new AuthError(detail);
  }
  return new AuthError(
    error.code || error.error
      ? 'Sign-in failed. Check your details and try again.'
      : 'Could not reach the sign-in service. Try again in a moment.',
  );
}
