import { InjectionToken } from '@angular/core';

import { OAuthProvider } from './integration.types';

/** Leaves the app for the provider's consent page; a token so tests never navigate away. */
export const OAUTH_REDIRECT = new InjectionToken<(url: string) => void>('OAuth redirect', {
  providedIn: 'root',
  factory: () => (url: string) => window.location.assign(url),
});

export interface PendingIntegration {
  projectId: string;
  provider: OAuthProvider;
}

const PENDING_INTEGRATION_KEY = 'garage.pendingIntegration';

// The provider returns to one fixed URL with no project in it, so this tab remembers which
// project started the flow. Storage can be unavailable (private mode); then only that hint is lost.
export function rememberPendingIntegration(pending: PendingIntegration): void {
  try {
    sessionStorage.setItem(PENDING_INTEGRATION_KEY, JSON.stringify(pending));
  } catch {
    // The callback page tells the user to start again.
  }
}

/** Reads and clears the remembered flow, so a reloaded callback page cannot replay it. */
export function takePendingIntegration(): PendingIntegration | null {
  try {
    const stored = sessionStorage.getItem(PENDING_INTEGRATION_KEY);
    sessionStorage.removeItem(PENDING_INTEGRATION_KEY);
    const pending = stored ? (JSON.parse(stored) as Partial<PendingIntegration>) : null;
    return typeof pending?.projectId === 'string' &&
      (pending.provider === 'github' || pending.provider === 'bitbucket')
      ? { projectId: pending.projectId, provider: pending.provider }
      : null;
  } catch {
    return null;
  }
}
