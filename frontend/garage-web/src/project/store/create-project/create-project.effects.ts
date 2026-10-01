import { inject, Injectable } from '@angular/core';
import { Actions, createEffect, ofType } from '@ngrx/effects';
import { catchError, exhaustMap, from, map, of } from 'rxjs';

import { PROJECT_API_CLIENT } from '../../shared/project-api-client';
import { createProjectActions } from './create-project.actions';
import { toUserMessage } from '../../../core/http/api-error-message';

@Injectable()
export class CreateProjectEffects {
  private readonly actions$ = inject(Actions);
  private readonly projectApiClient = inject(PROJECT_API_CLIENT);

  readonly createProject$ = createEffect(() =>
    this.actions$.pipe(
      ofType(createProjectActions.createRequested),
      exhaustMap(({ draft }) =>
        from(this.projectApiClient.createProject(draft)).pipe(
          map((project) => createProjectActions.createSucceeded({ project })),
          catchError((error: unknown) =>
            of(
              createProjectActions.createFailed({
                error: toUserMessage(error, 'We couldn’t create your project. Please try again.'),
              }),
            ),
          ),
        ),
      ),
    ),
  );
}
