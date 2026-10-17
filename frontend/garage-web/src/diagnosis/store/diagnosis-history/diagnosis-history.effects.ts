import { HttpErrorResponse } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Actions, createEffect, ofType } from '@ngrx/effects';
import { catchError, map, of, switchMap } from 'rxjs';
import { DiagnosisService } from '../../../shared/data-access/diagnosis/diagnosis.service';
import { diagnosisHistoryActions as actions } from './diagnosis-history.actions';
import { toUserMessage } from '../../../core/http/api-error-message';

@Injectable()
export class DiagnosisHistoryEffects {
  private readonly actions$ = inject(Actions);
  private readonly diagnosisService = inject(DiagnosisService);

  readonly loadHistory$ = createEffect(() =>
    this.actions$.pipe(
      ofType(actions.loadRequested),
      // Ignore older responses if a newer page or project was requested.
      switchMap(({ projectId, page }) => {
        // Projects are identified by UUID; malformed links cannot identify one.
        if (!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(projectId)) {
          return of(actions.notFound());
        }
        return this.diagnosisService.listProjectDiagnoses(projectId, page).pipe(
          map((result) => actions.loadSucceeded({ result })),
          catchError((error: unknown) =>
            of(
              error instanceof HttpErrorResponse && error.status === 404
                ? actions.notFound()
                : actions.loadFailed({
                    error: toUserMessage(
                      error,
                      'We couldn’t load this project’s diagnosis history. Please try again.',
                    ),
                  }),
            ),
          ),
        );
      }),
    ),
  );
}
