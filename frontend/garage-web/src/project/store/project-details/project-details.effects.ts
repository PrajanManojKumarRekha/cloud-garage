import { HttpErrorResponse } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Actions, createEffect, ofType } from '@ngrx/effects';
import { catchError, defer, map, of, switchMap } from 'rxjs';
import { PROJECT_API_CLIENT } from '../../shared/project-api-client';
import { projectDetailsActions as actions } from './project-details.actions';
import { toUserMessage } from '../../../core/http/api-error-message';

@Injectable()
export class ProjectDetailsEffects {
  private readonly actions$ = inject(Actions);
  private readonly client = inject(PROJECT_API_CLIENT);

  readonly loadProject$ = createEffect(() =>
    this.actions$.pipe(
      ofType(actions.loadRequested),
      switchMap(({ id }) => {
        // The service accepts UUIDs; malformed links cannot identify a project.
        if (!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(id)) {
          return of(actions.notFound());
        }
        return defer(() => this.client.getProjectById(id)).pipe(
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
}
