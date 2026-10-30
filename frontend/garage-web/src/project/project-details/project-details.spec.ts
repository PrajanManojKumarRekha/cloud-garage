import { TestBed } from '@angular/core/testing';
import { By } from '@angular/platform-browser';
import { ActivatedRoute, convertToParamMap, provideRouter } from '@angular/router';
import { MockStore, provideMockStore } from '@ngrx/store/testing';
import { BehaviorSubject } from 'rxjs';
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

class NoopResizeObserver {
  observe(): void {}
  unobserve(): void {}
  disconnect(): void {}
}

describe('ProjectDetailsPage', () => {
  let params: BehaviorSubject<ReturnType<typeof convertToParamMap>>;
  beforeEach(() => {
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

  it('passes the temporary latest findings presentation data to the panel', () => {
    const { fixture, element } = setup(loaded);
    const latestFindings = fixture.debugElement.query(By.directive(LatestFindings))
      .componentInstance as LatestFindings;

    expect(latestFindings.findings()).toHaveLength(3);
    expect(element.textContent).toContain('N+1 queries in predictions');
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
  it('shows a newly added component for the current page session', () => {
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
        databaseMetadata: [],
      },
    };

    const { fixture, element } = setup(loaded, context);
    const componentDraft = {
      name: 'Project Service',
      componentType: 'SERVICE' as const,
      description: 'Stores project metadata.',
      technology: 'Spring Boot',
      sourcePath: 'backend/project-service',
      repositoryId: null,
    };
    const projectComponents = fixture.debugElement.query(By.directive(ProjectComponents))
      .componentInstance as ProjectComponents;

    projectComponents.componentAdded.emit(componentDraft);
    fixture.detectChanges();

    expect(element.textContent).toContain('Project Service');
    expect(element.textContent).toContain('Spring Boot');
    expect(element.textContent).toContain('backend/project-service');
    expect(projectComponents.components()).toEqual([
      expect.objectContaining({ id: expect.any(String), ...componentDraft }),
    ]);
  });
  it('clears locally added components when the project changes', () => {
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
        databaseMetadata: [],
      },
    };

    const { fixture, element } = setup(loaded, context);
    const projectComponents = fixture.debugElement.query(By.directive(ProjectComponents))
      .componentInstance as ProjectComponents;

    projectComponents.componentAdded.emit({
      name: 'Project Service',
      componentType: 'SERVICE',
      description: 'Stores project metadata.',
      technology: 'Spring Boot',
      sourcePath: 'backend/project-service',
      repositoryId: null,
    });
    fixture.detectChanges();
    expect(element.textContent).toContain('Project Service');

    params.next(convertToParamMap({ projectId: 'another-id' }));
    fixture.detectChanges();

    expect(element.textContent).not.toContain('Project Service');
    expect(element.textContent).toContain('No components have been configured yet.');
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
