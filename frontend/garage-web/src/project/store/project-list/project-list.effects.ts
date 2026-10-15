import { inject, Injectable } from '@angular/core';
import { Actions, createEffect, ofType } from '@ngrx/effects';
import { catchError, map, of, switchMap } from 'rxjs';
import { ProjectService } from '../../../shared/data-access/project/project.service';
import { projectListActions } from './project-list.actions';
import { toUserMessage } from '../../../core/http/api-error-message';

@Injectable()
export class ProjectListEffects {
  private readonly actions$ = inject(Actions);
  private readonly projectService = inject(ProjectService);

  readonly loadProjects$ = createEffect(() =>
    this.actions$.pipe(
      ofType(projectListActions.loadRequested),
      // Ignore older responses if a newer page was requested.
      switchMap(({ page }) =>
        this.projectService.listProjects(page).pipe(
          map((result) => projectListActions.loadSucceeded({ result })),
          catchError((error: unknown) =>
            of(
              projectListActions.loadFailed({
                error: toUserMessage(error, 'We couldn’t load your projects. Please try again.'),
              }),
            ),
          ),
        ),
      ),
    ),
  );
}
