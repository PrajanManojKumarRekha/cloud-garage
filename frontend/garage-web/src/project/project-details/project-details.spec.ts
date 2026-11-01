import { TestBed } from '@angular/core/testing';
import { HttpErrorResponse } from '@angular/common/http';
import { DiagnosisService } from '../../shared/data-access/diagnosis/diagnosis.service';
import { By } from '@angular/platform-browser';
import { ActivatedRoute, convertToParamMap, provideRouter } from '@angular/router';
import { MockStore, provideMockStore } from '@ngrx/store/testing';
import { BehaviorSubject, of, throwError } from 'rxjs';
import {
  ProjectContextResponse,
  RepositoryDto,
} from '../../shared/data-access/project/project.types';
import { projectDetailsActions as actions } from '../store/project-details/project-details.actions';
import {
  initialProjectDetailsState,
  ProjectDetailsState,
} from '../store/project-details/project-details.reducer';
import { ProjectDetailsPage } from './project-details';
import { ProjectComponents } from './components/project-components/project-components';
import { DatabaseTables } from './components/database-tables/database-tables';
import { LatestFindings } from './components/latest-findings/latest-findings';
import { ComponentDraft } from './components/component-form/component-form';

const id = '0f070293-4040-4d38-8730-8085e49226a1';
const project = {
  id,
  name: 'Payments',
  description: 'Processes payments',
  architectureType: 'serverless' as const,
};

const emptyDetails = (overrides: Partial<ProjectContextResponse> = {}): ProjectContextResponse => ({
  project,
  repositories: [],
  components: [],
  relationships: [],
  environments: [],
  integrations: [],
  databaseMetadata: [],
  ...overrides,
});

const loaded = (details: ProjectContextResponse = emptyDetails()): ProjectDetailsState => ({
  projectId: id,
  details,
  status: 'success',
  error: null,
  updateStatus: 'idle',
  updateError: null,
  componentAddStatus: 'idle',
  componentAddError: null,
  databaseTableAddStatus: 'idle',
  databaseTableAddError: null,
  relationshipAddStatus: 'idle',
  relationshipAddError: null,
  relationshipDeletingIds: [],
  relationshipDeleteError: null,
});

const componentDraft: ComponentDraft = {
  name: 'Project Service',
  componentType: 'SERVICE',
  description: 'Stores project metadata.',
  technology: 'Spring Boot',
  sourcePath: 'backend/project-service',
  repositoryId: null,
};

class NoopResizeObserver {
  observe(): void {}
  unobserve(): void {}
  disconnect(): void {}
}

describe('ProjectDetailsPage', () => {
  let params: BehaviorSubject<ReturnType<typeof convertToParamMap>>;
  let listProjectDiagnoses: ReturnType<typeof vi.fn>;
  let getProjectDiagnosis: ReturnType<typeof vi.fn>;
  beforeEach(() => {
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
        provideMockStore({ initialState: { projectDetails: initialProjectDetailsState } }),
        { provide: ActivatedRoute, useValue: { paramMap: params } },
        { provide: DiagnosisService, useValue: { listProjectDiagnoses, getProjectDiagnosis } },
      ],
    });
  });
  afterEach(() => {
    vi.unstubAllGlobals();
  });
  function setup(state: ProjectDetailsState) {
    const store = TestBed.inject(MockStore);
    store.setState({ projectDetails: state });
    const dispatch = vi.spyOn(store, 'dispatch');
    const fixture = TestBed.createComponent(ProjectDetailsPage);
    fixture.detectChanges();
    return { fixture, dispatch, element: fixture.nativeElement as HTMLElement };
  }
  function componentsPanel(fixture: ReturnType<typeof setup>['fixture']): ProjectComponents {
    return fixture.debugElement.query(By.directive(ProjectComponents))
      .componentInstance as ProjectComponents;
  }

  it('does not dispatch load on init because the route resolver owns loading', () => {
    const { fixture, dispatch } = setup(initialProjectDetailsState);
    expect(dispatch).not.toHaveBeenCalled();
    fixture.destroy();
  });

  it('retries the latest project ID after the route parameter changes', () => {
    const { element, dispatch } = setup({
      ...initialProjectDetailsState,
      status: 'error',
      error: 'Offline',
    });
    params.next(convertToParamMap({ projectId: 'another-id' }));
    element.querySelector<HTMLButtonElement>('button')!.click();
    expect(dispatch).toHaveBeenLastCalledWith(actions.loadRequested({ id: 'another-id' }));
  });

  it('shows loading without stale project information', () => {
    const { element } = setup({
      ...initialProjectDetailsState,
      status: 'loading',
      projectId: id,
    });
    expect(element.querySelector('[role="status"]')?.textContent).toContain('Loading project');
    expect(element.querySelectorAll('.skeleton').length).toBeGreaterThan(0);
    expect(element.querySelector('app-overview-header')).toBeNull();
    expect(element.querySelector('app-info-item')).toBeNull();
  });

  it('shows the project header with a breadcrumb back to the project list', () => {
    const { element } = setup(loaded());
    expect(element.querySelector('h1')?.textContent).toContain('Payments');
    expect(element.textContent).toContain('Processes payments');
    const crumbs = element.querySelectorAll('.breadcrumb li');
    expect(crumbs[0].querySelector('a')?.getAttribute('href')).toBe('/projects');
    expect(crumbs[1].getAttribute('aria-current')).toBe('page');
    expect(crumbs[1].textContent).toContain('Payments');
  });

  it('renders project components from NgRx state', () => {
    const { element } = setup(
      loaded(
        emptyDetails({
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
        }),
      ),
    );

    expect(element.querySelector('app-project-components')).not.toBeNull();
    expect(element.textContent).toContain('Project Service');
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

    const { fixture, element } = setup(
      loaded(
        emptyDetails({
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
        }),
      ),
    );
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

    const { element } = setup(loaded());

    expect(element.querySelector('app-latest-findings')?.textContent).toContain(
      'Latest findings couldn’t be loaded.',
    );
  });

  it('passes database metadata to DatabaseTables', () => {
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
    const { fixture, element } = setup(loaded(emptyDetails({ databaseMetadata: [databaseTable] })));
    const databaseTables = fixture.debugElement.query(By.directive(DatabaseTables))
      .componentInstance as DatabaseTables;

    expect(databaseTables.tables()).toEqual([databaseTable]);
    expect(element.textContent).toContain('users');
  });

  it('dispatches component add, including its repository, without reloading the project', () => {
    const repository: RepositoryDto = {
      id: '5d0f8e2a-3b1c-4f6e-9a7d-2c4b6e8f0a12',
      name: 'test',
      repositoryUrl: 'https://github.com/himson2006/test',
      provider: 'github',
      defaultBranch: 'main',
    };
    const draft = { ...componentDraft, repositoryId: repository.id };
    const { fixture, dispatch } = setup(loaded(emptyDetails({ repositories: [repository] })));
    const panel = componentsPanel(fixture);

    panel.showAddForm();
    fixture.detectChanges();
    panel.addComponent(draft);
    fixture.detectChanges();

    expect(dispatch).toHaveBeenCalledTimes(1);
    expect(dispatch).toHaveBeenCalledWith(
      actions.componentAddRequested({ projectId: id, draft }),
    );
    expect(panel.repositories()).toEqual([repository]);
  });

  it('keeps the dialog open and shows the save error without another project load', () => {
    const { fixture, dispatch, element } = setup({
      ...loaded(),
      componentAddStatus: 'error',
      componentAddError: 'We couldn’t save this component. Please try again.',
    });
    const panel = componentsPanel(fixture);

    panel.showAddForm();
    fixture.detectChanges();
    panel.addComponent(componentDraft);
    fixture.detectChanges();

    expect(element.querySelector('dialog')).not.toBeNull();
    expect(element.querySelector('.save-error')?.textContent).toContain(
      'We couldn’t save this component.',
    );
    expect(dispatch).toHaveBeenCalledTimes(1);
    expect(dispatch).toHaveBeenCalledWith(
      actions.componentAddRequested({ projectId: id, draft: componentDraft }),
    );
  });

  it('dispatches database table add when the form submits', () => {
    const { fixture, dispatch } = setup(loaded());
    const databaseTables = fixture.debugElement.query(By.directive(DatabaseTables))
      .componentInstance as DatabaseTables;

    databaseTables.tableAdded.emit({
      databaseComponentId: '44444444-4444-4444-4444-444444444444',
      tableName: 'orders',
      schemaName: 'public',
      description: null,
    });
    fixture.detectChanges();

    expect(dispatch).toHaveBeenLastCalledWith(
      actions.databaseTableAddRequested({
        projectId: id,
        draft: {
          databaseComponentId: '44444444-4444-4444-4444-444444444444',
          tableName: 'orders',
          schemaName: 'public',
          description: null,
        },
      }),
    );
  });

  it('dispatches relationship add and delete from the components panel', () => {
    const { fixture, dispatch } = setup(loaded());
    const projectComponents = componentsPanel(fixture);
    const request = {
      sourceComponentId: '44444444-4444-4444-4444-444444444444',
      targetComponentId: '55555555-5555-5555-5555-555555555555',
      relationshipType: 'CALLS' as const,
    };

    projectComponents.relationshipAdded.emit(request);
    expect(dispatch).toHaveBeenLastCalledWith(
      actions.componentRelationshipAddRequested({ projectId: id, request }),
    );

    projectComponents.relationshipDeleted.emit('66666666-6666-6666-6666-666666666666');
    expect(dispatch).toHaveBeenLastCalledWith(
      actions.componentRelationshipDeleteRequested({
        projectId: id,
        relationshipId: '66666666-6666-6666-6666-666666666666',
      }),
    );
  });

  it('does not dispatch another relationship add while one is pending', () => {
    const { fixture, dispatch } = setup({ ...loaded(), relationshipAddStatus: 'loading' });
    const projectComponents = componentsPanel(fixture);
    dispatch.mockClear();

    projectComponents.relationshipAdded.emit({
      sourceComponentId: '44444444-4444-4444-4444-444444444444',
      targetComponentId: '55555555-5555-5555-5555-555555555555',
      relationshipType: 'CALLS',
    });

    expect(dispatch).not.toHaveBeenCalled();
  });

  it('offers navigation rather than retry for a missing project', () => {
    const { element } = setup({ ...initialProjectDetailsState, status: 'not-found' });
    expect(element.textContent).toContain('Project not found');
    expect(element.querySelector('button')).toBeNull();
  });

  it('retries the current ID after a request error', () => {
    const { element, dispatch } = setup({
      ...initialProjectDetailsState,
      projectId: id,
      status: 'error',
      error: 'Please try again',
    });
    expect(element.querySelector('[role="alert"]')?.textContent).toContain('Please try again');
    element.querySelector<HTMLButtonElement>('button')!.click();
    expect(dispatch).toHaveBeenLastCalledWith(actions.loadRequested({ id }));
  });
});
