import { HttpErrorResponse } from '@angular/common/http';
import { Router } from '@angular/router';
import { inject, Injectable } from '@angular/core';
import { Actions, createEffect, ofType } from '@ngrx/effects';
import { catchError, defer, EMPTY, exhaustMap, map, of } from 'rxjs';

import { PROJECT_API_CLIENT } from '../../shared/project-api-client';
import { createProjectActions } from './create-project.actions';
import { toUserMessage } from '../../../core/http/api-error-message';

@Injectable()
export class CreateProjectEffects {
  private readonly actions$ = inject(Actions);
  private readonly router = inject(Router);
  private readonly projectApiClient = inject(PROJECT_API_CLIENT);

  readonly createProject$ = createEffect(() =>
    this.actions$.pipe(
      ofType(createProjectActions.createRequested),
      exhaustMap(({ draft }) =>
        defer(() => this.projectApiClient.createProject(draft)).pipe(
          map((project) => createProjectActions.createSucceeded({ project })),
          catchError((error: unknown) =>
            of(
              createProjectActions.createFailed({
                error: creationErrorMessage(error),
              }),
            ),
          ),
        ),
      ),
    ),
  );

  readonly openCreatedProject$ = createEffect(
    () =>
      this.actions$.pipe(
        ofType(createProjectActions.createSucceeded),
        exhaustMap(({ project }) =>
          defer(() => this.router.navigate(['/projects', project.id])).pipe(
            // Creation already succeeded: retain its success state if navigation fails.
            catchError(() => EMPTY),
          ),
        ),
      ),
    { dispatch: false },
  );
}

function creationErrorMessage(error: unknown): string {
  // A lost response does not prove that the server failed to save the project.
  if (
    (error instanceof Error && error.name === 'TimeoutError') ||
    (error instanceof HttpErrorResponse && (error.status === 0 || error.status >= 500))
  ) {
    return 'Could not confirm project creation. Check Projects before retrying to avoid a duplicate.';
  }
  if (error instanceof HttpErrorResponse && error.status === 400) {
    return 'The project could not be accepted. Check your details and try again.';
  }
  const fallback =
    error instanceof Error && !(error instanceof HttpErrorResponse)
      ? error.message
      : 'Unable to create the project. Please try again.';
  return toUserMessage(error, fallback);
}
