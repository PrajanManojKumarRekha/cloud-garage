import { HttpErrorResponse } from '@angular/common/http';
import { TestBed } from '@angular/core/testing';
import { Action } from '@ngrx/store';
import { provideMockActions } from '@ngrx/effects/testing';
import { MockStore, provideMockStore } from '@ngrx/store/testing';
import { Observable, of, Subject, throwError } from 'rxjs';
import { ProjectService } from '../../../shared/data-access/project/project.service';
import {
  ProjectContextResponse,
  RepositoryDto,
} from '../../../shared/data-access/project/project.types';
import {
  initialProjectDetailsState,
} from '../project-details/project-details.reducer';
import { projectContextActions as actions } from './project-context.actions';
import { ProjectContextEffects } from './project-context.effects';
import {
  initialProjectContextState,
  projectContextFeature,
  ProjectContextState,
} from './project-context.reducer';
import {
  selectArchitectureCounts,
  selectArchitectureGraph,
  selectRepositorySummary,
} from './project-context.selectors';

const projectId = '0f070293-4040-4d38-8730-8085e49226a1';
const otherId = '1f070293-4040-4d38-8730-8085e49226a1';

function repository(name: string): RepositoryDto {
  return {
    id: `${name}-id`,
    name,
    repositoryUrl: `https://github.com/garage/${name}`,
    provider: 'github',
    defaultBranch: 'main',
  };
}

function contextFor(id: string, repositories: RepositoryDto[] = []): ProjectContextResponse {
  return {
    project: { id, name: 'Payments', description: '', architectureType: 'microservices' },
    repositories,
    components: [
      {
        id: 'web',
        repositoryId: null,
        name: 'web',
        componentType: 'FRONTEND',
        description: null,
        technology: null,
        sourcePath: null,
      },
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
    relationships: [
      { id: 'r1', sourceComponentId: 'web', targetComponentId: 'api', relationshipType: 'http' },
    ],
    environments: [],
    integrations: [],
    databaseMetadata: [],
  };
}

describe('Project context state', () => {
  const reduce = projectContextFeature.reducer;
  const loaded: ProjectContextState = {
    projectId,
    context: contextFor(projectId),
    status: 'success',
    error: null,
  };

  it('clears the previous project’s context when a new load starts', () => {
    expect(reduce(loaded, actions.loadStarted({ projectId: otherId }))).toEqual({
      projectId: otherId,
      context: null,
      status: 'loading',
      error: null,
    });
  });

  it('stores the context for the project being loaded', () => {
    const loading = reduce(initialProjectContextState, actions.loadStarted({ projectId }));
    const context = contextFor(projectId);
    expect(reduce(loading, actions.loadSucceeded({ projectId, context }))).toEqual({
      projectId,
      context,
      status: 'success',
      error: null,
    });
  });

  it('discards a late response for a previously selected project', () => {
    const loading = reduce(loaded, actions.loadStarted({ projectId: otherId }));
    const late = reduce(
      loading,
      actions.loadSucceeded({ projectId, context: contextFor(projectId) }),
    );
    expect(late).toBe(loading);
    expect(reduce(loading, actions.loadFailed({ projectId, error: 'late' }))).toBe(loading);
  });

  it('records a failure for the current project', () => {
    const loading = reduce(initialProjectContextState, actions.loadStarted({ projectId }));
    expect(reduce(loading, actions.loadFailed({ projectId, error: 'Offline' }))).toEqual({
      projectId,
      context: null,
      status: 'error',
      error: 'Offline',
    });
  });

  it('restarts loading on an explicit reload', () => {
    expect(reduce(loaded, actions.reloadRequested({ projectId })).status).toBe('loading');
  });
});

describe('Project context selectors', () => {
  it('summarizes the primary repository and how many more exist', () => {
    const many = contextFor(projectId, [repository('api'), repository('web'), repository('ops')]);
    expect(selectRepositorySummary.projector(many)).toEqual({
      primary: many.repositories[0],
      additionalCount: 2,
    });
    expect(selectRepositorySummary.projector(contextFor(projectId, [repository('api')]))).toEqual({
      primary: expect.objectContaining({ name: 'api' }),
      additionalCount: 0,
    });
    expect(selectRepositorySummary.projector(contextFor(projectId))).toEqual({
      primary: null,
      additionalCount: 0,
    });
    expect(selectRepositorySummary.projector(null)).toBeNull();
  });

  it('counts components and relationships', () => {
    expect(selectArchitectureCounts.projector(contextFor(projectId))).toEqual({
      components: 2,
      relationships: 1,
    });
    expect(selectArchitectureCounts.projector(null)).toBeNull();
  });

  it('maps the stored context to an architecture graph', () => {
    expect(selectArchitectureGraph.projector(contextFor(projectId))).toEqual({
      nodes: [
        expect.objectContaining({ id: 'web', label: 'web', type: 'FRONTEND' }),
        expect.objectContaining({ id: 'api', label: 'api', type: 'SERVICE' }),
      ],
      edges: [{ id: 'r1', source: 'web', target: 'api', label: 'HTTP' }],
    });
    expect(selectArchitectureGraph.projector(null)).toEqual({ nodes: [], edges: [] });
  });

  it('reuses the graph until the stored context changes', () => {
    const loadedState = (context: ProjectContextResponse) => ({
      projectDetails: {
        ...initialProjectDetailsState,
        projectId,
        details: context,
        status: 'success' as const,
      },
    });
    const context = contextFor(projectId);
    const first = selectArchitectureGraph(loadedState(context));
    expect(selectArchitectureGraph(loadedState(context))).toBe(first);
    expect(selectArchitectureGraph(loadedState(contextFor(projectId)))).not.toBe(first);
  });
});

describe('Project context effects', () => {
  let source: Subject<Action>;
  let getProjectContext: ReturnType<typeof vi.fn>;
  let store: MockStore;
  let effects: ProjectContextEffects;

  beforeEach(() => {
    source = new Subject<Action>();
    getProjectContext = vi.fn();
    TestBed.configureTestingModule({
      providers: [
        ProjectContextEffects,
        provideMockActions(() => source),
        provideMockStore({ initialState: { projectContext: initialProjectContextState } }),
        { provide: ProjectService, useValue: { getProjectContext } },
      ],
    });
    store = TestBed.inject(MockStore);
    effects = TestBed.inject(ProjectContextEffects);
  });
  afterEach(() => source.complete());

  function collect(effect: Observable<Action>) {
    const received: Action[] = [];
    const subscription = effect.subscribe((action) => received.push(action));
    return { received, subscription };
  }

  it('starts loading a project whose context is not loaded yet', () => {
    const { received, subscription } = collect(effects.startLoad$);
    source.next(actions.loadRequested({ projectId }));
    expect(received).toEqual([actions.loadStarted({ projectId })]);
    subscription.unsubscribe();
  });

  it.each(['success', 'loading'] as const)(
    'reuses context that is already %s for the same project',
    (status) => {
      store.setState({ projectContext: { ...initialProjectContextState, projectId, status } });
      const { received, subscription } = collect(effects.startLoad$);
      source.next(actions.loadRequested({ projectId }));
      expect(received).toEqual([]);
      subscription.unsubscribe();
    },
  );

  it('loads again after a failure or for a different project', () => {
    store.setState({
      projectContext: { ...initialProjectContextState, projectId, status: 'error' },
    });
    const { received, subscription } = collect(effects.startLoad$);
    source.next(actions.loadRequested({ projectId }));
    source.next(actions.loadRequested({ projectId: otherId }));
    expect(received).toEqual([
      actions.loadStarted({ projectId }),
      actions.loadStarted({ projectId: otherId }),
    ]);
    subscription.unsubscribe();
  });

  it('requests the context and reports success', async () => {
    const context = contextFor(projectId);
    getProjectContext.mockReturnValue(of(context));
    const { received, subscription } = collect(effects.loadContext$);
    source.next(actions.loadStarted({ projectId }));
    await vi.waitFor(() =>
      expect(received).toEqual([actions.loadSucceeded({ projectId, context })]),
    );
    expect(getProjectContext).toHaveBeenCalledWith(projectId);
    subscription.unsubscribe();
  });

  it('bypasses the cache on an explicit reload', async () => {
    getProjectContext.mockReturnValue(of(contextFor(projectId)));
    const { received, subscription } = collect(effects.loadContext$);
    source.next(actions.reloadRequested({ projectId }));
    await vi.waitFor(() => expect(received).toHaveLength(1));
    expect(getProjectContext).toHaveBeenCalledTimes(1);
    subscription.unsubscribe();
  });

  it('treats a missing context as a retryable failure and keeps listening', async () => {
    getProjectContext
      .mockReturnValueOnce(throwError(() => new HttpErrorResponse({ status: 404 })))
      .mockReturnValueOnce(of(contextFor(projectId)));
    const { received, subscription } = collect(effects.loadContext$);
    source.next(actions.loadStarted({ projectId }));
    await vi.waitFor(() => expect(received[0]?.type).toBe(actions.loadFailed.type));
    expect(received[0]).toMatchObject({ projectId, error: expect.stringContaining('couldn’t') });
    source.next(actions.reloadRequested({ projectId }));
    await vi.waitFor(() => expect(received[1]?.type).toBe(actions.loadSucceeded.type));
    subscription.unsubscribe();
  });

  it('does not request a context for a malformed project link', () => {
    const { received, subscription } = collect(effects.loadContext$);
    source.next(actions.loadStarted({ projectId: 'broken-link' }));
    expect(received[0]?.type).toBe(actions.loadFailed.type);
    expect(getProjectContext).not.toHaveBeenCalled();
    subscription.unsubscribe();
  });

  it('cancels the request for a previously selected project', async () => {
    const older = new Subject<ProjectContextResponse>();
    const newer = contextFor(otherId);
    getProjectContext.mockReturnValueOnce(older).mockReturnValueOnce(of(newer));
    const { received, subscription } = collect(effects.loadContext$);
    source.next(actions.loadStarted({ projectId }));
    source.next(actions.loadStarted({ projectId: otherId }));
    await vi.waitFor(() =>
      expect(received).toEqual([actions.loadSucceeded({ projectId: otherId, context: newer })]),
    );
    expect(older.observed).toBe(false);
    subscription.unsubscribe();
  });
});
