import { createFeature, createReducer, on } from '@ngrx/store';
import { createSelector } from '@ngrx/store';
import { RequestStatus } from '../../../shared/types/request-status';
import { ProjectContextResponse } from '../../../shared/data-access/project/project.types';
import { mapProjectComponentResponse } from '../../utils/project-component-api.mapper';
import { projectDetailsActions as actions } from './project-details.actions';

export interface ProjectDetailsState {
  projectId: string | null;
  details: ProjectContextResponse | null;
  status: RequestStatus | 'not-found';
  error: string | null;
  updateStatus: RequestStatus;
  updateError: string | null;
  componentAddStatus: RequestStatus;
  componentAddError: string | null;
  databaseTableAddStatus: RequestStatus;
  databaseTableAddError: string | null;
  relationshipAddStatus: RequestStatus;
  relationshipAddError: string | null;
  relationshipDeletingIds: string[];
  relationshipDeleteError: string | null;
}

const initialRelationshipRequestState: Pick<
  ProjectDetailsState,
  | 'relationshipAddStatus'
  | 'relationshipAddError'
  | 'relationshipDeletingIds'
  | 'relationshipDeleteError'
> = {
  relationshipAddStatus: 'idle',
  relationshipAddError: null,
  relationshipDeletingIds: [],
  relationshipDeleteError: null,
};

export const initialProjectDetailsState: ProjectDetailsState = {
  projectId: null,
  details: null,
  status: 'idle',
  error: null,
  updateStatus: 'idle',
  updateError: null,
  componentAddStatus: 'idle',
  componentAddError: null,
  databaseTableAddStatus: 'idle',
  databaseTableAddError: null,
  ...initialRelationshipRequestState,
};

function appendComponent(
  details: ProjectContextResponse,
  component: ProjectContextResponse['components'][number],
): ProjectContextResponse {
  return {
    ...details,
    components: [...details.components, mapProjectComponentResponse(component)],
  };
}

function appendDatabaseTable(
  details: ProjectContextResponse,
  table: ProjectContextResponse['databaseMetadata'][number],
): ProjectContextResponse {
  return {
    ...details,
    databaseMetadata: [...details.databaseMetadata, table],
  };
}

function appendRelationship(
  details: ProjectContextResponse,
  relationship: ProjectContextResponse['relationships'][number],
): ProjectContextResponse {
  return details.relationships.some((existing) => existing.id === relationship.id)
    ? details
    : { ...details, relationships: [...details.relationships, relationship] };
}

function removeRelationship(
  details: ProjectContextResponse,
  relationshipId: string,
): ProjectContextResponse {
  return {
    ...details,
    relationships: details.relationships.filter(
      (relationship) => relationship.id !== relationshipId,
    ),
  };
}

export const projectDetailsFeature = createFeature({
  name: 'projectDetails',
  reducer: createReducer(
    initialProjectDetailsState,
    on(actions.loadRequested, (_state, { id }) => ({
      ...initialProjectDetailsState,
      projectId: id,
      status: 'loading' as const,
    })),
    on(actions.loadSucceeded, (_state, { id, details }) =>
      id === details.project.id
        ? {
            projectId: id,
            details,
            status: 'success' as const,
            error: null,
            updateStatus: 'idle' as const,
            updateError: null,
            componentAddStatus: 'idle' as const,
            componentAddError: null,
            databaseTableAddStatus: 'idle' as const,
            databaseTableAddError: null,
            ...initialRelationshipRequestState,
          }
        : initialProjectDetailsState,
    ),
    on(actions.notFound, () => ({
      ...initialProjectDetailsState,
      status: 'not-found' as const,
    })),
    on(actions.loadFailed, (_state, { error }) => ({
      ...initialProjectDetailsState,
      status: 'error' as const,
      error,
    })),
    on(actions.updateRequested, (state, { id }) =>
      state.projectId === id
        ? { ...state, updateStatus: 'loading' as const, updateError: null }
        : state,
    ),
    on(actions.updateSucceeded, (state, { id, project }) =>
      state.projectId === id && state.details && project.id === id
        ? {
            ...state,
            details: { ...state.details, project },
            updateStatus: 'success' as const,
            updateError: null,
          }
        : state,
    ),
    on(actions.updateFailed, (state, { id, error }) =>
      state.projectId === id
        ? { ...state, updateStatus: 'error' as const, updateError: error }
        : state,
    ),
    on(actions.componentAddRequested, (state, { projectId }) =>
      state.projectId === projectId
        ? {
            ...state,
            componentAddStatus: 'loading' as const,
            componentAddError: null,
          }
        : state,
    ),
    on(actions.componentAddSucceeded, (state, { projectId, component }) =>
      state.projectId === projectId && state.details && component.id
        ? {
            ...state,
            details: appendComponent(state.details, component),
            componentAddStatus: 'success' as const,
            componentAddError: null,
          }
        : state,
    ),
    on(actions.componentAddFailed, (state, { projectId, error }) =>
      state.projectId === projectId
        ? {
            ...state,
            componentAddStatus: 'error' as const,
            componentAddError: error,
          }
        : state,
    ),
    on(actions.databaseTableAddRequested, (state, { projectId }) =>
      state.projectId === projectId
        ? {
            ...state,
            databaseTableAddStatus: 'loading' as const,
            databaseTableAddError: null,
          }
        : state,
    ),
    on(actions.databaseTableAddSucceeded, (state, { projectId, table }) =>
      state.projectId === projectId && state.details && table.id
        ? {
            ...state,
            details: appendDatabaseTable(state.details, table),
            databaseTableAddStatus: 'success' as const,
            databaseTableAddError: null,
          }
        : state,
    ),
    on(actions.databaseTableAddFailed, (state, { projectId, error }) =>
      state.projectId === projectId
        ? {
            ...state,
            databaseTableAddStatus: 'error' as const,
            databaseTableAddError: error,
          }
        : state,
    ),
    on(actions.componentRelationshipAddRequested, (state, { projectId }) =>
      state.projectId === projectId
        ? {
            ...state,
            relationshipAddStatus: 'loading' as const,
            relationshipAddError: null,
          }
        : state,
    ),
    on(actions.componentRelationshipAddSucceeded, (state, { projectId, relationship }) =>
      state.projectId === projectId && state.details && relationship.id
        ? {
            ...state,
            details: appendRelationship(state.details, relationship),
            relationshipAddStatus: 'success' as const,
            relationshipAddError: null,
          }
        : state,
    ),
    on(actions.componentRelationshipAddFailed, (state, { projectId, error }) =>
      state.projectId === projectId
        ? {
            ...state,
            relationshipAddStatus: 'error' as const,
            relationshipAddError: error,
          }
        : state,
    ),
    on(actions.componentRelationshipDeleteRequested, (state, { projectId, relationshipId }) =>
      state.projectId === projectId
        ? {
            ...state,
            relationshipDeletingIds: [...state.relationshipDeletingIds, relationshipId],
            relationshipDeleteError: null,
          }
        : state,
    ),
    on(actions.componentRelationshipDeleteSucceeded, (state, { projectId, relationshipId }) =>
      state.projectId === projectId && state.details
        ? {
            ...state,
            details: removeRelationship(state.details, relationshipId),
            relationshipDeletingIds: state.relationshipDeletingIds.filter(
              (id) => id !== relationshipId,
            ),
          }
        : state,
    ),
    on(actions.componentRelationshipDeleteFailed, (state, { projectId, relationshipId, error }) =>
      state.projectId === projectId
        ? {
            ...state,
            relationshipDeletingIds: state.relationshipDeletingIds.filter(
              (id) => id !== relationshipId,
            ),
            relationshipDeleteError: error,
          }
        : state,
    ),
  ),
  extraSelectors: ({ selectDetails }) => ({
    selectProject: createSelector(selectDetails, (details) => details?.project ?? null),
  }),
});
