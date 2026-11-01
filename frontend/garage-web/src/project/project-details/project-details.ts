import { TitleCasePipe } from '@angular/common';
import { Component, computed, inject, signal, viewChild } from '@angular/core';
import { takeUntilDestroyed, toSignal } from '@angular/core/rxjs-interop';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { Store } from '@ngrx/store';
import { catchError, distinctUntilChanged, EMPTY, map, of, switchMap, tap } from 'rxjs';
import { toUserMessage } from '../../core/http/api-error-message';
import { InfoItem } from '../../shared/components/ui/info-item/info-item';
import { PageHeader } from '../../shared/components/ui/page-header/page-header';
import { ProjectService } from '../../shared/data-access/project/project.service';
import { projectContextActions } from '../store/project-context/project-context.actions';
import {
  selectArchitectureGraph,
  selectProjectDatabaseTables,
  selectProjectComponents,
  selectProjectRepositories,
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
import { LatestFindingsStatus } from './components/latest-findings/latest-findings';
import { DiagnosisService } from '../../shared/data-access/diagnosis/diagnosis.service';
import {
  DiagnosisDetail,
  DiagnosisSummary,
} from '../../shared/data-access/diagnosis/diagnosis.types';
import { toRecommendations } from '../../diagnosis/predeployment-diagnoses/diagnosis-dashboard.mapper';

const LATEST_FINDING_COUNT = 3;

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
  private readonly projectService = inject(ProjectService);
  private readonly diagnosisService = inject(DiagnosisService);
  private readonly componentsPanel = viewChild(ProjectComponents);

  private readonly projectId$ = inject(ActivatedRoute).paramMap.pipe(
    map((params) => params.get('projectId') ?? ''),
    distinctUntilChanged(),
  );

  protected readonly projectId = toSignal(this.projectId$, { initialValue: '' });

  protected readonly project = this.store.selectSignal(projectDetailsFeature.selectProject);
  protected readonly status = this.store.selectSignal(projectDetailsFeature.selectStatus);
  protected readonly error = this.store.selectSignal(projectDetailsFeature.selectError);
  protected readonly architectureGraph = this.store.selectSignal(selectArchitectureGraph);
  protected readonly projectComponents = this.store.selectSignal(selectProjectComponents);
  protected readonly projectRepositories = this.store.selectSignal(selectProjectRepositories);
  protected readonly projectDatabaseTables = this.store.selectSignal(selectProjectDatabaseTables);

  private readonly latestDiagnosis = signal<{
    run: DiagnosisSummary;
    detail: DiagnosisDetail;
  } | null>(null);
  protected readonly latestFindingsStatus = signal<LatestFindingsStatus>('loading');
  protected readonly latestFindings = computed(() => {
    const latest = this.latestDiagnosis();
    return latest
      ? toRecommendations(latest.run, latest.detail, this.projectComponents()).slice(
          0,
          LATEST_FINDING_COUNT,
        )
      : [];
  });

  protected readonly savingComponent = signal(false);
  protected readonly componentSaveError = signal<string | null>(null);

  constructor() {
    this.projectId$.pipe(takeUntilDestroyed()).subscribe((projectId) => {
      this.componentSaveError.set(null);
      this.store.dispatch(projectContextActions.loadRequested({ projectId }));
    });

    this.projectId$
      .pipe(
        switchMap((projectId) => this.loadLatestDiagnosis(projectId)),
        takeUntilDestroyed(),
      )
      .subscribe();
  }

  protected retry(): void {
    this.store.dispatch(projectDetailsActions.loadRequested({ id: this.projectId() }));
  }

  protected addProjectComponent(draft: ComponentDraft): void {
    if (this.savingComponent()) return;
    const projectId = this.projectId();
    this.savingComponent.set(true);
    this.componentSaveError.set(null);

    this.projectService.createComponent(projectId, draft).subscribe({
      next: () => {
        this.savingComponent.set(false);
        this.componentsPanel()?.closeAddForm();
        // Reload so the new component also reaches the architecture diagram and the counts.
        this.store.dispatch(projectContextActions.reloadRequested({ projectId }));
      },
      error: (error: unknown) => {
        this.savingComponent.set(false);
        this.componentSaveError.set(
          toUserMessage(error, 'We couldn’t save this component. Please try again.'),
        );
      },
    });
  }

  // The top recommendations of the newest completed diagnosis feed Latest findings.
  private loadLatestDiagnosis(projectId: string) {
    this.latestFindingsStatus.set('loading');
    this.latestDiagnosis.set(null);
    return this.diagnosisService.listProjectDiagnoses(projectId).pipe(
      switchMap(({ content }) => {
        const run = content.find((candidate) => candidate.status === 'COMPLETED');
        return run
          ? this.diagnosisService
              .getProjectDiagnosis(projectId, run.id)
              .pipe(map((detail) => ({ run, detail })))
          : of(null);
      }),
      tap((latest) => {
        this.latestDiagnosis.set(latest);
        this.latestFindingsStatus.set('ready');
      }),
      catchError(() => {
        this.latestFindingsStatus.set('error');
        return EMPTY;
      }),
    );
  }
}
