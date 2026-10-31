import { Component, inject, OnInit, signal } from '@angular/core';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';

import { toUserMessage } from '../../core/http/api-error-message';
import { IntegrationApiClient } from '../../shared/data-access/integration/integration-api.client';
import { OAuthProvider } from '../../shared/data-access/integration/integration.types';
import {
  PendingIntegration,
  takePendingIntegration,
} from '../../shared/data-access/integration/oauth-redirect';

interface CallbackFailure {
  message: string;
  backLink: string[];
  backLabel: string;
}

const PROVIDER_NAMES: Record<OAuthProvider, string> = { github: 'GitHub', bitbucket: 'Bitbucket' };

@Component({
  selector: 'app-integration-callback-page',
  imports: [RouterLink],
  templateUrl: './integration-callback.html',
  styleUrl: './integration-callback.scss',
})
export class IntegrationCallbackPage implements OnInit {
  private readonly api = inject(IntegrationApiClient);
  private readonly router = inject(Router);
  private readonly snapshot = inject(ActivatedRoute).snapshot;
  private readonly provider = toProvider(this.snapshot.paramMap.get('provider'));

  protected readonly providerName = this.provider ? PROVIDER_NAMES[this.provider] : 'Repository';
  protected readonly failure = signal<CallbackFailure | null>(null);

  ngOnInit(): void {
    const query = this.snapshot.queryParamMap;
    const code = query.get('code');
    const state = query.get('state');
    const pending = takePendingIntegration();

    if (query.has('error')) {
      this.fail(`You cancelled connecting ${this.providerName}. Nothing was changed.`, pending);
      return;
    }
    if (!this.provider || !pending || pending.provider !== this.provider || !code || !state) {
      this.fail(
        'This connection link has expired or was already used. Start again from your project’s Integrations page.',
        pending,
      );
      return;
    }

    this.api.completeAuthorization(pending.projectId, this.provider, code, state).subscribe({
      next: () =>
        void this.router.navigate(['/projects', pending.projectId, 'settings', 'integrations'], {
          replaceUrl: true,
        }),
      error: (error: unknown) =>
        this.fail(
          toUserMessage(
            error,
            `We couldn’t finish connecting ${this.providerName}. Please start again.`,
          ),
          pending,
        ),
    });
  }

  private fail(message: string, pending: PendingIntegration | null): void {
    this.failure.set(
      pending
        ? {
            message,
            backLink: ['/projects', pending.projectId, 'settings', 'integrations'],
            backLabel: 'Back to integrations',
          }
        : { message, backLink: ['/projects'], backLabel: 'Go to your projects' },
    );
  }
}

function toProvider(value: string | null): OAuthProvider | null {
  return value === 'github' || value === 'bitbucket' ? value : null;
}
