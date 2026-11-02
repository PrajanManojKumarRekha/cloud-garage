import { TitleCasePipe } from '@angular/common';
import { Component, computed, inject, signal } from '@angular/core';
import { takeUntilDestroyed, toSignal } from '@angular/core/rxjs-interop';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { Store } from '@ngrx/store';
import { catchError, distinctUntilChanged, EMPTY, map, of, switchMap, tap } from 'rxjs';
import { InfoItem } from '../../shared/components/ui/info-item/info-item';
import { PageHeader } from '../../shared/components/ui/page-header/page-header';
import { projectDetailsActions } from '../store/project-details/project-details.actions';
import { projectDetailsFeature } from '../store/project-details/project-details.reducer';
import {
  selectArchitectureGraph,
  selectDatabaseComponents,
  selectOutgoingRelationshipsByComponent,
  selectProjectComponents,
  selectProjectDatabaseTables,
  selectProjectRepositories,
  selectRelationshipAddError,
  selectRelationshipAddStatus,
  selectRelationshipDeleteError,
  selectRelationshipDeletingIds,
} from '../store/project-details/project-details.selectors';
import { CreateComponentRelationshipRequest } from '../../shared/data-access/project/project.types';
import { ErrorPanel } from '../../shared/components/ui/error-panel/error-panel';
import { OverviewHeader } from './components/overview-header/overview-header';
import { ArchitectureDiagram } from './components/architecture-diagram/architecture-diagram';
import { ProjectComponents } from './components/project-components/project-components';
import { DatabaseTables } from './components/database-tables/database-tables';
import { LatestFindings, LatestFindingsStatus } from './components/latest-findings/latest-findings';
import { ComponentDraft } from './components/component-form/component-form';
import { DatabaseTableDraft } from './components/database-table-form/database-table-form';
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
  private readonly diagnosisService = inject(DiagnosisService);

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
  protected readonly databaseComponents = this.store.selectSignal(selectDatabaseComponents);
  protected readonly componentAddStatus = this.store.selectSignal(
    projectDetailsFeature.selectComponentAddStatus,
  );
  protected readonly componentAddError = this.store.selectSignal(
    projectDetailsFeature.selectComponentAddError,
  );
  protected readonly databaseTableAddStatus = this.store.selectSignal(
    projectDetailsFeature.selectDatabaseTableAddStatus,
  );
  protected readonly databaseTableAddError = this.store.selectSignal(
    projectDetailsFeature.selectDatabaseTableAddError,
  );
  protected readonly isAddingComponent = computed(() => this.componentAddStatus() === 'loading');
  protected readonly isAddingDatabaseTable = computed(
    () => this.databaseTableAddStatus() === 'loading',
  );
  protected readonly outgoingRelationships = this.store.selectSignal(
    selectOutgoingRelationshipsByComponent,
  );
  protected readonly relationshipAddStatus = this.store.selectSignal(selectRelationshipAddStatus);
  protected readonly relationshipAddError = this.store.selectSignal(selectRelationshipAddError);
  protected readonly relationshipDeletingIds = this.store.selectSignal(
    selectRelationshipDeletingIds,
  );
  protected readonly relationshipDeleteError = this.store.selectSignal(
    selectRelationshipDeleteError,
  );
  protected readonly isAddingRelationship = computed(
    () => this.relationshipAddStatus() === 'loading',
  );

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

  constructor() {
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
    if (this.isAddingComponent()) return;
    this.store.dispatch(
      projectDetailsActions.componentAddRequested({ projectId: this.projectId(), draft }),
    );
  }

  protected addDatabaseTable(draft: DatabaseTableDraft): void {
    if (this.isAddingDatabaseTable()) return;
    this.store.dispatch(
      projectDetailsActions.databaseTableAddRequested({ projectId: this.projectId(), draft }),
    );
  }

  protected addComponentRelationship(request: CreateComponentRelationshipRequest): void {
    if (this.isAddingRelationship()) return;
    this.store.dispatch(
      projectDetailsActions.componentRelationshipAddRequested({
        projectId: this.projectId(),
        request,
      }),
    );
  }

  protected deleteComponentRelationship(relationshipId: string): void {
    if (this.relationshipDeletingIds().includes(relationshipId)) return;
    this.store.dispatch(
      projectDetailsActions.componentRelationshipDeleteRequested({
        projectId: this.projectId(),
        relationshipId,
      }),
    );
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
