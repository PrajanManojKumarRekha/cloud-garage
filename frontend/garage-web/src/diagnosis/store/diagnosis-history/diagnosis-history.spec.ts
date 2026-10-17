import { HttpErrorResponse } from '@angular/common/http';
import { TestBed } from '@angular/core/testing';
import { Action } from '@ngrx/store';
import { provideMockActions } from '@ngrx/effects/testing';
import { of, Subject, throwError } from 'rxjs';
import { DiagnosisService } from '../../../shared/data-access/diagnosis/diagnosis.service';
import { DiagnosisPage } from '../../../shared/data-access/diagnosis/diagnosis.types';
import { diagnosisHistoryActions as actions } from './diagnosis-history.actions';
import { DiagnosisHistoryEffects } from './diagnosis-history.effects';
import { diagnosisHistoryFeature, initialDiagnosisHistoryState } from './diagnosis-history.reducer';

const projectId = '0f070293-4040-4d38-8730-8085e49226a1';
const otherProjectId = '7d1c2b3a-4e5f-4a6b-8c7d-9e0f1a2b3c4d';
const page: DiagnosisPage = {
  content: [],
  page: 0,
  size: 20,
  totalElements: 0,
  totalPages: 0,
  last: true,
};

describe('Diagnosis history state', () => {
  const reduce = diagnosisHistoryFeature.reducer;

  it('clears errors and remembers the request for retries', () => {
    const state = reduce(
      { ...initialDiagnosisHistoryState, status: 'error', error: 'Failed' },
      actions.loadRequested({ projectId, page: 2 }),
    );
    expect(state).toMatchObject({ status: 'loading', error: null, projectId, requestedPage: 2 });
    expect(reduce(state, actions.loadFailed({ error: 'Unavailable' }))).toMatchObject({
      status: 'error',
      error: 'Unavailable',
      projectId,
      requestedPage: 2,
    });
  });

  it('drops the previous project’s history when another project is requested', () => {
    const loaded = reduce(
      reduce(initialDiagnosisHistoryState, actions.loadRequested({ projectId, page: 0 })),
      actions.loadSucceeded({ result: page }),
    );
    expect(reduce(loaded, actions.loadRequested({ projectId, page: 1 })).result).toBe(page);
    expect(
      reduce(loaded, actions.loadRequested({ projectId: otherProjectId, page: 0 })).result,
    ).toBeNull();
  });

  it('keeps an empty history separate from a missing project', () => {
    expect(
      reduce(initialDiagnosisHistoryState, actions.loadSucceeded({ result: page })),
    ).toMatchObject({ status: 'success', result: page });
    expect(reduce(initialDiagnosisHistoryState, actions.notFound())).toMatchObject({
      status: 'not-found',
      result: null,
    });
  });
});

describe('Diagnosis history effects', () => {
  let source: Subject<Action>;
  let listProjectDiagnoses: ReturnType<typeof vi.fn>;
  let effects: DiagnosisHistoryEffects;
  let received: Action[];

  beforeEach(() => {
    source = new Subject<Action>();
    listProjectDiagnoses = vi.fn();
    TestBed.configureTestingModule({
      providers: [
        DiagnosisHistoryEffects,
        provideMockActions(() => source),
        { provide: DiagnosisService, useValue: { listProjectDiagnoses } },
      ],
    });
    effects = TestBed.inject(DiagnosisHistoryEffects);
    received = [];
    effects.loadHistory$.subscribe((action) => received.push(action));
  });
  afterEach(() => source.complete());

  it('loads the requested page and recovers after a failed request', () => {
    listProjectDiagnoses
      .mockReturnValueOnce(throwError(() => new Error('network')))
      .mockReturnValueOnce(of(page));
    source.next(actions.loadRequested({ projectId, page: 1 }));
    source.next(actions.loadRequested({ projectId, page: 1 }));
    expect(received[0]?.type).toBe(actions.loadFailed.type);
    expect(received[1]).toEqual(actions.loadSucceeded({ result: page }));
    expect(listProjectDiagnoses).toHaveBeenNthCalledWith(2, projectId, 1);
  });

  it('reports a missing project when the service answers 404', () => {
    listProjectDiagnoses.mockReturnValue(
      throwError(() => new HttpErrorResponse({ status: 404, statusText: 'Not Found' })),
    );
    source.next(actions.loadRequested({ projectId, page: 0 }));
    expect(received).toEqual([actions.notFound()]);
  });

  it('treats a malformed project link as missing without calling the service', () => {
    source.next(actions.loadRequested({ projectId: 'not-a-uuid', page: 0 }));
    expect(received).toEqual([actions.notFound()]);
    expect(listProjectDiagnoses).not.toHaveBeenCalled();
  });

  it('ignores an older response after a newer page is requested', () => {
    const older = new Subject<DiagnosisPage>();
    listProjectDiagnoses.mockReturnValueOnce(older).mockReturnValueOnce(of(page));
    source.next(actions.loadRequested({ projectId, page: 0 }));
    source.next(actions.loadRequested({ projectId, page: 1 }));
    older.next({ ...page, page: 0 });
    expect(received).toEqual([actions.loadSucceeded({ result: page })]);
  });
});
