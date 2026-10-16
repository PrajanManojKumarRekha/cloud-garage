import { HttpErrorResponse } from '@angular/common/http';
import { TestBed } from '@angular/core/testing';
import { Action } from '@ngrx/store';
import { provideMockActions } from '@ngrx/effects/testing';
import { of, Subject, throwError } from 'rxjs';
import { ProjectService } from '../../../shared/data-access/project/project.service';
import { Project } from '../../../shared/data-access/project/project.types';
import { projectDetailsActions as actions } from './project-details.actions';
import { ProjectDetailsEffects } from './project-details.effects';
import { initialProjectDetailsState, projectDetailsFeature } from './project-details.reducer';

const project: Project = {
  id: '0f070293-4040-4d38-8730-8085e49226a1',
  name: 'Payments',
  description: 'Payments service',
  architectureType: 'microservices',
};

describe('Project details state', () => {
  it('clears the previous project when loading a new one', () => {
    const loaded = projectDetailsFeature.reducer(
      initialProjectDetailsState,
      actions.loadSucceeded({ project }),
    );
    expect(loaded.project).toEqual(project);
    expect(
      projectDetailsFeature.reducer(loaded, actions.loadRequested({ id: project.id })),
    ).toEqual({ project: null, status: 'loading', error: null });
  });
  it('distinguishes a missing project from a failed request', () => {
    expect(
      projectDetailsFeature.reducer(initialProjectDetailsState, actions.notFound()).status,
    ).toBe('not-found');
    expect(
      projectDetailsFeature.reducer(
        initialProjectDetailsState,
        actions.loadFailed({ error: 'Offline' }),
      ),
    ).toEqual({ project: null, status: 'error', error: 'Offline' });
  });
});

describe('Project details effects', () => {
  let source: Subject<Action>;
  let getProjectById: ReturnType<typeof vi.fn>;
  let effects: ProjectDetailsEffects;
  beforeEach(() => {
    source = new Subject<Action>();
    getProjectById = vi.fn();
    TestBed.configureTestingModule({
      providers: [
        ProjectDetailsEffects,
        provideMockActions(() => source),
        { provide: ProjectService, useValue: { getProjectById } },
      ],
    });
    effects = TestBed.inject(ProjectDetailsEffects);
  });
  afterEach(() => source.complete());

  it('rejects malformed IDs without making a backend request', () => {
    const received: Action[] = [];
    const subscription = effects.loadProject$.subscribe((action) => received.push(action));
    source.next(actions.loadRequested({ id: 'broken-link' }));
    expect(received).toEqual([actions.notFound()]);
    expect(getProjectById).not.toHaveBeenCalled();
    subscription.unsubscribe();
  });

  it('maps HTTP 404 to not-found and allows a subsequent request to succeed', async () => {
    getProjectById
      .mockReturnValueOnce(throwError(() => new HttpErrorResponse({ status: 404 })))
      .mockReturnValueOnce(of(project));
    const received: Action[] = [];
    const subscription = effects.loadProject$.subscribe((action) => received.push(action));
    source.next(actions.loadRequested({ id: project.id }));
    await vi.waitFor(() => expect(received[0]).toEqual(actions.notFound()));
    source.next(actions.loadRequested({ id: project.id }));
    await vi.waitFor(() => expect(received[1]).toEqual(actions.loadSucceeded({ project })));
    subscription.unsubscribe();
  });

  it('reports server failures as retryable errors', async () => {
    getProjectById.mockReturnValue(throwError(() => new HttpErrorResponse({ status: 500 })));
    const received: Action[] = [];
    const subscription = effects.loadProject$.subscribe((action) => received.push(action));
    source.next(actions.loadRequested({ id: project.id }));
    await vi.waitFor(() => expect(received[0]?.type).toBe(actions.loadFailed.type));
    subscription.unsubscribe();
  });

  it('ignores a late response for the previously requested project', async () => {
    const older = new Subject<Project>();
    const newer = { ...project, id: '1f070293-4040-4d38-8730-8085e49226a1' };
    getProjectById.mockReturnValueOnce(older).mockReturnValueOnce(of(newer));
    const received: Action[] = [];
    const subscription = effects.loadProject$.subscribe((action) => received.push(action));
    source.next(actions.loadRequested({ id: project.id }));
    source.next(actions.loadRequested({ id: newer.id }));
    await vi.waitFor(() => expect(received).toEqual([actions.loadSucceeded({ project: newer })]));
    older.next(project);
    expect(older.observed).toBe(false);
    expect(received).toHaveLength(1);
    subscription.unsubscribe();
  });
});
