import { DeferBlockBehavior, DeferBlockState, TestBed } from '@angular/core/testing';
import { ActivatedRoute, convertToParamMap, provideRouter } from '@angular/router';
import { MockStore, provideMockStore } from '@ngrx/store/testing';
import { BehaviorSubject } from 'rxjs';
import {
  ProjectContextResponse,
  RepositoryDto,
} from '../../shared/data-access/project/project.types';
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

const id = '0f070293-4040-4d38-8730-8085e49226a1';
const project = {
  id,
  name: 'Payments',
  description: 'Processes payments',
  architectureType: 'serverless' as const,
};
const loaded: ProjectDetailsState = { status: 'success', error: null, project };

// jsdom has no ResizeObserver; Foblex uses it to measure nodes.
class NoopResizeObserver {
  observe(): void {}
  unobserve(): void {}
  disconnect(): void {}
}

function repository(name: string): RepositoryDto {
  return {
    id: `${name}-id`,
    name,
    repositoryUrl: `https://gitlab.com/garage/${name}`,
    provider: 'gitlab',
    defaultBranch: 'develop',
  };
}

function contextWith(repositories: RepositoryDto[]): ProjectContextState {
  const context: ProjectContextResponse = {
    project,
    repositories,
    components: [
      {
        id: 'api',
        repositoryId: null,
        name: 'api',
        componentType: 'SERVICE',
        description: null,
        technology: null,
        sourcePath: null,
      },
    ],
    relationships: [],
    environments: [],
    integrations: [],
    databaseMetadata: [],
  };
  return { projectId: id, context, status: 'success', error: null };
}

describe('ProjectDetailsPage', () => {
  let params: BehaviorSubject<ReturnType<typeof convertToParamMap>>;
  beforeEach(() => {
    params = new BehaviorSubject(convertToParamMap({ projectId: id }));
    return TestBed.configureTestingModule({
      imports: [ProjectDetailsPage],
      deferBlockBehavior: DeferBlockBehavior.Manual,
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
    }).compileComponents();
  });
  function setup(state: ProjectDetailsState, context = initialProjectContextState) {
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

  it('requests the context on entry and when the project changes, but not the project itself', () => {
    const { fixture, dispatch } = setup(initialProjectDetailsState);
    expect(dispatch).toHaveBeenCalledWith(projectContextActions.loadRequested({ projectId: id }));
    params.next(convertToParamMap({ projectId: 'another-id' }));
    expect(dispatch).toHaveBeenLastCalledWith(
      projectContextActions.loadRequested({ projectId: 'another-id' }),
    );
    expect(dispatch).not.toHaveBeenCalledWith(
      expect.objectContaining({ type: actions.loadRequested.type }),
    );
    fixture.destroy();
    dispatch.mockClear();
    params.next(convertToParamMap({ projectId: 'after-destroy' }));
    expect(dispatch).not.toHaveBeenCalled();
  });
  it('retries the latest project ID after the route parameter changes', () => {
    const { element, dispatch } = setup({ project: null, status: 'error', error: 'Offline' });
    params.next(convertToParamMap({ projectId: 'another-id' }));
    element.querySelector<HTMLButtonElement>('button')!.click();
    expect(dispatch).toHaveBeenLastCalledWith(actions.loadRequested({ id: 'another-id' }));
  });
  it('shows loading without stale project information', () => {
    const { element } = setup({ project: null, status: 'loading', error: null });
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
  it('links Configuration to settings and keeps Run Diagnosis visibly unavailable', () => {
    const { element } = setup(loaded);
    const configuration = Array.from(element.querySelectorAll('a')).find((link) =>
      link.textContent?.includes('Configuration'),
    );
    expect(configuration?.getAttribute('href')).toBe(`/projects/${id}/settings`);
    const run = Array.from(element.querySelectorAll('button')).find((button) =>
      button.textContent?.includes('Run Diagnosis'),
    )!;
    expect(run.disabled).toBe(true);
    const note = element.querySelector(`#${run.getAttribute('aria-describedby')}`);
    expect(note?.textContent).toContain('Coming soon');
  });
  it('shows only repository and architecture cards, never invented diagnosis results', () => {
    const { element } = setup(loaded, contextWith([repository('payments')]));
    const labels = Array.from(element.querySelectorAll('app-info-item .label')).map(
      (label) => label.textContent,
    );
    expect(labels).toEqual(['Repository', 'Architecture']);
    expect(element.textContent).not.toMatch(/healthy|bottleneck|last diagnosis/i);
  });
  it('keeps the architecture type visible while the context loads', () => {
    const { element } = setup(loaded, { ...initialProjectContextState, status: 'loading' });
    expect(card(element, 'Repository').querySelector('[role="status"]')).not.toBeNull();
    expect(card(element, 'Architecture').querySelector('.value')?.textContent).toBe('Serverless');
    expect(card(element, 'Architecture').querySelector('.caption')?.textContent).toContain(
      'Loading',
    );
  });
  it('summarizes the primary repository and the architecture size', () => {
    const { element } = setup(loaded, contextWith([repository('payments')]));
    const repo = card(element, 'Repository');
    expect(repo.querySelector('.value')?.textContent).toBe('payments');
    expect(repo.querySelector('.caption')?.textContent).toBe('GitLab · develop');
    expect(card(element, 'Architecture').querySelector('.caption')?.textContent).toBe(
      '1 component · 0 relationships',
    );
  });
  it('mentions additional repositories', () => {
    const { element } = setup(
      loaded,
      contextWith([repository('payments'), repository('web'), repository('ops')]),
    );
    expect(card(element, 'Repository').querySelector('.caption')?.textContent).toBe(
      'GitLab · develop · +2 more',
    );
  });
  it('says when no repositories are connected', () => {
    const { element } = setup(loaded, contextWith([]));
    const repo = card(element, 'Repository');
    expect(repo.querySelector('.value')?.textContent).toBe('No repositories connected');
    expect(repo.querySelector('.caption')).toBeNull();
  });
  it('keeps the header and architecture type when only the context fails, and retries it', () => {
    const { element, dispatch } = setup(loaded, {
      projectId: id,
      context: null,
      status: 'error',
      error: 'Architecture details are unavailable.',
    });
    expect(element.querySelector('h1')?.textContent).toContain('Payments');
    expect(card(element, 'Architecture').querySelector('.value')?.textContent).toBe('Serverless');
    expect(card(element, 'Architecture').querySelector('.caption')).toBeNull();
    expect(card(element, 'Repository').querySelector('.caption.error')).not.toBeNull();
    const alerts = element.querySelectorAll('[role="alert"]');
    expect(alerts).toHaveLength(1);
    expect(alerts[0].textContent).toContain('Architecture details are unavailable.');
    element.querySelector<HTMLButtonElement>('.context-error button')!.click();
    expect(dispatch).toHaveBeenLastCalledWith(
      projectContextActions.reloadRequested({ projectId: id }),
    );
    expect(element.querySelector('.architecture-panel')?.textContent).toContain(
      'The architecture diagram is unavailable.',
    );
  });
  it('shows a loading state in the architecture panel until the context arrives', () => {
    const { element } = setup(loaded, { ...initialProjectContextState, status: 'loading' });
    const panel = element.querySelector('.architecture-panel')!;
    expect(panel.querySelector('[role="status"]')?.textContent).toContain('Loading architecture');
    expect(panel.querySelector('app-architecture-diagram')).toBeNull();
  });
  it('renders the architecture diagram from the loaded context', async () => {
    vi.stubGlobal('ResizeObserver', NoopResizeObserver);
    const { fixture, element } = setup(loaded, contextWith([]));
    const panel = element.querySelector('.architecture-panel')!;
    expect(panel.querySelector('.diagram-skeleton')).not.toBeNull();

    const [diagram] = await fixture.getDeferBlocks();
    await diagram.render(DeferBlockState.Complete);

    expect(panel.querySelector('.architecture-node-name')?.textContent).toBe('api');
    vi.unstubAllGlobals();
  });
  it('reserves labeled sections for teammate-owned features', () => {
    const { element } = setup(loaded);
    const headings = Array.from(element.querySelectorAll('.dashboard-sections h2')).map(
      (heading) => heading.textContent,
    );
    expect(headings).toEqual(['Project Components', 'Database Tables', 'Errors / Findings']);
    expect(element.querySelector('#architecture-heading')?.textContent).toBe('System Architecture');
  });
  it('offers navigation rather than retry for a missing project', () => {
    const { element } = setup({ project: null, status: 'not-found', error: null });
    expect(element.textContent).toContain('Project not found');
    expect(element.querySelector('button')).toBeNull();
  });
  it('retries the current ID after a request error', () => {
    const { element, dispatch } = setup({
      project: null,
      status: 'error',
      error: 'Please try again',
    });
    expect(element.querySelector('[role="alert"]')?.textContent).toContain('Please try again');
    element.querySelector<HTMLButtonElement>('button')!.click();
    expect(dispatch).toHaveBeenLastCalledWith(actions.loadRequested({ id }));
  });
});
