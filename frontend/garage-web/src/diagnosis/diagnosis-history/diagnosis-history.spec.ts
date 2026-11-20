import { TestBed } from '@angular/core/testing';
import { ActivatedRoute, convertToParamMap, provideRouter } from '@angular/router';
import { MockStore, provideMockStore } from '@ngrx/store/testing';
import { BehaviorSubject } from 'rxjs';
import {
  DiagnosisPage,
  DiagnosisSummary,
} from '../../shared/data-access/diagnosis/diagnosis.types';
import { diagnosisHistoryActions as actions } from '../store/diagnosis-history/diagnosis-history.actions';
import {
  DiagnosisHistoryState,
  initialDiagnosisHistoryState,
} from '../store/diagnosis-history/diagnosis-history.reducer';
import { DiagnosisHistoryPage } from './diagnosis-history';

const projectId = '0f070293-4040-4d38-8730-8085e49226a1';

function run(overrides: Partial<DiagnosisSummary>): DiagnosisSummary {
  return {
    id: '5b1e7a52-9a41-4f7b-9f0e-2d3c4b5a6f70',
    projectId,
    status: 'COMPLETED',
    createdAt: '2026-10-15T18:30:00Z',
    completedAt: '2026-10-15T18:31:12Z',
    findingCount: 3,
    goal: 'Make checkout faster',
    topBottleneckType: 'cpu',
    ...overrides,
  };
}

function pageOf(
  content: DiagnosisSummary[],
  overrides: Partial<DiagnosisPage> = {},
): DiagnosisPage {
  return {
    content,
    page: 0,
    size: 20,
    totalElements: content.length,
    totalPages: content.length ? 1 : 0,
    last: true,
    ...overrides,
  };
}

describe('DiagnosisHistoryPage', () => {
  let params: BehaviorSubject<ReturnType<typeof convertToParamMap>>;

  beforeEach(() => {
    params = new BehaviorSubject(convertToParamMap({ projectId }));
    TestBed.configureTestingModule({
      imports: [DiagnosisHistoryPage],
      providers: [
        provideRouter([]),
        provideMockStore({ initialState: { diagnosisHistory: initialDiagnosisHistoryState } }),
        { provide: ActivatedRoute, useValue: { paramMap: params } },
      ],
    });
  });

  function setup(state: Partial<DiagnosisHistoryState>) {
    const store = TestBed.inject(MockStore);
    store.setState({ diagnosisHistory: { ...initialDiagnosisHistoryState, projectId, ...state } });
    const dispatch = vi.spyOn(store, 'dispatch');
    const fixture = TestBed.createComponent(DiagnosisHistoryPage);
    fixture.detectChanges();
    return { fixture, dispatch, element: fixture.nativeElement as HTMLElement };
  }

  it('loads the first page on entry and whenever the project changes', () => {
    const { fixture, dispatch } = setup({});
    expect(dispatch).toHaveBeenLastCalledWith(actions.loadRequested({ projectId, page: 0 }));
    params.next(convertToParamMap({ projectId: 'another-id' }));
    expect(dispatch).toHaveBeenLastCalledWith(
      actions.loadRequested({ projectId: 'another-id', page: 0 }),
    );
    fixture.destroy();
    dispatch.mockClear();
    params.next(convertToParamMap({ projectId: 'after-destroy' }));
    expect(dispatch).not.toHaveBeenCalled();
  });

  it('shows a loading state without stale rows', () => {
    const { element } = setup({ status: 'loading' });
    expect(element.querySelector('[role="status"]')?.textContent).toContain('Loading diagnosis');
    expect(element.querySelectorAll('.skeleton').length).toBeGreaterThan(0);
    expect(element.querySelector('.history-list:not([aria-hidden])')).toBeNull();
  });

  it('explains an empty history', () => {
    const { element } = setup({ status: 'success', result: pageOf([]) });
    expect(element.textContent).toContain('No diagnoses yet');
  });

  it('summarizes each run by when it ran, its state and its results', () => {
    const { element } = setup({
      status: 'success',
      result: pageOf([
        run({
          id: 'a',
          status: 'RUNNING',
          completedAt: null,
          findingCount: null,
          topBottleneckType: null,
        }),
        run({ id: 'b' }),
        run({ id: 'c', status: 'FAILED', findingCount: null, topBottleneckType: null }),
        run({ id: 'd', findingCount: 0, topBottleneckType: null }),
      ]),
    });
    const rows = Array.from(element.querySelectorAll('.history-row'));
    expect(rows).toHaveLength(4);
    expect(rows[0].textContent).toContain('Running');
    expect(rows[0].textContent).toContain('Results will appear');
    expect(rows[1].querySelector('time')?.getAttribute('datetime')).toBe('2026-10-15T18:30:00Z');
    expect(rows[1].textContent).toContain('3 recommendations');
    expect(rows[1].textContent).toContain('Top bottleneck cpu');
    expect(rows[2].textContent).toContain('didn’t finish');
    expect(rows[3].textContent).toContain('No bottlenecks found');
    expect(element.querySelector('.list-summary')?.textContent).toContain('4 diagnoses');
  });

  it('pages through a long history', () => {
    const { element, dispatch } = setup({
      status: 'success',
      result: pageOf([run({})], { totalElements: 25, totalPages: 2, last: false }),
    });
    const [previous, next] = Array.from(
      element.querySelectorAll<HTMLButtonElement>('.pagination button'),
    );
    expect(previous.disabled).toBe(true);
    next.click();
    expect(dispatch).toHaveBeenLastCalledWith(actions.loadRequested({ projectId, page: 1 }));
  });

  it('offers navigation rather than retry for a missing project', () => {
    const { element } = setup({ status: 'not-found' });
    expect(element.textContent).toContain('Project not found');
    expect(element.querySelector('button')).toBeNull();
  });

  it('retries the same page after a request error', () => {
    const { element, dispatch } = setup({
      status: 'error',
      error: 'Please try again',
      requestedPage: 1,
    });
    expect(element.querySelector('[role="alert"]')?.textContent).toContain('Please try again');
    element.querySelector<HTMLButtonElement>('button')!.click();
    expect(dispatch).toHaveBeenLastCalledWith(actions.loadRequested({ projectId, page: 1 }));
  });

  it('shows each run’s goal and links it to its details on the Predeployment page', () => {
    const { element } = setup({ status: 'success', result: pageOf([run({ id: 'b' })]) });

    const row = element.querySelector('.history-row');
    expect(row?.textContent).toContain('Make checkout faster');
    expect(row?.textContent).toContain('Run ID: b');
    expect(row?.querySelector('.open-link')?.textContent).toContain('View details');
    expect(row?.querySelector('.open-link')?.getAttribute('href')).toBe(
      `/projects/${projectId}/diagnoses?diagnosis=b`,
    );
  });

  it('offers New Diagnosis on the existing project-scoped creation page', () => {
    const { element } = setup({ status: 'success', result: pageOf([]) });

    expect(element.querySelector('.new-diagnosis')?.textContent).toContain('New Diagnosis');
    expect(element.querySelector('.new-diagnosis')?.getAttribute('href')).toBe(
      `/projects/${projectId}/diagnoses`,
    );
  });
});
