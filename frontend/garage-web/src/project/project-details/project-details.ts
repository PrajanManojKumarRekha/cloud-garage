import { TitleCasePipe } from '@angular/common';
import { Component, inject } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { Store } from '@ngrx/store';
import { map } from 'rxjs';
import { InfoItem } from '../../shared/components/ui/info-item/info-item';
import { PageHeader } from '../../shared/components/ui/page-header/page-header';
import { projectDetailsActions } from '../store/project-details/project-details.actions';
import { projectDetailsFeature } from '../store/project-details/project-details.reducer';
import { ErrorPanel } from '../../shared/components/ui/error-panel/error-panel';
import { OverviewHeader } from './components/overview-header/overview-header';
import { ComponentType } from '../../shared/data-access/project/project.types';
import { ArchitectureDiagram } from './components/architecture-diagram/architecture-diagram';
import { ArchitectureGraph } from '../utils/architecture-graph.mapper';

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
  private readonly projectId = toSignal(
    inject(ActivatedRoute).paramMap.pipe(map((params) => params.get('projectId') ?? '')),
    { initialValue: '' },
  );

  protected readonly project = this.store.selectSignal(projectDetailsFeature.selectProject);
  protected readonly status = this.store.selectSignal(projectDetailsFeature.selectStatus);
  protected readonly error = this.store.selectSignal(projectDetailsFeature.selectError);

  // Owned by teammates; these containers reserve their place in the dashboard layout.
  protected readonly teammateSections = [
    { id: 'project-components-heading', title: 'Project Components' },
    { id: 'database-tables-heading', title: 'Database Tables' },
    { id: 'errors-findings-heading', title: 'Errors / Findings' },
  ];

  protected readonly architectureGraph: ArchitectureGraph = {
    nodes: [
      {
        id: 'frontend',
        label: 'Angular Frontend',
        type: 'frontend' as ComponentType,
        typeLabel: 'Frontend',
        fallback: false,
      },
      {
        id: 'gateway',
        label: 'API Gateway',
        type: 'service' as ComponentType,
        typeLabel: 'Service',
        fallback: false,
      },
      {
        id: 'project-service',
        label: 'Project Service',
        type: 'service' as ComponentType,
        typeLabel: 'Service',
        fallback: false,
      },
      {
        id: 'database',
        label: 'PostgreSQL',
        type: 'database' as ComponentType,
        typeLabel: 'Database',
        fallback: false,
      },
      {
        id: 'redis',
        label: 'Redis Cache',
        type: 'CACHE' as ComponentType,
        typeLabel: 'Cache',
        fallback: false,
      },
    ],
    edges: [
      {
        id: 'edge-1',
        source: 'frontend',
        target: 'gateway',
        label: 'HTTP Requests',
      },
      {
        id: 'edge-2',
        source: 'gateway',
        target: 'project-service',
        label: 'REST API',
      },
      {
        id: 'edge-3',
        source: 'project-service',
        target: 'database',
        label: 'SQL Queries',
      },
      {
        id: 'edge-4',
        source: 'project-service',
        target: 'redis',
        label: 'Cache Read/Write',
      },
    ],
  };

  protected retry(): void {
    this.store.dispatch(projectDetailsActions.loadRequested({ id: this.projectId() }));
  }
}
