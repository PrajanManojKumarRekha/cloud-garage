import { TitleCasePipe } from '@angular/common';
import { Component, computed, inject } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { Store } from '@ngrx/store';
import { map } from 'rxjs';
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
import { LatestFindings } from './components/latest-findings/latest-findings';
import { ComponentDraft } from './components/component-form/component-form';
import { DatabaseTableDraft } from './components/database-table-form/database-table-form';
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
  );

  private readonly projectId = toSignal(this.projectId$, { initialValue: '' });

  protected readonly project = this.store.selectSignal(projectDetailsFeature.selectProject);
  protected readonly status = this.store.selectSignal(projectDetailsFeature.selectStatus);
  protected readonly error = this.store.selectSignal(projectDetailsFeature.selectError);
  protected readonly architectureGraph = this.store.selectSignal(selectArchitectureGraph);
  protected readonly projectComponents = this.store.selectSignal(selectProjectComponents);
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
  protected readonly isAddingComponent = computed(
    () => this.componentAddStatus() === 'loading',
  );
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
  protected readonly latestFindings = MOCK_LATEST_FINDINGS;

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
}
