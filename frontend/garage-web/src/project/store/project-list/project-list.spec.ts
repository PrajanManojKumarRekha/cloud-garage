import { TestBed } from '@angular/core/testing';
import { Action } from '@ngrx/store';
import { provideMockActions } from '@ngrx/effects/testing';
import { Subject } from 'rxjs';
import { PROJECT_API_CLIENT } from '../../shared/project-api-client';
import { ProjectPage } from '../../shared/project-types';
import { projectListActions as actions } from './project-list.actions';
import { ProjectListEffects } from './project-list.effects';
import { initialProjectListState, projectListFeature } from './project-list.reducer';

const page: ProjectPage = {
  content: [],
  page: 1,
  size: 20,
  totalElements: 0,
  totalPages: 0,
  last: true,
};

describe('Project list state', () => {
  const reduce = projectListFeature.reducer;
  it('clears errors and remembers the requested page for retries', () => {
    const state = reduce(
      { ...initialProjectListState, error: 'Failed', status: 'error' },
      actions.loadRequested({ page: 2 }),
    );
    expect(state).toMatchObject({ status: 'loading', error: null, requestedPage: 2 });
    const failed = reduce(state, actions.loadFailed({ error: 'Unavailable' }));
    expect(failed).toMatchObject({ status: 'error', error: 'Unavailable', requestedPage: 2 });
  });
  it('stores an empty successful result separately from an error', () => {
    expect(reduce(initialProjectListState, actions.loadSucceeded({ result: page }))).toMatchObject({
      status: 'success',
      error: null,
      result: page,
    });
  });
});

describe('Project list effects', () => {
  let source: Subject<Action>;
  let listProjects: ReturnType<typeof vi.fn>;
  let effects: ProjectListEffects;
  beforeEach(() => {
    source = new Subject<Action>();
    listProjects = vi.fn();
    TestBed.configureTestingModule({
      providers: [
        ProjectListEffects,
        provideMockActions(() => source),
        { provide: PROJECT_API_CLIENT, useValue: { listProjects } },
      ],
    });
    effects = TestBed.inject(ProjectListEffects);
  });
  afterEach(() => source.complete());

  it('loads the requested page and recovers after a failed request', async () => {
    listProjects.mockRejectedValueOnce(new Error('network')).mockResolvedValueOnce(page);
    const received: Action[] = [];
    const subscription = effects.loadProjects$.subscribe((action) => received.push(action));
    source.next(actions.loadRequested({ page: 1 }));
    await vi.waitFor(() => expect(received[0]?.type).toBe(actions.loadFailed.type));
    source.next(actions.loadRequested({ page: 1 }));
    await vi.waitFor(() => expect(received[1]).toEqual(actions.loadSucceeded({ result: page })));
    expect(listProjects).toHaveBeenNthCalledWith(2, 1);
    subscription.unsubscribe();
  });

  it('ignores an older response after a newer page is requested', async () => {
    let resolveOld!: (value: ProjectPage) => void;
    listProjects
      .mockReturnValueOnce(
        new Promise<ProjectPage>((resolve) => {
          resolveOld = resolve;
        }),
      )
      .mockResolvedValueOnce(page);
    const received: Action[] = [];
    const subscription = effects.loadProjects$.subscribe((action) => received.push(action));
    source.next(actions.loadRequested({ page: 0 }));
    source.next(actions.loadRequested({ page: 1 }));
    await vi.waitFor(() => expect(received).toEqual([actions.loadSucceeded({ result: page })]));
    resolveOld({ ...page, page: 0 });
    await Promise.resolve();
    await Promise.resolve();
    expect(received).toHaveLength(1);
    subscription.unsubscribe();
  });
});
