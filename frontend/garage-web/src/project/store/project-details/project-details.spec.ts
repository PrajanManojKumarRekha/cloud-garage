import { HttpErrorResponse } from '@angular/common/http';
import { TestBed } from '@angular/core/testing';
import { Action } from '@ngrx/store';
import { provideMockActions } from '@ngrx/effects/testing';
import { firstValueFrom, of, Subject, throwError } from 'rxjs';
import { ProjectService } from '../../../shared/data-access/project/project.service';
import {
  ComponentRelationshipDto,
  CreateComponentRelationshipRequest,
  Project,
  ProjectComponentDto,
  ProjectContextResponse,
  ProjectDraft,
} from '../../../shared/data-access/project/project.types';
import { ComponentDraft } from '../../project-details/components/component-form/component-form';
import { projectDetailsActions as actions } from './project-details.actions';
import { ProjectDetailsEffects } from './project-details.effects';
import {
  initialProjectDetailsState,
  projectDetailsFeature,
  ProjectDetailsState,
} from './project-details.reducer';
import {
  selectArchitectureGraph,
  selectOutgoingRelationshipsByComponent,
  selectProjectComponents,
  selectProjectDatabaseTables,
  selectProjectRelationships,
} from './project-details.selectors';

const project: Project = {
  id: '0f070293-4040-4d38-8730-8085e49226a1',
  name: 'Payments',
  description: 'Payments service',
  architectureType: 'microservices',
};

const emptyContext = (overrides: Partial<ProjectContextResponse> = {}): ProjectContextResponse => ({
  project,
  repositories: [],
  components: [],
  relationships: [],
  environments: [],
  integrations: [],
  databaseMetadata: [],
  ...overrides,
});

describe('Project details state', () => {
  it('clears the previous project when loading a new one', () => {
    const loaded = projectDetailsFeature.reducer(
      initialProjectDetailsState,
      actions.loadSucceeded({ id: project.id, details: emptyContext() }),
    );
    expect(loaded.details?.project).toEqual(project);
    expect(
      projectDetailsFeature.reducer(loaded, actions.loadRequested({ id: project.id })),
    ).toEqual({
      projectId: project.id,
      details: null,
      status: 'loading',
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
    ).toEqual({
      projectId: null,
      details: null,
      status: 'error',
      error: 'Offline',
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
  });

  it('replaces the selected project with the successful update response', () => {
    const updatedProject: Project = {
      ...project,
      name: 'Updated payments',
      description: 'Updated description',
      architectureType: 'hybrid',
    };
    const loaded = projectDetailsFeature.reducer(
      initialProjectDetailsState,
      actions.loadSucceeded({ id: project.id, details: emptyContext() }),
    );
    const saving = projectDetailsFeature.reducer(
      loaded,
      actions.updateRequested({
        id: project.id,
        draft: {
          name: updatedProject.name,
          description: updatedProject.description,
          architectureType: updatedProject.architectureType,
        },
      }),
    );

    expect(saving.details?.project).toEqual(project);
    expect(saving.status).toBe('success');
    expect(saving.updateStatus).toBe('loading');

    const saved = projectDetailsFeature.reducer(
      saving,
      actions.updateSucceeded({ id: project.id, project: updatedProject }),
    );
    expect(saved.details?.project).toEqual(updatedProject);
    expect(saved.details?.components).toEqual([]);
    expect(saved.status).toBe('success');
    expect(saved.updateStatus).toBe('success');
  });

  it('appends a persisted component without replacing other details', () => {
    const component: ProjectComponentDto = {
      id: '44444444-4444-4444-4444-444444444444',
      repositoryId: null,
      name: 'Orders',
      componentType: 'SERVICE',
      description: null,
      technology: 'Java',
      sourcePath: null,
    };
    const loaded = projectDetailsFeature.reducer(
      initialProjectDetailsState,
      actions.loadSucceeded({ id: project.id, details: emptyContext() }),
    );
    const saved = projectDetailsFeature.reducer(
      loaded,
      actions.componentAddSucceeded({ projectId: project.id, component }),
    );

    expect(selectProjectComponents.projector(saved.details)).toEqual([
      expect.objectContaining({ id: component.id, name: 'Orders' }),
    ]);
  });

  it('ignores component add success for a different project', () => {
    const loaded = projectDetailsFeature.reducer(
      initialProjectDetailsState,
      actions.loadSucceeded({ id: project.id, details: emptyContext() }),
    );
    const unchanged = projectDetailsFeature.reducer(
      loaded,
      actions.componentAddSucceeded({
        projectId: '1f070293-4040-4d38-8730-8085e49226a1',
        component: {
          id: '44444444-4444-4444-4444-444444444444',
          repositoryId: null,
          name: 'Orders',
          componentType: 'SERVICE',
          description: null,
          technology: null,
          sourcePath: null,
        },
      }),
    );
    expect(unchanged).toBe(loaded);
  });

  it('appends database tables to metadata', () => {
    const loaded = projectDetailsFeature.reducer(
      initialProjectDetailsState,
      actions.loadSucceeded({ id: project.id, details: emptyContext() }),
    );
    const saved = projectDetailsFeature.reducer(
      loaded,
      actions.databaseTableAddSucceeded({
        projectId: project.id,
        table: {
          id: '55555555-5555-5555-5555-555555555555',
          databaseComponentId: '44444444-4444-4444-4444-444444444444',
          tableName: 'orders',
          schemaName: 'public',
          description: null,
          columns: [],
          foreignKeys: [],
          indexes: [],
          createdAt: '2026-01-01T00:00:00.000Z',
          updatedAt: '2026-01-01T00:00:00.000Z',
        },
      }),
    );
    expect(selectProjectDatabaseTables.projector(saved.details)).toHaveLength(1);
  });
});

describe('Project details component relationships', () => {
  const orders: ProjectComponentDto = {
    id: '44444444-4444-4444-4444-444444444444',
    repositoryId: null,
    name: 'Orders',
    componentType: 'SERVICE',
    description: null,
    technology: 'Java',
    sourcePath: null,
  };
  const ordersDb: ProjectComponentDto = {
    ...orders,
    id: '55555555-5555-5555-5555-555555555555',
    name: 'Orders DB',
    componentType: 'DATABASE',
  };
  const existing: ComponentRelationshipDto = {
    id: '66666666-6666-6666-6666-666666666666',
    sourceComponentId: orders.id,
    targetComponentId: ordersDb.id,
    relationshipType: 'READS_FROM',
  };
  const created: ComponentRelationshipDto = {
    id: '77777777-7777-7777-7777-777777777777',
    sourceComponentId: orders.id,
    targetComponentId: ordersDb.id,
    relationshipType: 'WRITES_TO',
  };
  const request: CreateComponentRelationshipRequest = {
    sourceComponentId: orders.id,
    targetComponentId: ordersDb.id,
    relationshipType: 'WRITES_TO',
  };

  function loadedState() {
    return projectDetailsFeature.reducer(
      initialProjectDetailsState,
      actions.loadSucceeded({
        id: project.id,
        details: emptyContext({
          components: [orders, ordersDb],
          relationships: [existing],
        }),
      }),
    );
  }

  function featureState(state: ProjectDetailsState) {
    return { projectDetails: state };
  }

  it('appends the created relationship and leaves unrelated project data untouched', () => {
    const loaded = loadedState();
    const saving = projectDetailsFeature.reducer(
      loaded,
      actions.componentRelationshipAddRequested({ projectId: project.id, request }),
    );
    expect(saving.relationshipAddStatus).toBe('loading');
    expect(saving.details).toBe(loaded.details);

    const saved = projectDetailsFeature.reducer(
      saving,
      actions.componentRelationshipAddSucceeded({ projectId: project.id, relationship: created }),
    );

    expect(saved.details?.relationships).toEqual([existing, created]);
    expect(saved.details?.components).toBe(loaded.details?.components);
    expect(saved.details?.project).toBe(loaded.details?.project);
    expect(saved.relationshipAddStatus).toBe('success');
  });

  it('keeps existing relationships when creation fails', () => {
    const loaded = loadedState();
    const failed = projectDetailsFeature.reducer(
      projectDetailsFeature.reducer(
        loaded,
        actions.componentRelationshipAddRequested({ projectId: project.id, request }),
      ),
      actions.componentRelationshipAddFailed({
        projectId: project.id,
        error: 'This relationship already exists.',
      }),
    );

    expect(failed.details).toBe(loaded.details);
    expect(failed.relationshipAddStatus).toBe('error');
    expect(failed.relationshipAddError).toBe('This relationship already exists.');
  });

  it('removes only the deleted relationship once the backend confirms it', () => {
    const withTwo = projectDetailsFeature.reducer(
      loadedState(),
      actions.componentRelationshipAddSucceeded({ projectId: project.id, relationship: created }),
    );
    const deleting = projectDetailsFeature.reducer(
      withTwo,
      actions.componentRelationshipDeleteRequested({
        projectId: project.id,
        relationshipId: existing.id,
      }),
    );
    expect(deleting.relationshipDeletingIds).toEqual([existing.id]);
    expect(deleting.details?.relationships).toEqual([existing, created]);

    const deleted = projectDetailsFeature.reducer(
      deleting,
      actions.componentRelationshipDeleteSucceeded({
        projectId: project.id,
        relationshipId: existing.id,
      }),
    );

    expect(deleted.details?.relationships).toEqual([created]);
    expect(deleted.details?.components).toBe(withTwo.details?.components);
    expect(deleted.relationshipDeletingIds).toEqual([]);
  });

  it('keeps the relationship when deletion fails', () => {
    const loaded = loadedState();
    const failed = projectDetailsFeature.reducer(
      projectDetailsFeature.reducer(
        loaded,
        actions.componentRelationshipDeleteRequested({
          projectId: project.id,
          relationshipId: existing.id,
        }),
      ),
      actions.componentRelationshipDeleteFailed({
        projectId: project.id,
        relationshipId: existing.id,
        error: 'Offline',
      }),
    );

    expect(failed.details).toBe(loaded.details);
    expect(failed.relationshipDeletingIds).toEqual([]);
    expect(failed.relationshipDeleteError).toBe('Offline');
  });

  it('ignores relationship results for a different project', () => {
    const loaded = loadedState();
    const otherProjectId = '1f070293-4040-4d38-8730-8085e49226a1';

    expect(
      projectDetailsFeature.reducer(
        loaded,
        actions.componentRelationshipAddSucceeded({
          projectId: otherProjectId,
          relationship: created,
        }),
      ),
    ).toBe(loaded);
    expect(
      projectDetailsFeature.reducer(
        loaded,
        actions.componentRelationshipDeleteSucceeded({
          projectId: otherProjectId,
          relationshipId: existing.id,
        }),
      ),
    ).toBe(loaded);
  });

  it('groups outgoing relationships by source with the target component resolved', () => {
    const state = featureState(loadedState());

    expect(selectProjectRelationships(state)).toEqual([existing]);
    expect(selectOutgoingRelationshipsByComponent(state)).toEqual({
      [orders.id]: [{ id: existing.id, relationshipType: 'READS_FROM', target: ordersDb }],
    });
  });

  it('reflects relationship additions and deletions in the architecture graph', () => {
    const loaded = loadedState();
    expect(selectArchitectureGraph(featureState(loaded)).edges).toEqual([
      { id: existing.id, source: orders.id, target: ordersDb.id, label: 'Reads from' },
    ]);

    const added = projectDetailsFeature.reducer(
      loaded,
      actions.componentRelationshipAddSucceeded({ projectId: project.id, relationship: created }),
    );
    expect(selectArchitectureGraph(featureState(added)).edges.map((edge) => edge.label)).toEqual([
      'Reads from',
      'Writes to',
    ]);

    const deleted = projectDetailsFeature.reducer(
      added,
      actions.componentRelationshipDeleteSucceeded({
        projectId: project.id,
        relationshipId: existing.id,
      }),
    );
    expect(selectArchitectureGraph(featureState(deleted)).edges.map((edge) => edge.id)).toEqual([
      created.id,
    ]);
  });
});

describe('Project details effects', () => {
  let source: Subject<Action>;
  let getProjectContext: ReturnType<typeof vi.fn>;
  let updateProject: ReturnType<typeof vi.fn>;
  let createComponent: ReturnType<typeof vi.fn>;
  let createDatabaseTable: ReturnType<typeof vi.fn>;
  let createComponentRelationship: ReturnType<typeof vi.fn>;
  let deleteComponentRelationship: ReturnType<typeof vi.fn>;
  let effects: ProjectDetailsEffects;

  beforeEach(() => {
    source = new Subject<Action>();
    getProjectContext = vi.fn();
    updateProject = vi.fn();
    createComponent = vi.fn();
    createDatabaseTable = vi.fn();
    createComponentRelationship = vi.fn();
    deleteComponentRelationship = vi.fn();
    TestBed.configureTestingModule({
      providers: [
        ProjectDetailsEffects,
        provideMockActions(() => source),
        {
          provide: ProjectService,
          useValue: {
            getProjectContext,
            updateProject,
            createComponent,
            createDatabaseTable,
            createComponentRelationship,
            deleteComponentRelationship,
          },
        },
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
    expect(getProjectContext).not.toHaveBeenCalled();
    subscription.unsubscribe();
  });

  it('maps HTTP 404 to not-found and allows a subsequent request to succeed', async () => {
    getProjectContext
      .mockReturnValueOnce(throwError(() => new HttpErrorResponse({ status: 404 })))
      .mockReturnValueOnce(of(emptyContext()));
    const received: Action[] = [];
    const subscription = effects.loadProject$.subscribe((action) => received.push(action));
    source.next(actions.loadRequested({ id: project.id }));
    await vi.waitFor(() => expect(received[0]).toEqual(actions.notFound()));
    source.next(actions.loadRequested({ id: project.id }));
    await vi.waitFor(() =>
      expect(received[1]).toEqual(
        actions.loadSucceeded({ id: project.id, details: emptyContext() }),
      ),
    );
    subscription.unsubscribe();
  });

  it('dispatches component add success with the API response', async () => {
    const draft: ComponentDraft = {
      name: 'Orders',
      componentType: 'SERVICE',
      description: null,
      technology: 'Java',
      sourcePath: null,
      repositoryId: null,
    };
    const component: ProjectComponentDto = {
      id: '44444444-4444-4444-4444-444444444444',
      repositoryId: null,
      name: 'Orders',
      componentType: 'service',
      description: null,
      technology: 'Java',
      sourcePath: null,
    };
    createComponent.mockReturnValue(of(component));
    const result = firstValueFrom(effects.addComponent$);
    source.next(actions.componentAddRequested({ projectId: project.id, draft }));
    await expect(result).resolves.toEqual(
      actions.componentAddSucceeded({
        projectId: project.id,
        component: expect.objectContaining({ id: component.id, componentType: 'SERVICE' }),
      }),
    );
  });

  it('dispatches update success with the project returned by the API', async () => {
    const draft: ProjectDraft = {
      name: 'Updated payments',
      description: 'Updated description',
      architectureType: 'hybrid',
    };
    const updatedProject: Project = { id: project.id, ...draft };
    updateProject.mockReturnValue(of(updatedProject));
    const result = firstValueFrom(effects.updateProject$);

    source.next(actions.updateRequested({ id: project.id, draft }));

    await expect(result).resolves.toEqual(
      actions.updateSucceeded({ id: project.id, project: updatedProject }),
    );
    expect(updateProject).toHaveBeenCalledWith(project.id, draft);
  });

  const relationshipRequest: CreateComponentRelationshipRequest = {
    sourceComponentId: '44444444-4444-4444-4444-444444444444',
    targetComponentId: '55555555-5555-5555-5555-555555555555',
    relationshipType: 'CALLS',
  };

  it('dispatches relationship add success with the relationship returned by the API', async () => {
    const relationship: ComponentRelationshipDto = {
      id: '66666666-6666-6666-6666-666666666666',
      ...relationshipRequest,
    };
    createComponentRelationship.mockReturnValue(of(relationship));
    const result = firstValueFrom(effects.addComponentRelationship$);

    source.next(
      actions.componentRelationshipAddRequested({
        projectId: project.id,
        request: relationshipRequest,
      }),
    );

    await expect(result).resolves.toEqual(
      actions.componentRelationshipAddSucceeded({ projectId: project.id, relationship }),
    );
    expect(createComponentRelationship).toHaveBeenCalledWith(project.id, relationshipRequest);
  });

  it('maps a duplicate relationship conflict to a failure action', async () => {
    createComponentRelationship.mockReturnValue(
      throwError(() => new HttpErrorResponse({ status: 409 })),
    );
    const result = firstValueFrom(effects.addComponentRelationship$);

    source.next(
      actions.componentRelationshipAddRequested({
        projectId: project.id,
        request: relationshipRequest,
      }),
    );

    await expect(result).resolves.toEqual(
      actions.componentRelationshipAddFailed({
        projectId: project.id,
        error: 'This relationship already exists.',
      }),
    );
  });

  it('does not drop relationship requests submitted while another is pending', () => {
    const first = new Subject<ComponentRelationshipDto>();
    const second = new Subject<ComponentRelationshipDto>();
    createComponentRelationship.mockReturnValueOnce(first).mockReturnValueOnce(second);
    const received: Action[] = [];
    const subscription = effects.addComponentRelationship$.subscribe((action) =>
      received.push(action),
    );
    const readsFrom = { ...relationshipRequest, relationshipType: 'READS_FROM' as const };

    source.next(
      actions.componentRelationshipAddRequested({
        projectId: project.id,
        request: relationshipRequest,
      }),
    );
    source.next(
      actions.componentRelationshipAddRequested({ projectId: project.id, request: readsFrom }),
    );
    second.next({ id: 'second', ...readsFrom });
    first.next({ id: 'first', ...relationshipRequest });

    expect(createComponentRelationship).toHaveBeenCalledTimes(2);
    expect(received).toEqual([
      actions.componentRelationshipAddSucceeded({
        projectId: project.id,
        relationship: { id: 'second', ...readsFrom },
      }),
      actions.componentRelationshipAddSucceeded({
        projectId: project.id,
        relationship: { id: 'first', ...relationshipRequest },
      }),
    ]);
    subscription.unsubscribe();
  });

  it('dispatches relationship delete success after the API confirms', async () => {
    deleteComponentRelationship.mockReturnValue(of(undefined));
    const result = firstValueFrom(effects.deleteComponentRelationship$);

    source.next(
      actions.componentRelationshipDeleteRequested({
        projectId: project.id,
        relationshipId: '66666666-6666-6666-6666-666666666666',
      }),
    );

    await expect(result).resolves.toEqual(
      actions.componentRelationshipDeleteSucceeded({
        projectId: project.id,
        relationshipId: '66666666-6666-6666-6666-666666666666',
      }),
    );
    expect(deleteComponentRelationship).toHaveBeenCalledWith(
      project.id,
      '66666666-6666-6666-6666-666666666666',
    );
  });

  it('dispatches relationship delete failure with a user-facing message', async () => {
    deleteComponentRelationship.mockReturnValue(
      throwError(() => new HttpErrorResponse({ status: 500 })),
    );
    const result = firstValueFrom(effects.deleteComponentRelationship$);

    source.next(
      actions.componentRelationshipDeleteRequested({
        projectId: project.id,
        relationshipId: '66666666-6666-6666-6666-666666666666',
      }),
    );

    await expect(result).resolves.toEqual(
      actions.componentRelationshipDeleteFailed({
        projectId: project.id,
        relationshipId: '66666666-6666-6666-6666-666666666666',
        error: 'We couldn’t delete this relationship. Please try again.',
      }),
    );
  });
});
