import { TitleCasePipe } from '@angular/common';
import { Component, computed, inject, signal } from '@angular/core';
import { takeUntilDestroyed, toSignal } from '@angular/core/rxjs-interop';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { Store } from '@ngrx/store';
import { distinctUntilChanged, map } from 'rxjs';
import { InfoItem } from '../../shared/components/ui/info-item/info-item';
import { PageHeader } from '../../shared/components/ui/page-header/page-header';
import { projectContextActions } from '../store/project-context/project-context.actions';
import {
  selectArchitectureGraph,
  selectProjectDatabaseTables,
  selectProjectComponents,
} from '../store/project-context/project-context.selectors';
import { projectDetailsActions } from '../store/project-details/project-details.actions';
import { projectDetailsFeature } from '../store/project-details/project-details.reducer';
import { ErrorPanel } from '../../shared/components/ui/error-panel/error-panel';
import { OverviewHeader } from './components/overview-header/overview-header';
import { ArchitectureDiagram } from './components/architecture-diagram/architecture-diagram';
import { ProjectComponents } from './components/project-components/project-components';
import { DatabaseTables } from './components/database-tables/database-tables';
import { LatestFindings } from './components/latest-findings/latest-findings';
import { ComponentDraft } from './components/component-form/component-form';
import { ProjectComponentDto } from '../../shared/data-access/project/project.types';
import { MOCK_LATEST_FINDINGS } from './project-details.mock-data';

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
    ProjectComponents,
    DatabaseTables,
    LatestFindings,
  ],
  templateUrl: './project-details.html',
  styleUrl: './project-details.scss',
})
export class ProjectDetailsPage {
  private readonly store = inject(Store);

  private readonly projectId$ = inject(ActivatedRoute).paramMap.pipe(
    map((params) => params.get('projectId') ?? ''),
    distinctUntilChanged(),
  );

  private readonly projectId = toSignal(this.projectId$, { initialValue: '' });

  protected readonly project = this.store.selectSignal(projectDetailsFeature.selectProject);
  protected readonly status = this.store.selectSignal(projectDetailsFeature.selectStatus);
  protected readonly error = this.store.selectSignal(projectDetailsFeature.selectError);
  protected readonly architectureGraph = this.store.selectSignal(selectArchitectureGraph);
  private readonly localProjectComponents = signal<ProjectComponentDto[]>([]);
  private readonly storedProjectComponents = this.store.selectSignal(selectProjectComponents);
  protected readonly projectDatabaseTables = this.store.selectSignal(selectProjectDatabaseTables);
  protected readonly latestFindings = MOCK_LATEST_FINDINGS;
  protected readonly projectComponents = computed(() => [
    ...this.storedProjectComponents(),
    ...this.localProjectComponents(),
  ]);

  constructor() {
    this.projectId$
      .pipe(takeUntilDestroyed())
      .subscribe((projectId) => {
        this.localProjectComponents.set([]);
        this.store.dispatch(projectContextActions.loadRequested({ projectId }));
      });
  }

  protected retry(): void {
    this.store.dispatch(projectDetailsActions.loadRequested({ id: this.projectId() }));
  }

  protected addProjectComponent(draft: ComponentDraft): void {
    this.localProjectComponents.update((components) => [
      ...components,
      { id: crypto.randomUUID(), ...draft },
    ]);
  }
}
