import { TestBed } from '@angular/core/testing';
import { HttpErrorResponse } from '@angular/common/http';
import { ProjectService } from '../../shared/data-access/project/project.service';
import { RepositoryDto } from '../../shared/data-access/project/project.types';
import { DiagnosisService } from '../../shared/data-access/diagnosis/diagnosis.service';
import { By } from '@angular/platform-browser';
import { ActivatedRoute, convertToParamMap, provideRouter } from '@angular/router';
import { MockStore, provideMockStore } from '@ngrx/store/testing';
import { BehaviorSubject, of, throwError } from 'rxjs';
import { projectContextActions } from '../store/project-context/project-context.actions';
import {
  initialProjectContextState,
  ProjectContextState,
} from '../store/project-context/project-context.reducer';
import { projectDetailsActions as actions } from '../store/project-details/project-details.actions';
import {
  initialProjectDetailsState,
  ProjectDetailsState,
} from '../store/project-details/project-details.reducer';
import { ProjectDetailsPage } from './project-details';
import { ProjectComponents } from './components/project-components/project-components';
import { DatabaseTables } from './components/database-tables/database-tables';
import { LatestFindings } from './components/latest-findings/latest-findings';

const id = '0f070293-4040-4d38-8730-8085e49226a1';
const project = {
  id,
  name: 'Payments',
  description: 'Processes payments',
  architectureType: 'serverless' as const,
};
const loaded: ProjectDetailsState = {
  status: 'success',
  error: null,
  project,
  updateStatus: 'idle',
  updateError: null,
};

function loadedContext(repositories: RepositoryDto[] = []): ProjectContextState {
  return {
    projectId: id,
    status: 'success',
    error: null,
    context: {
      project,
      repositories,
      components: [],
      relationships: [],
      environments: [],
      integrations: [],
      databaseMetadata: [],
    },
  };
}

class NoopResizeObserver {
  observe(): void {}
  unobserve(): void {}
  disconnect(): void {}
}

describe('ProjectDetailsPage', () => {
  let params: BehaviorSubject<ReturnType<typeof convertToParamMap>>;
  let createComponent: ReturnType<typeof vi.fn>;
  let listProjectDiagnoses: ReturnType<typeof vi.fn>;
  let getProjectDiagnosis: ReturnType<typeof vi.fn>;
  beforeEach(() => {
    createComponent = vi.fn();
    listProjectDiagnoses = vi
      .fn()
      .mockReturnValue(
        of({ content: [], page: 0, size: 20, totalElements: 0, totalPages: 0, last: true }),
      );
    getProjectDiagnosis = vi.fn();
    vi.stubGlobal('ResizeObserver', NoopResizeObserver);
    params = new BehaviorSubject(convertToParamMap({ projectId: id }));
    TestBed.configureTestingModule({
      imports: [ProjectDetailsPage],
      providers: [
        provideRouter([]),
        provideMockStore({
          initialState: {
            projectDetails: initialProjectDetailsState,
            projectContext: initialProjectContextState,
          },
        }),
        { provide: ActivatedRoute, useValue: { paramMap: params } },
        { provide: ProjectService, useValue: { createComponent } },
        { provide: DiagnosisService, useValue: { listProjectDiagnoses, getProjectDiagnosis } },
      ],
    });
  });
  afterEach(() => {
    vi.unstubAllGlobals();
  });
  function setup(
    state: ProjectDetailsState,
    context: ProjectContextState = initialProjectContextState,
  ) {
    const store = TestBed.inject(MockStore);
    store.setState({ projectDetails: state, projectContext: context });
    const dispatch = vi.spyOn(store, 'dispatch');
    const fixture = TestBed.createComponent(ProjectDetailsPage);
    fixture.detectChanges();
    return { fixture, dispatch, element: fixture.nativeElement as HTMLElement };
  }
  function card(element: HTMLElement, label: string) {
    return Array.from(element.querySelectorAll('app-info-item')).find(
      (item) => item.querySelector('.label')?.textContent === label,
    ) as HTMLElement;
  }

  it('requests project context on entry and when the project changes', () => {
    const { fixture, dispatch } = setup(initialProjectDetailsState);
    expect(dispatch).toHaveBeenCalledWith(projectContextActions.loadRequested({ projectId: id }));
    params.next(convertToParamMap({ projectId: 'another-id' }));
    expect(dispatch).toHaveBeenLastCalledWith(
      projectContextActions.loadRequested({ projectId: 'another-id' }),
    );
    fixture.destroy();
  });
  it('retries the latest project ID after the route parameter changes', () => {
    const { element, dispatch } = setup({
      project: null,
      status: 'error',
      error: 'Offline',
      updateStatus: 'idle',
      updateError: null,
    });
    params.next(convertToParamMap({ projectId: 'another-id' }));
    element.querySelector<HTMLButtonElement>('button')!.click();
    expect(dispatch).toHaveBeenLastCalledWith(actions.loadRequested({ id: 'another-id' }));
  });
  it('shows loading without stale project information', () => {
    const { element } = setup({
      project: null,
      status: 'loading',
      error: null,
      updateStatus: 'idle',
      updateError: null,
    });
    expect(element.querySelector('[role="status"]')?.textContent).toContain('Loading project');
    expect(element.querySelectorAll('.skeleton').length).toBeGreaterThan(0);
    expect(element.querySelector('app-overview-header')).toBeNull();
    expect(element.querySelector('app-info-item')).toBeNull();
  });
  it('shows the project header with a breadcrumb back to the project list', () => {
    const { element } = setup(loaded);
    expect(element.querySelector('h1')?.textContent).toContain('Payments');
    expect(element.textContent).toContain('Processes payments');
    const crumbs = element.querySelectorAll('.breadcrumb li');
    expect(crumbs[0].querySelector('a')?.getAttribute('href')).toBe('/projects');
    expect(crumbs[1].getAttribute('aria-current')).toBe('page');
    expect(crumbs[1].textContent).toContain('Payments');
  });
  it('does not offer Configuration or Run Diagnosis on the overview', () => {
    const { element } = setup(loaded);
    expect(element.textContent).not.toContain('Configuration');
    expect(element.textContent).not.toContain('Run Diagnosis');
  });
  it('places the project header and info items beside the architecture diagram', () => {
    const { element } = setup(loaded);
    const info = element.querySelector('.project-info')!;
    expect(info.querySelector('.project-header h1')?.textContent).toContain('Payments');
    expect(info.querySelector('.project-header .description')?.textContent).toContain(
      'Processes payments',
    );
    const labels = Array.from(info.querySelectorAll('.project-info-grid app-info-item .label')).map(
      (label) => label.textContent,
    );
    expect(labels).toEqual(['Repository', 'Architecture']);
    expect(card(element, 'Architecture').querySelector('.value')?.textContent).toBe('Serverless');
    expect(element.querySelector('app-architecture-diagram')).not.toBeNull();
    expect(element.textContent).not.toMatch(/healthy|bottleneck|last diagnosis/i);
  });
  it('renders project components and preserves the remaining teammate sections', () => {
    const context: ProjectContextState = {
      projectId: id,
      status: 'success',
      error: null,
      context: {
        project,
        repositories: [],
        components: [
          {
            id: 'component-1',
            repositoryId: null,
            name: 'Project Service',
            componentType: 'SERVICE',
            description: 'Stores project metadata.',
            technology: 'Spring Boot',
            sourcePath: 'backend/project-service',
          },
        ],
        relationships: [],
        environments: [],
        integrations: [],
        databaseMetadata: [],
      },
    };

    const { element } = setup(loaded, context);

    expect(element.querySelector('app-project-components')).not.toBeNull();
    expect(element.querySelector('app-database-tables')).not.toBeNull();
    expect(element.querySelector('app-latest-findings')).not.toBeNull();
    expect(element.textContent).toContain('Project Service');

    const headings = Array.from(element.querySelectorAll('.dashboard-sections h2')).map(
      (heading) => heading.textContent,
    );

    expect(headings).not.toContain('Errors / Findings');
  });

  it('shows the top recommendations of the latest completed diagnosis in Latest findings', () => {
    listProjectDiagnoses.mockReturnValue(
      of({
        content: [
          {
            id: 'running-run',
            projectId: id,
            goal: 'A newer run',
            status: 'RUNNING',
            createdAt: '2026-10-31T23:30:00Z',
            completedAt: null,
            findingCount: null,
            topBottleneckType: null,
          },
          {
            id: 'completed-run',
            projectId: id,
            goal: 'Make checkout faster',
            status: 'COMPLETED',
            createdAt: '2026-10-31T23:27:00Z',
            completedAt: '2026-10-31T23:28:05Z',
            findingCount: 1,
            topBottleneckType: 'database',
          },
        ],
        page: 0,
        size: 20,
        totalElements: 2,
        totalPages: 1,
        last: true,
      }),
    );
    getProjectDiagnosis.mockReturnValue(
      of({
        id: 'completed-run',
        status: 'COMPLETED',
        recommendations: [
          {
            rank: 1,
            title: 'Add an index for customer lookup',
            bottleneck: { type: 'database', componentId: 'service-id' },
            rationale: 'The lookup can scan many records.',
            proposedChange: 'Add an index on the customer lookup column.',
            strategy: 'indexing',
            expectedGain: { metric: 'latencyP95', estimatedImprovementPercent: 25 },
            synergiesWith: [],
            conflictsWith: [],
          },
        ],
      }),
    );
    const base = loadedContext();
    const context: ProjectContextState = {
      ...base,
      context: base.context && {
        ...base.context,
        components: [
          {
            id: 'service-id',
            repositoryId: null,
            name: 'Checkout API',
            componentType: 'SERVICE',
            description: null,
            technology: null,
            sourcePath: null,
          },
        ],
      },
    };

    const { fixture, element } = setup(loaded, context);
    const latestFindings = fixture.debugElement.query(By.directive(LatestFindings))
      .componentInstance as LatestFindings;
    const panelText = element.querySelector('app-latest-findings')?.textContent;

    expect(getProjectDiagnosis).toHaveBeenCalledWith(id, 'completed-run');
    expect(latestFindings.findings()).toHaveLength(1);
    expect(panelText).toContain('Add an index for customer lookup');
    expect(panelText).toContain('Checkout API');
    expect(panelText).toContain('Est. 25% on latencyP95');
    expect(panelText).not.toContain('N+1 queries in predictions');
  });

  it('explains in Latest findings when the diagnoses cannot be loaded', () => {
    listProjectDiagnoses.mockReturnValue(throwError(() => new HttpErrorResponse({ status: 503 })));

    const { element } = setup(loaded);

    expect(element.querySelector('app-latest-findings')?.textContent).toContain(
      'Latest findings couldn’t be loaded.',
    );
  });

  it('passes project-context database metadata to DatabaseTables', () => {
    const databaseTable = {
      id: 'users',
      databaseComponentId: 'database',
      tableName: 'users',
      schemaName: 'public',
      description: null,
      columns: [],
      foreignKeys: [],
      indexes: [],
      createdAt: '',
      updatedAt: '',
    };
    const context: ProjectContextState = {
      projectId: id,
      status: 'success',
      error: null,
      context: {
        project,
        repositories: [],
        components: [],
        relationships: [],
        environments: [],
        integrations: [],
        databaseMetadata: [databaseTable],
      },
    };

    const { fixture, element } = setup(loaded, context);
    const databaseTables = fixture.debugElement.query(By.directive(DatabaseTables))
      .componentInstance as DatabaseTables;

    expect(databaseTables.tables()).toEqual([databaseTable]);
    expect(element.textContent).toContain('users');
  });

  const componentDraft = {
    name: 'Project Service',
    componentType: 'SERVICE' as const,
    description: 'Stores project metadata.',
    technology: 'Spring Boot',
    sourcePath: 'backend/project-service',
    repositoryId: null,
  };

  function componentsPanel(fixture: ReturnType<typeof setup>['fixture']): ProjectComponents {
    return fixture.debugElement.query(By.directive(ProjectComponents))
      .componentInstance as ProjectComponents;
  }

  it('saves a new component, closes the dialog and reloads the project context', () => {
    createComponent.mockReturnValue(of({ id: 'c1', ...componentDraft }));
    const { fixture, dispatch, element } = setup(loaded, loadedContext());
    const panel = componentsPanel(fixture);

    panel.showAddForm();
    fixture.detectChanges();
    panel.addComponent(componentDraft);
    fixture.detectChanges();

    expect(createComponent).toHaveBeenCalledWith(id, componentDraft);
    expect(dispatch).toHaveBeenCalledWith(projectContextActions.reloadRequested({ projectId: id }));
    expect(element.querySelector('dialog')).toBeNull();
  });

  it('keeps the dialog open with an error when the save fails', () => {
    createComponent.mockReturnValue(
      throwError(() => new HttpErrorResponse({ status: 400, statusText: 'Bad Request' })),
    );
    const { fixture, dispatch, element } = setup(loaded, loadedContext());
    const panel = componentsPanel(fixture);

    panel.showAddForm();
    fixture.detectChanges();
    panel.addComponent(componentDraft);
    fixture.detectChanges();

    expect(element.querySelector('dialog')).not.toBeNull();
    expect(element.querySelector('.save-error')?.textContent).toContain(
      'We couldn’t save this component.',
    );
    expect(dispatch).not.toHaveBeenCalledWith(
      projectContextActions.reloadRequested({ projectId: id }),
    );
  });

  it('passes the linked repositories to the components panel', () => {
    const repository: RepositoryDto = {
      id: '5d0f8e2a-3b1c-4f6e-9a7d-2c4b6e8f0a12',
      name: 'test',
      repositoryUrl: 'https://github.com/himson2006/test',
      provider: 'github',
      defaultBranch: 'main',
    };
    const { fixture } = setup(loaded, loadedContext([repository]));

    expect(componentsPanel(fixture).repositories()).toEqual([repository]);
  });

  it('offers navigation rather than retry for a missing project', () => {
    const { element } = setup({
      project: null,
      status: 'not-found',
      error: null,
      updateStatus: 'idle',
      updateError: null,
    });
    expect(element.textContent).toContain('Project not found');
    expect(element.querySelector('button')).toBeNull();
  });
  it('retries the current ID after a request error', () => {
    const { element, dispatch } = setup({
      project: null,
      status: 'error',
      error: 'Please try again',
      updateStatus: 'idle',
      updateError: null,
    });
    expect(element.querySelector('[role="alert"]')?.textContent).toContain('Please try again');
    element.querySelector<HTMLButtonElement>('button')!.click();
    expect(dispatch).toHaveBeenLastCalledWith(actions.loadRequested({ id }));
  });
});
