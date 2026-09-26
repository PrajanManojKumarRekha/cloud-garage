import { inject, Injectable } from '@angular/core';
import { Actions, createEffect, ofType } from '@ngrx/effects';
import { catchError, defer, map, of, switchMap } from 'rxjs';
import { PROJECT_API_CLIENT } from '../../shared/project-api-client';
import { projectListActions } from './project-list.actions';

@Injectable()
export class ProjectListEffects {
  private readonly actions$ = inject(Actions);
  private readonly client = inject(PROJECT_API_CLIENT);

  readonly loadProjects$ = createEffect(() =>
    this.actions$.pipe(
      ofType(projectListActions.loadRequested),
      // Ignore older responses if a newer page was requested.
      switchMap(({ page }) =>
        defer(() => this.client.listProjects(page)).pipe(
          map((result) => projectListActions.loadSucceeded({ result })),
          catchError(() =>
            of(
              projectListActions.loadFailed({
                error: 'We couldn’t load your projects. Please try again.',
              }),
            ),
          ),
        ),
      ),
    ),
  );
}
