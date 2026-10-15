import { inject, Injectable } from '@angular/core';
import { Actions, createEffect, ofType } from '@ngrx/effects';
import { Store } from '@ngrx/store';
import { catchError, filter, map, of, switchMap, withLatestFrom } from 'rxjs';
import { ProjectService } from '../../../shared/data-access/project/project.service';
import { toUserMessage } from '../../../core/http/api-error-message';
import { isProjectId } from '../../utils/project-id';
import { projectContextActions as actions } from './project-context.actions';
import { projectContextFeature } from './project-context.reducer';

@Injectable()
export class ProjectContextEffects {
  private readonly actions$ = inject(Actions);
  private readonly store = inject(Store);
  private readonly projectService = inject(ProjectService);

  // Reuse context already loaded (or loading) for the same project.
  readonly startLoad$ = createEffect(() =>
    this.actions$.pipe(
      ofType(actions.loadRequested),
      withLatestFrom(this.store.select(projectContextFeature.selectProjectContextState)),
      filter(
        ([{ projectId }, state]) =>
          state.projectId !== projectId ||
          (state.status !== 'success' && state.status !== 'loading'),
      ),
      map(([{ projectId }]) => actions.loadStarted({ projectId })),
    ),
  );

  readonly loadContext$ = createEffect(() =>
    this.actions$.pipe(
      ofType(actions.loadStarted, actions.reloadRequested),
      switchMap(({ projectId }) => {
        if (!isProjectId(projectId)) {
          return of(actions.loadFailed({ projectId, error: 'This project link isn’t valid.' }));
        }
        return this.projectService.getProjectContext(projectId).pipe(
          map((context) => actions.loadSucceeded({ projectId, context })),
          catchError((error: unknown) =>
            of(
              actions.loadFailed({
                projectId,
                error: toUserMessage(
                  error,
                  'We couldn’t load this project’s architecture details. Please try again.',
                ),
              }),
            ),
          ),
        );
      }),
    ),
  );
}
