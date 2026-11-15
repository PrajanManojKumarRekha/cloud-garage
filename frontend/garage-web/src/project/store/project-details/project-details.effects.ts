import { HttpErrorResponse } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Actions, createEffect, ofType } from '@ngrx/effects';
import { catchError, exhaustMap, map, mergeMap, of, switchMap } from 'rxjs';
import { ProjectService } from '../../../shared/data-access/project/project.service';
import { projectDetailsActions as actions } from './project-details.actions';
import { toUserMessage } from '../../../core/http/api-error-message';
import { isProjectId } from '../../utils/project-id';
import {
  mapProjectComponentResponse,
  toCreateProjectComponentRequest,
} from '../../utils/project-component-api.mapper';

@Injectable()
export class ProjectDetailsEffects {
  private readonly actions$ = inject(Actions);
  private readonly projectService = inject(ProjectService);

  readonly loadProject$ = createEffect(() =>
    this.actions$.pipe(
      ofType(actions.loadRequested),
      switchMap(({ id }) => {
        if (!isProjectId(id)) {
          return of(actions.notFound());
        }
        return this.projectService.getProjectContext(id).pipe(
          map((details) =>
            details.project.id === id
              ? actions.loadSucceeded({ id, details })
              : actions.loadFailed({
                  error: 'The server returned a different project than the one requested.',
                }),
          ),
          catchError((error: unknown) =>
            of(
              error instanceof HttpErrorResponse && error.status === 404
                ? actions.notFound()
                : actions.loadFailed({
                    error: toUserMessage(error, 'We couldn’t load this project. Please try again.'),
                  }),
            ),
          ),
        );
      }),
    ),
  );

  readonly updateProject$ = createEffect(() =>
    this.actions$.pipe(
      ofType(actions.updateRequested),
      exhaustMap(({ id, draft }) => {
        if (!isProjectId(id)) {
          return of(actions.updateFailed({ id, error: 'This project link isn’t valid.' }));
        }
        return this.projectService.updateProject(id, draft).pipe(
          map((project) =>
            project.id === id
              ? actions.updateSucceeded({ id, project })
              : actions.updateFailed({
                  id,
                  error: 'The server returned a different project than the one being updated.',
                }),
          ),
          catchError((error: unknown) =>
            of(
              actions.updateFailed({
                id,
                error: toUserMessage(
                  error,
                  'We couldn’t save these project changes. Please try again.',
                ),
              }),
            ),
          ),
        );
      }),
    ),
  );

  readonly addComponent$ = createEffect(() =>
    this.actions$.pipe(
      ofType(actions.componentAddRequested),
      exhaustMap(({ projectId, draft }) => {
        if (!isProjectId(projectId)) {
          return of(
            actions.componentAddFailed({
              projectId,
              error: 'This project link isn’t valid.',
            }),
          );
        }
        return this.projectService
          .createComponent(projectId, toCreateProjectComponentRequest(draft))
          .pipe(
            map((component) =>
              actions.componentAddSucceeded({
                projectId,
                component: mapProjectComponentResponse(component),
              }),
            ),
            catchError((error: unknown) =>
              of(
                actions.componentAddFailed({
                  projectId,
                  error: toUserMessage(error, 'We couldn’t save this component. Please try again.'),
                }),
              ),
            ),
          );
      }),
    ),
  );

  readonly addDatabaseTable$ = createEffect(() =>
    this.actions$.pipe(
      ofType(actions.databaseTableAddRequested),
      exhaustMap(({ projectId, draft }) => {
        if (!isProjectId(projectId)) {
          return of(
            actions.databaseTableAddFailed({
              projectId,
              error: 'This project link isn’t valid.',
            }),
          );
        }
        return this.projectService
          .createDatabaseTable(projectId, draft.databaseComponentId, {
            tableName: draft.tableName,
            schemaName: draft.schemaName,
            description: draft.description,
            columns: draft.columns ?? [],
            foreignKeys: draft.foreignKeys ?? [],
          })
          .pipe(
            map((table) => actions.databaseTableAddSucceeded({ projectId, table })),
            catchError((error: unknown) =>
              of(
                actions.databaseTableAddFailed({
                  projectId,
                  error: toUserMessage(
                    error,
                    'We couldn’t save this database table. Please try again.',
                  ),
                }),
              ),
            ),
          );
      }),
    ),
  );

  readonly addComponentRelationship$ = createEffect(() =>
    this.actions$.pipe(
      ofType(actions.componentRelationshipAddRequested),
      mergeMap(({ projectId, request }) => {
        if (!isProjectId(projectId)) {
          return of(
            actions.componentRelationshipAddFailed({
              projectId,
              error: 'This project link isn’t valid.',
            }),
          );
        }
        return this.projectService.createComponentRelationship(projectId, request).pipe(
          map((relationship) =>
            actions.componentRelationshipAddSucceeded({ projectId, relationship }),
          ),
          catchError((error: unknown) =>
            of(
              actions.componentRelationshipAddFailed({
                projectId,
                error: relationshipAddErrorMessage(error),
              }),
            ),
          ),
        );
      }),
    ),
  );

  readonly deleteComponentRelationship$ = createEffect(() =>
    this.actions$.pipe(
      ofType(actions.componentRelationshipDeleteRequested),
      mergeMap(({ projectId, relationshipId }) => {
        if (!isProjectId(projectId)) {
          return of(
            actions.componentRelationshipDeleteFailed({
              projectId,
              relationshipId,
              error: 'This project link isn’t valid.',
            }),
          );
        }
        return this.projectService.deleteComponentRelationship(projectId, relationshipId).pipe(
          map(() => actions.componentRelationshipDeleteSucceeded({ projectId, relationshipId })),
          catchError((error: unknown) =>
            of(
              actions.componentRelationshipDeleteFailed({
                projectId,
                relationshipId,
                error: toUserMessage(
                  error,
                  'We couldn’t delete this relationship. Please try again.',
                ),
              }),
            ),
          ),
        );
      }),
    ),
  );
}

function relationshipAddErrorMessage(error: unknown): string {
  if (error instanceof HttpErrorResponse) {
    switch (error.status) {
      case 409:
        return 'This relationship already exists.';
      case 404:
        return 'One of these components no longer exists. Reload the project and try again.';
      case 400:
        return 'This relationship isn’t valid. Choose a different component or type.';
    }
  }
  return toUserMessage(error, 'We couldn’t save this relationship. Please try again.');
}
