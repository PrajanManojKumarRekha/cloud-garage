import { Component, computed, inject, OnInit, signal } from '@angular/core';
import { FormControl, ReactiveFormsModule, Validators } from '@angular/forms';
import { ActivatedRoute } from '@angular/router';
import { HttpErrorResponse } from '@angular/common/http';
import { catchError, forkJoin, of, throwError } from 'rxjs';

import { toUserMessage } from '../../core/http/api-error-message';
import { ErrorPanel } from '../../shared/components/ui/error-panel/error-panel';
import { IntegrationApiClient } from '../../shared/data-access/integration/integration-api.client';
import { OAuthProvider } from '../../shared/data-access/integration/integration.types';
import {
  OAUTH_REDIRECT,
  rememberPendingIntegration,
} from '../../shared/data-access/integration/oauth-redirect';
import { IntegrationDto, RepositoryDto } from '../../shared/data-access/project/project.types';
import { repositoryFullName } from '../../shared/data-access/project/repository-name';

// The Project Service's rule: "owner/name", where neither part is "." or "..".
const FULL_NAME_PATTERN = /^(?!\.\.?\/)[\w.-]+\/(?!\.\.?$)[\w.-]+$/;
// Matches what the Repository Integration Service accepts: no spaces, no .., no leading -.
const BRANCH_PATTERN = /^(?!-)(?!.*\.\.)[A-Za-z0-9._/-]*$/;

type IntegrationAction = 'connect' | 'link' | 'disconnect';

interface RepositoryProviderEntry {
  id: OAuthProvider;
  name: string;
  description: string;
}

interface ProviderRow extends RepositoryProviderEntry {
  integration: IntegrationDto | undefined;
  repository: RepositoryDto | undefined;
  repositoryFullName: string;
  connected: boolean;
  statusLabel: string;
}

@Component({
  selector: 'app-repository-integrations-page',
  imports: [ErrorPanel, ReactiveFormsModule],
  templateUrl: './repository-integrations.html',
  styleUrl: './repository-integrations.scss',
})
export class RepositoryIntegrationsPage implements OnInit {
  private readonly api = inject(IntegrationApiClient);
  private readonly redirect = inject(OAUTH_REDIRECT);
  private readonly projectId =
    inject(ActivatedRoute)
      .snapshot.pathFromRoot.find((route) => route.paramMap.has('projectId'))
      ?.paramMap.get('projectId') ?? '';

  private readonly providers: readonly RepositoryProviderEntry[] = [
    {
      id: 'github',
      name: 'GitHub',
      description: 'Connect GitHub to link a repository to this project.',
    },
    {
      id: 'bitbucket',
      name: 'Bitbucket',
      description: 'Connect Bitbucket to link a repository to this project.',
    },
  ];

  private readonly integrations = signal<IntegrationDto[]>([]);
  private readonly repositories = signal<RepositoryDto[]>([]);
  protected readonly loadStatus = signal<'loading' | 'ready' | 'error'>('loading');
  protected readonly loadError = signal('');
  protected readonly busy = signal<{ provider: OAuthProvider; action: IntegrationAction } | null>(
    null,
  );
  protected readonly confirmingDisconnect = signal<OAuthProvider | null>(null);
  protected readonly actionError = signal<string | null>(null);
  protected readonly notice = signal<string | null>(null);
  protected readonly repositoryInputs: Record<OAuthProvider, FormControl<string>> = {
    github: repositoryInput(),
    bitbucket: repositoryInput(),
  };
  /** The branch diagnoses read; empty links the repository's own default branch. */
  protected readonly branchInputs: Record<OAuthProvider, FormControl<string>> = {
    github: branchInput(),
    bitbucket: branchInput(),
  };

  protected readonly rows = computed<ProviderRow[]>(() =>
    this.providers.map((provider) => {
      const integration = this.integrations().find(
        (candidate) =>
          candidate.provider === provider.id && candidate.integrationType === 'source_control',
      );
      const repository = this.repositories().find(
        (candidate) => candidate.provider === provider.id,
      );
      return {
        ...provider,
        integration,
        repository,
        repositoryFullName: repository ? repositoryFullName(repository) : '',
        connected: integration?.status === 'active',
        statusLabel: statusLabel(integration),
      };
    }),
  );

  ngOnInit(): void {
    this.load();
  }

  protected load(): void {
    this.loadStatus.set('loading');
    forkJoin({
      integrations: this.api.listIntegrations(this.projectId),
      repositories: this.api
        .listRepositories(this.projectId)
        .pipe(
          catchError((error: unknown) =>
            error instanceof HttpErrorResponse && error.status === 404
              ? of([])
              : throwError(() => error),
          ),
        ),
    }).subscribe({
      next: ({ integrations, repositories }) => {
        this.integrations.set(integrations);
        this.repositories.set(repositories);
        for (const provider of this.providers) {
          const linked = repositories.find((repository) => repository.provider === provider.id);
          this.repositoryInputs[provider.id].reset(linked ? repositoryFullName(linked) : '');
          this.branchInputs[provider.id].reset(linked?.defaultBranch ?? '');
        }
        this.loadStatus.set('ready');
      },
      error: (error: unknown) => {
        this.loadError.set(
          toUserMessage(error, 'We couldn’t load this project’s integrations. Please try again.'),
        );
        this.loadStatus.set('error');
      },
    });
  }

  protected isBusy(provider: OAuthProvider, action: IntegrationAction): boolean {
    const busy = this.busy();
    return busy?.provider === provider && busy.action === action;
  }

  protected connect(row: ProviderRow): void {
    if (this.busy()) return;
    this.startAction(row.id, 'connect');

    this.api.startAuthorization(this.projectId, row.id).subscribe({
      next: ({ authorizationUrl }) => {
        rememberPendingIntegration({ projectId: this.projectId, provider: row.id });
        this.redirect(authorizationUrl);
      },
      error: (error: unknown) =>
        this.failAction(error, `We couldn’t start connecting ${row.name}. Please try again.`),
    });
  }

  protected link(row: ProviderRow): void {
    const control = this.repositoryInputs[row.id];
    control.setValue(control.value.trim());
    control.markAsTouched();
    const branchControl = this.branchInputs[row.id];
    branchControl.setValue(branchControl.value.trim());
    branchControl.markAsTouched();
    if (control.invalid || branchControl.invalid || this.busy()) return;

    const fullName = control.value;
    const branch = branchControl.value;
    this.startAction(row.id, 'link');
    this.api.linkRepository(this.projectId, row.id, fullName, branch || undefined).subscribe({
      next: (linked) => {
        this.repositories.update((repositories) => [
          ...repositories.filter((repository) => repository.id !== linked.id),
          {
            id: linked.id,
            name: linked.name,
            repositoryUrl: linked.url,
            provider: linked.provider,
            defaultBranch: linked.defaultBranch,
          },
        ]);
        this.busy.set(null);
        this.notice.set(`Linked ${fullName} to this project.`);
      },
      error: (error: unknown) =>
        // 404 is the service saying the chosen branch is not in the repository.
        branch && error instanceof HttpErrorResponse && error.status === 404
          ? this.failAction(null, `Branch “${branch}” wasn’t found in ${fullName}.`)
          : this.failAction(
              error,
              `We couldn’t link ${fullName}. Check the name and that your ${row.name} account can see it.`,
            ),
    });
  }

  protected askToDisconnect(provider: OAuthProvider): void {
    this.confirmingDisconnect.set(provider);
    this.actionError.set(null);
    this.notice.set(null);
  }

  protected cancelDisconnect(): void {
    this.confirmingDisconnect.set(null);
  }

  protected disconnect(row: ProviderRow): void {
    if (this.busy()) return;
    this.startAction(row.id, 'disconnect');

    this.api.disconnect(this.projectId, row.id).subscribe({
      next: () => {
        this.integrations.update((integrations) =>
          integrations.map((integration) =>
            integration.id === row.integration?.id
              ? { ...integration, status: 'inactive' as const }
              : integration,
          ),
        );
        this.busy.set(null);
        this.confirmingDisconnect.set(null);
        this.notice.set(`Disconnected ${row.name}.`);
      },
      error: (error: unknown) =>
        this.failAction(error, `We couldn’t disconnect ${row.name}. Please try again.`),
    });
  }

  private startAction(provider: OAuthProvider, action: IntegrationAction): void {
    this.busy.set({ provider, action });
    this.actionError.set(null);
    this.notice.set(null);
  }

  private failAction(error: unknown, fallback: string): void {
    this.busy.set(null);
    this.actionError.set(toUserMessage(error, fallback));
  }
}

function branchInput(): FormControl<string> {
  return new FormControl('', {
    nonNullable: true,
    validators: [Validators.maxLength(255), Validators.pattern(BRANCH_PATTERN)],
  });
}

function repositoryInput(): FormControl<string> {
  return new FormControl('', {
    nonNullable: true,
    validators: [Validators.required, Validators.pattern(FULL_NAME_PATTERN)],
  });
}

function statusLabel(integration: IntegrationDto | undefined): string {
  if (!integration) return 'Not connected';
  switch (integration.status) {
    case 'active':
      return 'Connected';
    case 'error':
      return 'Connection failed · reconnect to continue';
    case 'inactive':
      return 'Disconnected';
  }
}
