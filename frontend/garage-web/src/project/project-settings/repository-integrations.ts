import { Component, output } from '@angular/core';

import { RepositoryProvider } from '../../shared/data-access/project/project.types';

type SupportedRepositoryProvider = Extract<RepositoryProvider, 'github' | 'bitbucket'>;

interface RepositoryProviderEntry {
  id: SupportedRepositoryProvider;
  name: string;
  description: string;
}

@Component({
  selector: 'app-repository-integrations-page',
  templateUrl: './repository-integrations.html',
  styleUrl: './repository-integrations.scss',
})
export class RepositoryIntegrationsPage {
  readonly connectRequested = output<SupportedRepositoryProvider>();

  protected readonly providers: readonly RepositoryProviderEntry[] = [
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

  protected requestConnection(provider: SupportedRepositoryProvider): void {
    this.connectRequested.emit(provider);
  }
}
