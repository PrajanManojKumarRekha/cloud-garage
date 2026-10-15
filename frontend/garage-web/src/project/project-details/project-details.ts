import { TitleCasePipe } from '@angular/common';
import { Component, computed, inject } from '@angular/core';
import { takeUntilDestroyed, toSignal } from '@angular/core/rxjs-interop';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { Store } from '@ngrx/store';
import { distinctUntilChanged, map } from 'rxjs';
import { RepositoryProvider } from '../../shared/data-access/project/project.types';
import { InfoItem, InfoItemState } from '../../shared/components/ui/info-item/info-item';
import { PageHeader } from '../../shared/components/ui/page-header/page-header';
import { projectContextActions } from '../store/project-context/project-context.actions';
import { projectContextFeature } from '../store/project-context/project-context.reducer';
import {
  selectArchitectureCounts,
  selectArchitectureGraph,
  selectRepositorySummary,
} from '../store/project-context/project-context.selectors';
import { projectDetailsActions } from '../store/project-details/project-details.actions';
import { projectDetailsFeature } from '../store/project-details/project-details.reducer';
import { ErrorPanel } from '../../shared/components/ui/error-panel/error-panel';
import { ArchitectureDiagram } from './components/architecture-diagram/architecture-diagram';
import { OverviewHeader } from './components/overview-header/overview-header';

const PROVIDER_LABELS: Record<RepositoryProvider, string> = {
  github: 'GitHub',
  gitlab: 'GitLab',
  bitbucket: 'Bitbucket',
};

function plural(count: number, noun: string): string {
  return `${count} ${noun}${count === 1 ? '' : 's'}`;
}

@Component({
  selector: 'app-project-details-page',
  imports: [
    PageHeader,
    RouterLink,
    TitleCasePipe,
    ErrorPanel,
    InfoItem,
    OverviewHeader,
    ArchitectureDiagram,
  ],
  templateUrl: './project-details.html',
  styleUrl: './project-details.scss',
})
export class ProjectDetailsPage {
  private readonly store = inject(Store);
  // The selected-project resolver loads the project; this page loads the context it displays.
  private readonly projectId$ = inject(ActivatedRoute).paramMap.pipe(
    map((params) => params.get('projectId') ?? ''),
    distinctUntilChanged(),
  );
  private readonly projectId = toSignal(this.projectId$, { initialValue: '' });

  protected readonly project = this.store.selectSignal(projectDetailsFeature.selectProject);
  protected readonly status = this.store.selectSignal(projectDetailsFeature.selectStatus);
  protected readonly error = this.store.selectSignal(projectDetailsFeature.selectError);

  protected readonly contextStatus = this.store.selectSignal(projectContextFeature.selectStatus);
  protected readonly contextError = this.store.selectSignal(projectContextFeature.selectError);
  private readonly repositories = this.store.selectSignal(selectRepositorySummary);
  private readonly counts = this.store.selectSignal(selectArchitectureCounts);
  protected readonly architectureGraph = this.store.selectSignal(selectArchitectureGraph);

  protected readonly contextItemState = computed<InfoItemState>(() => {
    const status = this.contextStatus();
    return status === 'success' ? 'ready' : status === 'error' ? 'error' : 'loading';
  });

  protected readonly repositoryValue = computed(() => {
    const summary = this.repositories();
    if (!summary) return null;
    return summary.primary?.name ?? 'No repositories connected';
  });

  protected readonly repositoryCaption = computed(() => {
    const primary = this.repositories()?.primary;
    if (!primary) return null;
    const more = this.repositories()!.additionalCount;
    const provider = PROVIDER_LABELS[primary.provider] ?? primary.provider;
    return [provider, primary.defaultBranch, more > 0 ? `+${more} more` : null]
      .filter(Boolean)
      .join(' · ');
  });

  protected readonly architectureCaption = computed(() => {
    const counts = this.counts();
    if (counts) {
      return `${plural(counts.components, 'component')} · ${plural(counts.relationships, 'relationship')}`;
    }
    return this.contextStatus() === 'error' ? null : 'Loading components…';
  });

  // Owned by teammates; these containers reserve their place in the dashboard layout.
  protected readonly teammateSections = [
    { id: 'project-components-heading', title: 'Project Components' },
    { id: 'database-tables-heading', title: 'Database Tables' },
    { id: 'errors-findings-heading', title: 'Errors / Findings' },
  ];

  constructor() {
    this.projectId$
      .pipe(takeUntilDestroyed())
      .subscribe((projectId) =>
        this.store.dispatch(projectContextActions.loadRequested({ projectId })),
      );
  }

  protected retry(): void {
    this.store.dispatch(projectDetailsActions.loadRequested({ id: this.projectId() }));
  }

  protected retryContext(): void {
    this.store.dispatch(projectContextActions.reloadRequested({ projectId: this.projectId() }));
  }
}
