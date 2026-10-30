import { HttpErrorResponse } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Actions, createEffect, ofType } from '@ngrx/effects';
import { catchError, exhaustMap, map, of, switchMap } from 'rxjs';
import { ProjectService } from '../../../shared/data-access/project/project.service';
import { projectDetailsActions as actions } from './project-details.actions';
import { toUserMessage } from '../../../core/http/api-error-message';
import { isProjectId } from '../../utils/project-id';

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
        return this.projectService.getProjectById(id).pipe(
          map((project) => actions.loadSucceeded({ project })),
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
}
