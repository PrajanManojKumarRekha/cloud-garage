import { HttpErrorResponse } from '@angular/common/http';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { ActivatedRoute, convertToParamMap, ParamMap, provideRouter } from '@angular/router';
import { provideMockStore, MockStore } from '@ngrx/store/testing';
import { BehaviorSubject, of, Subject, throwError, TimeoutError } from 'rxjs';

import { initialProjectDetailsState } from '../../project/store/project-details/project-details.reducer';
import { DiagnosisService } from '../../shared/data-access/diagnosis/diagnosis.service';
import {
  DiagnosisDetail,
  DiagnosisEvidence,
  DiagnosisPage,
  DiagnosisRecommendation,
  DiagnosisResult,
  DiagnosisSummary,
  DiagnosisVariantResult,
} from '../../shared/data-access/diagnosis/diagnosis.types';
import { PredeploymentDiagnosesPage } from './predeployment-diagnoses';

describe('PredeploymentDiagnosesPage', () => {
  const projectId = '0f070293-4040-4d38-8730-8085e49226a1';
  let fixture: ComponentFixture<PredeploymentDiagnosesPage>;
  let listDiagnoses: ReturnType<typeof vi.fn>;
  let createDiagnosis: ReturnType<typeof vi.fn>;
  let getDiagnosis: ReturnType<typeof vi.fn>;
  let getDiagnosisResult: ReturnType<typeof vi.fn>;
  let getDiagnosisEvidence: ReturnType<typeof vi.fn>;
  let confirmDiagnosis: ReturnType<typeof vi.fn>;
  let routeParams: BehaviorSubject<ParamMap>;
  let queryParams: BehaviorSubject<ParamMap>;
  let dispatch: ReturnType<typeof vi.spyOn>;

  beforeEach(async () => {
    listDiagnoses = vi.fn().mockReturnValue(of(diagnosisPage([])));
    createDiagnosis = vi.fn().mockReturnValue(of({}));
    getDiagnosis = vi.fn().mockReturnValue(of(diagnosis()));
    getDiagnosisResult = vi.fn().mockReturnValue(of(diagnosisResult()));
    getDiagnosisEvidence = vi.fn().mockReturnValue(of(diagnosisEvidence()));
    confirmDiagnosis = vi.fn().mockReturnValue(of({}));
    routeParams = new BehaviorSubject(convertToParamMap({ projectId }));
    queryParams = new BehaviorSubject(convertToParamMap({}));

    await TestBed.configureTestingModule({
      imports: [PredeploymentDiagnosesPage],
      providers: [
        provideRouter([]),
        provideMockStore({
          initialState: {
            projectDetails: {
              ...initialProjectDetailsState,
              projectId,
              details: loadedProjectDetails(projectId),
              status: 'success',
            },
          },
        }),
        {
          provide: ActivatedRoute,
          useValue: {
            paramMap: routeParams.asObservable(),
            queryParamMap: queryParams.asObservable(),
          },
        },
        {
          provide: DiagnosisService,
          useValue: {
            listProjectDiagnoses: listDiagnoses,
            createProjectDiagnosis: createDiagnosis,
            getProjectDiagnosis: getDiagnosis,
            getProjectDiagnosisResult: getDiagnosisResult,
            getProjectDiagnosisEvidence: getDiagnosisEvidence,
            confirmProjectDiagnosisSpec: confirmDiagnosis,
          },
        },
      ],
    }).compileComponents();

    dispatch = vi.spyOn(TestBed.inject(MockStore), 'dispatch');
    fixture = TestBed.createComponent(PredeploymentDiagnosesPage);
    fixture.detectChanges();
  });

  afterEach(() => vi.useRealTimers());

  it('renders the header and an empty dashboard before any diagnosis completes', () => {
    const element = fixture.nativeElement as HTMLElement;

    expect(element.textContent).toContain('Diagnosis');
    expect(element.textContent).toContain('Review findings and run diagnoses for this project.');
    expect(listDiagnoses).toHaveBeenCalledWith(projectId);
    expect(element.textContent).toContain('No completed diagnosis yet');
    expect(element.textContent).toContain('No diagnoses have been run yet.');
    expect(element.textContent).toContain('Checkout API');
    expect(element.querySelector('app-diagnosis-summary')).toBeNull();
  });

  it('reads components from project details and does not load a separate project context', () => {
    expect(dispatch).not.toHaveBeenCalled();
    expect(fixture.nativeElement.textContent).toContain('Checkout API');
  });

  it('opens the diagnosis dialog from the Run Diagnosis button', () => {
    const button = fixture.nativeElement.querySelector('.run-button') as HTMLButtonElement;

    expect(button.textContent).toContain('Run Diagnosis');
    button.click();
    fixture.detectChanges();

    expect(fixture.nativeElement.querySelector('dialog')).not.toBeNull();
    expect(fixture.nativeElement.textContent).toContain('Run diagnosis');
  });

  it('closes the diagnosis dialog when Cancel is clicked', () => {
    fixture.componentInstance.openDiagnosisDialog();
    fixture.detectChanges();
    const button = fixture.nativeElement.querySelector('.cancel-button') as HTMLButtonElement;

    button.click();
    fixture.detectChanges();

    expect(fixture.nativeElement.querySelector('dialog')).toBeNull();
  });

  it('blocks empty and whitespace-only goals', () => {
    fixture.componentInstance.openDiagnosisDialog();
    fixture.detectChanges();
    const textarea = fixture.nativeElement.querySelector('textarea') as HTMLTextAreaElement;
    const submit = fixture.nativeElement.querySelector('.submit-button') as HTMLButtonElement;

    expect(submit.disabled).toBe(true);
    textarea.value = '   ';
    textarea.dispatchEvent(new Event('input', { bubbles: true }));
    fixture.detectChanges();
    expect(submit.disabled).toBe(true);
    submitDiagnosis(fixture);

    expect(createDiagnosis).not.toHaveBeenCalled();
  });

  it('shows a live character count and enforces the 2000-character limit', () => {
    fixture.componentInstance.openDiagnosisDialog();
    fixture.detectChanges();
    const textarea = fixture.nativeElement.querySelector('textarea') as HTMLTextAreaElement;
    expect(textarea.maxLength).toBe(2000);
    expect(fixture.nativeElement.textContent).toContain('0 / 2000');

    textarea.value = 'a'.repeat(2000);
    textarea.dispatchEvent(new Event('input', { bubbles: true }));
    fixture.detectChanges();

    expect(fixture.nativeElement.textContent).toContain('2000 / 2000');
    expect(
      (fixture.nativeElement.querySelector('.submit-button') as HTMLButtonElement).disabled,
    ).toBe(false);

    textarea.value = 'a'.repeat(2001);
    textarea.dispatchEvent(new Event('input', { bubbles: true }));
    fixture.detectChanges();

    expect(fixture.nativeElement.textContent).toContain('2001 / 2000');
    expect(
      (fixture.nativeElement.querySelector('.submit-button') as HTMLButtonElement).disabled,
    ).toBe(true);
    submitDiagnosis(fixture);
    expect(createDiagnosis).not.toHaveBeenCalled();
  });

  it('submits the goal for the project in the route and closes on success', () => {
    const createdDiagnosis = {};
    createDiagnosis.mockReturnValue(of(createdDiagnosis));
    fixture.componentInstance.openDiagnosisDialog();
    fixture.detectChanges();
    setGoal(fixture, '  Find reliability risks.  ');

    submitDiagnosis(fixture);

    expect(createDiagnosis).toHaveBeenCalledWith(projectId, '  Find reliability risks.  ');
    expect(fixture.nativeElement.querySelector('dialog')).toBeNull();
    expect(fixture.componentInstance.createdDiagnosis()).toBe(createdDiagnosis);
  });

  it('submits configured benchmark settings with the goal', () => {
    const details = loadedProjectDetails(projectId);
    const repositoryId = '00000000-0000-4000-8000-000000000001';
    const componentId = '11111111-1111-4111-8111-111111111111';
    TestBed.inject(MockStore).setState({
      projectDetails: {
        ...initialProjectDetailsState,
        projectId,
        status: 'success',
        details: {
          ...details,
          repositories: [{ id: repositoryId, name: 'Garage', defaultBranch: 'main' }],
          components: [
            {
              id: componentId,
              name: 'slow-orders-api',
              repositoryId,
              sourcePath: 'samples/slow-orders-api',
            },
          ],
        },
      },
    });
    fixture.componentInstance.openDiagnosisDialog();
    fixture.detectChanges();
    setGoal(fixture, 'Find slow orders');
    const edit = (id: string, value: string, type = 'input') => {
      const element = fixture.nativeElement.querySelector('#' + id) as HTMLInputElement;
      element.value = value;
      element.dispatchEvent(new Event(type, { bubbles: true }));
      fixture.detectChanges();
    };
    fixture.nativeElement.querySelector('input[type=checkbox]').click();
    fixture.detectChanges();
    submitDiagnosis(fixture);
    expect(createDiagnosis).not.toHaveBeenCalled();
    expect(fixture.nativeElement.textContent).toContain(
      'Select a repository linked to this project',
    );
    edit('benchmark-repository', repositoryId, 'change');
    edit('benchmark-component', componentId, 'change');
    edit('benchmark-port', '8000');
    edit('benchmark-healthPath', '/health');
    edit('benchmark-testCommand', 'python\n-m\nunittest\n-q');
    edit('benchmark-request-0-path', '/customers/17/orders');
    submitDiagnosis(fixture);
    expect(createDiagnosis).toHaveBeenCalledWith(projectId, 'Find slow orders', {
      componentId,
      repositoryId,
      ref: 'main',
      contextPath: 'samples/slow-orders-api',
      dockerfile: 'Dockerfile',
      port: 8000,
      healthPath: '/health',
      testCommand: ['python', '-m', 'unittest', '-q'],
      requests: [{ method: 'GET', path: '/customers/17/orders', expectStatus: 200, weight: 1 }],
    });
  });

  it('sends only the goal after benchmarking is turned off', () => {
    fixture.componentInstance.openDiagnosisDialog();
    fixture.detectChanges();
    setGoal(fixture, 'Find slow orders');
    const toggle = fixture.nativeElement.querySelector('input[type=checkbox]') as HTMLInputElement;
    toggle.click();
    fixture.detectChanges();
    submitDiagnosis(fixture);
    expect(createDiagnosis).not.toHaveBeenCalled();
    toggle.click();
    fixture.detectChanges();
    submitDiagnosis(fixture);
    expect(createDiagnosis).toHaveBeenCalledWith(projectId, 'Find slow orders');
  });

  it('closes and clears the benchmark form when switching projects', () => {
    fixture.componentInstance.openDiagnosisDialog();
    fixture.detectChanges();
    fixture.nativeElement.querySelector('input[type=checkbox]').click();
    fixture.detectChanges();
    routeParams.next(convertToParamMap({ projectId: 'another-project' }));
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('dialog')).toBeNull();
    fixture.componentInstance.openDiagnosisDialog();
    fixture.detectChanges();
    expect(fixture.componentInstance.benchmarkForm()?.enabled()).toBe(false);
    expect(fixture.componentInstance.benchmarkProject()).toBeNull();
  });

  it('starts project-scoped polling after create and pauses when a draft appears', async () => {
    vi.useFakeTimers();
    const draft = { name: 'Checkout performance', metrics: ['latencyP95'] };
    createDiagnosis.mockReturnValue(of(diagnosis()));
    getDiagnosis
      .mockReturnValueOnce(of(diagnosis()))
      .mockReturnValueOnce(of(diagnosis({ draft_spec_payload: draft })));
    fixture.componentInstance.openDiagnosisDialog();
    fixture.detectChanges();
    setGoal(fixture, 'Improve checkout reliability.');
    submitDiagnosis(fixture);

    await vi.advanceTimersByTimeAsync(0);
    fixture.detectChanges();
    expect(getDiagnosis).toHaveBeenCalledTimes(1);
    expect(getDiagnosis).toHaveBeenCalledWith(projectId, 'diagnosis-id');

    await vi.advanceTimersByTimeAsync(1999);
    expect(getDiagnosis).toHaveBeenCalledTimes(1);
    await vi.advanceTimersByTimeAsync(1);
    fixture.detectChanges();
    expect(getDiagnosis).toHaveBeenCalledTimes(2);
    expect(fixture.nativeElement.textContent).toContain('Review diagnosis specification');

    await vi.advanceTimersByTimeAsync(6000);
    expect(getDiagnosis).toHaveBeenCalledTimes(2);
    vi.useRealTimers();
  });

  it('shows the draft and keeps confirmation unavailable until the draft exists', () => {
    createDiagnosis.mockReturnValue(of(diagnosis()));
    fixture.componentInstance.openDiagnosisDialog();
    fixture.detectChanges();
    setGoal(fixture, 'Improve checkout reliability.');
    submitDiagnosis(fixture);
    fixture.detectChanges();

    expect(fixture.nativeElement.textContent).toContain('Generating diagnosis specification…');
    expect(fixture.nativeElement.querySelector('.confirm-button')).toBeNull();
    expect(fixture.nativeElement.querySelector('app-diagnosis-latest-summary')).toBeNull();
    expect(getDiagnosis).not.toHaveBeenCalled();
  });

  it('renders the generated draft goal and JSON without completed fixture data', () => {
    const draft = { name: 'Checkout performance', runs: 3 };
    createDiagnosis.mockReturnValue(
      of(
        diagnosis({
          request_payload: { goal: 'Reduce checkout latency.' },
          draft_spec_payload: draft,
        }),
      ),
    );
    fixture.componentInstance.openDiagnosisDialog();
    fixture.detectChanges();
    setGoal(fixture, 'Reduce checkout latency.');
    submitDiagnosis(fixture);
    fixture.detectChanges();

    expect(fixture.nativeElement.textContent).toContain('Reduce checkout latency.');
    expect(fixture.nativeElement.textContent).toContain('Name');
    expect(fixture.nativeElement.textContent).toContain('"Checkout performance"');
    expect(fixture.nativeElement.querySelector('.confirm-button')).not.toBeNull();
    expect(fixture.nativeElement.querySelector('app-diagnosis-summary')).toBeNull();
  });

  it('confirms the project diagnosis and resumes polling', async () => {
    vi.useFakeTimers();
    createDiagnosis.mockReturnValue(of(diagnosis({ draft_spec_payload: { name: 'Draft' } })));
    confirmDiagnosis.mockReturnValue(of(diagnosis({ status: 'SPEC_LOCKED' })));
    getDiagnosis.mockReturnValue(of(diagnosis({ status: 'RUNNING' })));
    fixture.componentInstance.openDiagnosisDialog();
    fixture.detectChanges();
    setGoal(fixture, 'Improve checkout reliability.');
    submitDiagnosis(fixture);
    fixture.detectChanges();
    const confirmButton = fixture.nativeElement.querySelector(
      '.confirm-button',
    ) as HTMLButtonElement;

    confirmButton.click();
    fixture.detectChanges();
    expect(confirmDiagnosis).toHaveBeenCalledWith(projectId, 'diagnosis-id');
    expect(fixture.componentInstance.selectedDiagnosis()?.status).toBe('SPEC_LOCKED');

    await vi.advanceTimersByTimeAsync(0);
    fixture.detectChanges();
    expect(getDiagnosis).toHaveBeenCalledWith(projectId, 'diagnosis-id');
    expect(fixture.nativeElement.textContent).toContain('Diagnosis running…');
    vi.useRealTimers();
  });

  it('shows the repository warnings saved when the spec was confirmed', async () => {
    vi.useFakeTimers();
    const warnings = ['Repository "app" needs reconnecting, so its files were not read.'];
    createDiagnosis.mockReturnValue(of(diagnosis({ draft_spec_payload: { name: 'Draft' } })));
    confirmDiagnosis.mockReturnValue(of(diagnosis({ status: 'SPEC_LOCKED', warnings })));
    getDiagnosis.mockReturnValue(of(diagnosis({ status: 'RUNNING', warnings })));
    fixture.componentInstance.openDiagnosisDialog();
    fixture.detectChanges();
    setGoal(fixture, 'Improve checkout reliability.');
    submitDiagnosis(fixture);
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('.diagnosis-warnings')).toBeNull();

    (fixture.nativeElement.querySelector('.confirm-button') as HTMLButtonElement).click();
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('.diagnosis-warnings')?.textContent).toContain(
      warnings[0],
    );

    await vi.advanceTimersByTimeAsync(0);
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('.diagnosis-warnings')?.textContent).toContain(
      warnings[0],
    );
    vi.useRealTimers();
  });

  it('reopens the diagnosis named in the address, as History links to it', () => {
    getDiagnosis.mockReturnValue(
      of(
        diagnosis({
          id: 'past-id',
          status: 'COMPLETED',
          request_payload: { goal: 'Find slow queries.' },
        }),
      ),
    );

    queryParams.next(convertToParamMap({ diagnosis: 'past-id' }));
    fixture.detectChanges();

    expect(getDiagnosis).toHaveBeenCalledWith(projectId, 'past-id');
    expect(fixture.componentInstance.selectedDiagnosis()?.id).toBe('past-id');
    expect(getDiagnosisResult).toHaveBeenCalledWith(projectId, 'past-id');
    expect(fixture.nativeElement.textContent).toContain('Find slow queries.');
  });

  it('shows a project-scoped return link for a directly loaded diagnosis URL', () => {
    fixture.destroy();
    getDiagnosis.mockReturnValue(of(diagnosis({ id: 'direct-id', status: 'FAILED' })));
    queryParams.next(convertToParamMap({ diagnosis: 'direct-id' }));

    fixture = TestBed.createComponent(PredeploymentDiagnosesPage);
    fixture.detectChanges();

    expect(fixture.componentInstance.selectedDiagnosis()?.id).toBe('direct-id');
    const returnLink = fixture.nativeElement.querySelector(
      '.back-to-diagnoses',
    ) as HTMLAnchorElement | null;
    expect(returnLink?.textContent).toContain('Back to Diagnoses');
    expect(returnLink?.getAttribute('href')).toBe(`/projects/${projectId}/diagnoses/history`);
  });

  it('explains when the diagnosis in the address cannot be opened', () => {
    getDiagnosis.mockReturnValue(
      throwError(() => new HttpErrorResponse({ status: 404, statusText: 'Not Found' })),
    );

    queryParams.next(convertToParamMap({ diagnosis: 'missing-id' }));
    fixture.detectChanges();

    expect(fixture.componentInstance.selectedDiagnosis()).toBeNull();
    expect(fixture.componentInstance.diagnosisSelectionError()).toBeTruthy();
  });

  it('keeps the draft visible and shows a useful error when confirmation returns 409', () => {
    confirmDiagnosis.mockReturnValue(
      throwError(
        () =>
          new HttpErrorResponse({
            status: 409,
            statusText: 'Conflict',
            error: { title: 'Conflict', status: 409, detail: 'The draft is no longer available.' },
          }),
      ),
    );
    createDiagnosis.mockReturnValue(
      of(diagnosis({ draft_spec_payload: { name: 'Checkout performance' } })),
    );
    getDiagnosis.mockReturnValue(
      of(diagnosis({ draft_spec_payload: { name: 'Checkout performance' } })),
    );
    fixture.componentInstance.openDiagnosisDialog();
    fixture.detectChanges();
    setGoal(fixture, 'Improve checkout reliability.');
    submitDiagnosis(fixture);
    fixture.detectChanges();
    (fixture.nativeElement.querySelector('.confirm-button') as HTMLButtonElement).click();
    fixture.detectChanges();

    expect(fixture.nativeElement.textContent).toContain('Review diagnosis specification');
    expect(fixture.nativeElement.textContent).toContain('The draft is no longer available.');
    expect(fixture.componentInstance.selectedDiagnosis()?.status).toBe('SPEC_DRAFT');
  });

  for (const failure of [new TimeoutError(), new HttpErrorResponse({ status: 409 })]) {
    for (const status of ['RUNNING', 'COMPLETED'] as const) {
      it(`recovers ${status} after ${failure.name} without confirming again`, async () => {
        vi.useFakeTimers();
        const page = fixture.componentInstance;
        page.selectedDiagnosis.set(diagnosis({ draft_spec_payload: { name: 'Draft' } }));
        confirmDiagnosis.mockReturnValue(throwError(() => failure));
        getDiagnosis.mockReturnValue(of(diagnosis({ status })));

        page.confirmDiagnosisSpec();
        await vi.advanceTimersByTimeAsync(0);
        fixture.detectChanges();

        expect(page.selectedDiagnosis()?.status).toBe(status);
        expect(page.confirmError()).toBeNull();
        expect(fixture.nativeElement.querySelector('.confirm-button')).toBeNull();
        page.confirmDiagnosisSpec();
        expect(confirmDiagnosis).toHaveBeenCalledTimes(1);
        if (status === 'RUNNING') {
          await vi.advanceTimersByTimeAsync(2000);
          expect(getDiagnosis.mock.calls.length).toBeGreaterThanOrEqual(3);
        } else {
          expect(getDiagnosisResult).toHaveBeenCalledWith(projectId, 'diagnosis-id');
        }
      });
    }
  }

  it('reports when confirmation status cannot be checked', () => {
    const page = fixture.componentInstance;
    page.selectedDiagnosis.set(diagnosis({ draft_spec_payload: { name: 'Draft' } }));
    confirmDiagnosis.mockReturnValue(throwError(() => new TimeoutError()));
    getDiagnosis.mockReturnValue(throwError(() => new Error('Offline')));
    page.confirmDiagnosisSpec();
    expect(page.confirmError()).toContain('Reopen this diagnosis');
    expect(page.confirming()).toBe(false);
    expect(confirmDiagnosis).toHaveBeenCalledTimes(1);
  });

  it('ignores a late confirmation response after selecting another diagnosis', () => {
    const page = fixture.componentInstance;
    const pending = new Subject<unknown>();
    page.selectedDiagnosis.set(diagnosis({ draft_spec_payload: { name: 'Draft' } }));
    confirmDiagnosis.mockReturnValue(pending);
    page.confirmDiagnosisSpec();
    page.selectedDiagnosis.set(diagnosis({ id: 'other-diagnosis' }));
    pending.next(diagnosis({ status: 'RUNNING' }));
    pending.complete();
    expect(page.selectedDiagnosis()?.id).toBe('other-diagnosis');
    expect(getDiagnosis).not.toHaveBeenCalled();
  });

  it('prevents duplicate confirmation while the request is pending', () => {
    const pendingConfirmation = new Subject<unknown>();
    confirmDiagnosis.mockReturnValue(pendingConfirmation);
    createDiagnosis.mockReturnValue(
      of(diagnosis({ draft_spec_payload: { name: 'Checkout performance' } })),
    );
    fixture.componentInstance.openDiagnosisDialog();
    fixture.detectChanges();
    setGoal(fixture, 'Improve checkout reliability.');
    submitDiagnosis(fixture);
    fixture.detectChanges();
    const confirmButton = fixture.nativeElement.querySelector(
      '.confirm-button',
    ) as HTMLButtonElement;

    confirmButton.click();
    fixture.detectChanges();
    confirmButton.click();
    fixture.detectChanges();

    expect(confirmDiagnosis).toHaveBeenCalledTimes(1);
    expect(confirmButton.disabled).toBe(true);
    pendingConfirmation.next({});
    pendingConfirmation.complete();
  });

  it('renders SPEC_LOCKED and RUNNING as active diagnosis states, not fixture results', async () => {
    vi.useFakeTimers();
    createDiagnosis.mockReturnValue(of(diagnosis({ status: 'SPEC_LOCKED' })));
    getDiagnosis.mockReturnValue(of(diagnosis({ status: 'SPEC_LOCKED' })));
    fixture.componentInstance.openDiagnosisDialog();
    fixture.detectChanges();
    setGoal(fixture, 'Improve checkout reliability.');
    submitDiagnosis(fixture);
    await vi.advanceTimersByTimeAsync(0);
    fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain('Specification confirmed');
    expect(fixture.nativeElement.textContent).toContain('Preparing diagnosis…');
    expect(fixture.nativeElement.querySelector('app-diagnosis-summary')).toBeNull();

    getDiagnosis.mockReturnValue(of(diagnosis({ status: 'RUNNING' })));
    await vi.advanceTimersByTimeAsync(2000);
    fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain('Diagnosis running…');
    vi.useRealTimers();
  });

  it('stops polling at COMPLETED and hides the fixture dashboard', async () => {
    vi.useFakeTimers();
    createDiagnosis.mockReturnValue(of(diagnosis()));
    getDiagnosis.mockReturnValue(of(diagnosis({ status: 'COMPLETED' })));
    fixture.componentInstance.openDiagnosisDialog();
    fixture.detectChanges();
    setGoal(fixture, 'Improve checkout reliability.');
    submitDiagnosis(fixture);
    await vi.advanceTimersByTimeAsync(0);
    fixture.detectChanges();
    await vi.advanceTimersByTimeAsync(6000);

    expect(getDiagnosis).toHaveBeenCalledTimes(1);
    expect(getDiagnosisResult).toHaveBeenCalledWith(projectId, 'diagnosis-id');
    expect(fixture.nativeElement.textContent).toContain('Diagnosis results');
    expect(fixture.nativeElement.querySelector('app-diagnosis-summary')).toBeNull();
    vi.useRealTimers();
  });

  it('stops polling at FAILED and shows the backend failure message', async () => {
    vi.useFakeTimers();
    createDiagnosis.mockReturnValue(of(diagnosis()));
    getDiagnosis.mockReturnValue(
      of(
        diagnosis({
          status: 'FAILED',
          job: {
            status: 'FAILED',
            error_code: 'internal',
            error_message: 'The language model is unavailable.',
            next_retry_at: null,
          },
        }),
      ),
    );
    fixture.componentInstance.openDiagnosisDialog();
    fixture.detectChanges();
    setGoal(fixture, 'Improve checkout reliability.');
    submitDiagnosis(fixture);
    await vi.advanceTimersByTimeAsync(0);
    fixture.detectChanges();
    await vi.advanceTimersByTimeAsync(6000);

    expect(getDiagnosis).toHaveBeenCalledTimes(1);
    expect(getDiagnosisResult).not.toHaveBeenCalled();
    expect(fixture.nativeElement.textContent).toContain('The language model is unavailable.');
    expect(fixture.nativeElement.querySelector('app-diagnosis-summary')).toBeNull();
    vi.useRealTimers();
  });

  it('uses the generic failure message when the nested job error is absent', async () => {
    vi.useFakeTimers();
    createDiagnosis.mockReturnValue(of(diagnosis()));
    getDiagnosis.mockReturnValue(
      of(
        diagnosis({
          status: 'FAILED',
          job: undefined,
        }),
      ),
    );
    fixture.componentInstance.openDiagnosisDialog();
    fixture.detectChanges();
    setGoal(fixture, 'Improve checkout reliability.');
    submitDiagnosis(fixture);
    await vi.advanceTimersByTimeAsync(0);
    fixture.detectChanges();

    expect(fixture.nativeElement.textContent).toContain('The diagnosis could not be completed.');
    vi.useRealTimers();
  });

  it('does not overlap polls and cancels polling when another diagnosis is selected', async () => {
    vi.useFakeTimers();
    const pendingResponse = new Subject<DiagnosisDetail>();
    getDiagnosis.mockReturnValue(pendingResponse);
    createDiagnosis
      .mockReturnValueOnce(of(diagnosis({ id: 'first-diagnosis' })))
      .mockReturnValueOnce(of(diagnosis({ id: 'second-diagnosis' })));
    fixture.componentInstance.openDiagnosisDialog();
    fixture.detectChanges();
    setGoal(fixture, 'First goal.');
    submitDiagnosis(fixture);
    await vi.advanceTimersByTimeAsync(0);
    await vi.advanceTimersByTimeAsync(6000);
    expect(getDiagnosis).toHaveBeenCalledTimes(1);

    fixture.componentInstance.openDiagnosisDialog();
    fixture.detectChanges();
    setGoal(fixture, 'Second goal.');
    submitDiagnosis(fixture);
    await vi.advanceTimersByTimeAsync(0);
    await vi.advanceTimersByTimeAsync(2000);

    expect(getDiagnosis).toHaveBeenCalledTimes(2);
    expect(getDiagnosis).toHaveBeenLastCalledWith(projectId, 'second-diagnosis');
    fixture.destroy();
    await vi.advanceTimersByTimeAsync(4000);
    expect(getDiagnosis).toHaveBeenCalledTimes(2);
    vi.useRealTimers();
  });

  it('prevents duplicate submissions while the create request is pending', () => {
    const response = new Subject<unknown>();
    createDiagnosis.mockReturnValue(response);
    fixture.componentInstance.openDiagnosisDialog();
    fixture.detectChanges();
    setGoal(fixture, 'Find reliability risks.');

    submitDiagnosis(fixture);
    submitDiagnosis(fixture);

    expect(createDiagnosis).toHaveBeenCalledTimes(1);
    expect(
      (fixture.nativeElement.querySelector('.submit-button') as HTMLButtonElement).disabled,
    ).toBe(true);

    response.next({});
    response.complete();
  });

  function diagnosis(overrides: Partial<DiagnosisDetail> = {}): DiagnosisDetail {
    return {
      id: 'diagnosis-id',
      status: 'SPEC_DRAFT',
      request_payload: { goal: 'Find reliability risks.' },
      draft_spec_payload: null,
      ...overrides,
    };
  }

  it('does not fetch a result before diagnosis completion', () => {
    createDiagnosis.mockReturnValue(of(diagnosis({ status: 'RUNNING' })));
    fixture.componentInstance.openDiagnosisDialog();
    fixture.detectChanges();
    setGoal(fixture, 'Improve checkout reliability.');
    submitDiagnosis(fixture);

    expect(getDiagnosisResult).not.toHaveBeenCalled();
  });

  it('shows result loading and fetches the completed diagnosis result once', () => {
    const pendingResult = new Subject<DiagnosisResult>();
    getDiagnosisResult.mockReturnValue(pendingResult);
    createDiagnosis.mockReturnValue(
      of(diagnosis({ status: 'COMPLETED', request_payload: { goal: 'Reduce checkout latency.' } })),
    );
    fixture.componentInstance.openDiagnosisDialog();
    fixture.detectChanges();
    setGoal(fixture, 'Reduce checkout latency.');
    submitDiagnosis(fixture);
    fixture.detectChanges();

    expect(getDiagnosisResult).toHaveBeenCalledTimes(1);
    expect(getDiagnosisResult).toHaveBeenCalledWith(projectId, 'diagnosis-id');
    expect(fixture.nativeElement.textContent).toContain('Loading diagnosis result…');
    expect(fixture.componentInstance.selectedDiagnosis()?.status).toBe('COMPLETED');

    pendingResult.next(diagnosisResult());
    pendingResult.complete();
    fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain(
      'Real benchmarking has not been performed for this diagnosis.',
    );
  });

  it('renders actual result data and does not show completed fixture findings', () => {
    const result = diagnosisResult({
      explanation: 'No measured variant is available yet.',
    });
    getDiagnosisResult.mockReturnValue(of(result));
    createDiagnosis.mockReturnValue(
      of(diagnosis({ status: 'COMPLETED', request_payload: { goal: 'Reduce checkout latency.' } })),
    );
    fixture.componentInstance.openDiagnosisDialog();
    fixture.detectChanges();
    setGoal(fixture, 'Reduce checkout latency.');
    submitDiagnosis(fixture);
    fixture.detectChanges();

    expect(fixture.nativeElement.textContent).toContain('Reduce checkout latency.');
    expect(fixture.nativeElement.textContent).toContain('No measured variant is available yet.');
    expect(fixture.nativeElement.textContent).not.toContain('N+1 queries in predictions');
    expect(fixture.nativeElement.querySelector('app-diagnosis-latest-summary')).toBeNull();
  });

  it('renders measured sandbox results with run counts, metrics and the winning variant', () => {
    const result = diagnosisResult({
      source: 'sandbox',
      variants: diagnosisResult().variants.map((variant, index) => ({
        variantId: variant.variantId,
        disposition: 'scored',
        runCount: 3,
        metrics: { latencyP95: { median: [120, 90, 110, 60][index], variance: 4 } },
        score: [1, 0.75, 0.92, 0.5][index],
        inParetoSet: variant.variantId === 'solo',
      })),
      decision: { result: 'winner', variantIds: ['solo'] },
      explanation: 'The solo variant had the lowest measured latency.',
    });
    getDiagnosisResult.mockReturnValue(of(result));
    createDiagnosis.mockReturnValue(of(diagnosis({ status: 'COMPLETED' })));
    fixture.componentInstance.openDiagnosisDialog();
    fixture.detectChanges();
    setGoal(fixture, 'Find slow orders.');
    submitDiagnosis(fixture);
    fixture.detectChanges();

    const element = fixture.nativeElement as HTMLElement;
    const summary = element.querySelector('.result-summary')!;
    expect(summary.textContent).toContain('Recommended variant');
    expect(summary.textContent).toContain('The solo variant had the lowest measured latency.');
    expect(summary.querySelector('.decision-variants')?.textContent?.trim()).toBe('solo');
    expect(summary.textContent).toContain('3 runs per variant');
    const variants = element.querySelectorAll('.variant-card');
    expect(variants).toHaveLength(4);
    variants.forEach((card) => {
      expect(card.textContent).toContain('3 completed runs');
      expect(card.textContent).toContain('variance 4');
    });
    expect(variants[0].textContent).toContain('latencyP95 median: 120');
    expect(variants[3].textContent).toContain('latencyP95 median: 60');
    expect(element.textContent).not.toContain('Not measured yet');
    expect(element.textContent).not.toContain('Real benchmarking has not been performed');
  });

  it('labels source none as not measured and suppresses variant metrics', () => {
    const result = diagnosisResult({
      variants: diagnosisResult().variants.map((variant) => ({
        ...variant,
        metrics: { latencyP95: { median: 11, variance: 2 } },
      })),
    });
    getDiagnosisResult.mockReturnValue(of(result));
    createDiagnosis.mockReturnValue(of(diagnosis({ status: 'COMPLETED' })));
    fixture.componentInstance.openDiagnosisDialog();
    fixture.detectChanges();
    setGoal(fixture, 'Find reliability risks.');
    submitDiagnosis(fixture);
    fixture.detectChanges();

    expect(fixture.nativeElement.textContent).toContain('Not measured yet');
    expect(fixture.nativeElement.textContent).toContain(
      'Real benchmarking has not been performed for this diagnosis.',
    );
    expect(fixture.nativeElement.textContent).not.toContain('median: 11');
  });

  it('does not present notMeasured decisions or zero-run variants as measured performance', () => {
    getDiagnosisResult.mockReturnValue(of(diagnosisResult()));
    createDiagnosis.mockReturnValue(of(diagnosis({ status: 'COMPLETED' })));
    fixture.componentInstance.openDiagnosisDialog();
    fixture.detectChanges();
    setGoal(fixture, 'Find reliability risks.');
    submitDiagnosis(fixture);
    fixture.detectChanges();

    const statuses = Array.from(
      (fixture.nativeElement as HTMLElement).querySelectorAll('.variant-heading > span'),
    );
    expect(statuses.map((status) => status.textContent?.trim())).toEqual([
      'Not measured',
      'Not measured',
      'Not measured',
      'Not measured',
    ]);
    expect(fixture.nativeElement.textContent).toContain('Not measured yet');
    expect(fixture.nativeElement.textContent).not.toContain('completed runs');
  });

  it('keeps recommendation summaries concise until expanded and reveals full details', () => {
    const recommendation = diagnosisRecommendation([
      'public.orders(customer_id)',
      'slow query plan',
    ]);
    recommendation.synergiesWith = [2];
    recommendation.conflictsWith = [3];
    createDiagnosis.mockReturnValue(
      of(diagnosis({ status: 'COMPLETED', recommendations: [recommendation] })),
    );
    fixture.componentInstance.openDiagnosisDialog();
    fixture.detectChanges();
    setGoal(fixture, 'Find reliability risks.');
    submitDiagnosis(fixture);
    fixture.detectChanges();

    const element = fixture.nativeElement as HTMLElement;
    const card = element.querySelector('.recommendation-card') as HTMLDetailsElement;
    const summary = card.querySelector('summary') as HTMLElement;

    expect(card.open).toBe(false);
    expect(summary.textContent).toContain('Recommendation #1');
    expect(summary.textContent).toContain(recommendation.title);
    expect(summary.textContent).toContain('Bottleneck: database');
    expect(summary.textContent).toContain('Strategy: indexing');
    expect(summary.textContent).toContain('Estimated gain: 25%');
    expect(summary.textContent).toContain('latencyP95');
    expect(summary.textContent).not.toContain(recommendation.rationale);
    expect(summary.textContent).not.toContain(recommendation.proposedChange);

    summary.click();
    fixture.detectChanges();
    const details = card.querySelector('.recommendation-details') as HTMLElement;

    expect(card.open).toBe(true);
    expect(details.textContent).toContain(recommendation.rationale);
    expect(details.textContent).toContain(recommendation.proposedChange);
    expect(details.textContent).toContain(recommendation.bottleneck.componentId);
    expect(details.textContent).toContain('not a measured benchmark result');
    const relationshipSections = Array.from(details.querySelectorAll('section')).map((section) =>
      section.textContent?.replace(/\s+/g, ' ').trim(),
    );
    expect(relationshipSections).toContain('Synergies Works well with recommendation ranks: 2');
    expect(relationshipSections).toContain(
      'Conflicts Should not be applied with recommendation ranks: 3',
    );
    expect(details.textContent).toContain('public.orders(customer_id)');
    expect(details.textContent).toContain('slow query plan');
    expect(details.textContent).not.toContain('Performance gain: 25%');
  });

  it('shows a model-judgment fallback for recommendations with empty evidence', () => {
    createDiagnosis.mockReturnValue(
      of(diagnosis({ status: 'COMPLETED', recommendations: [diagnosisRecommendation([])] })),
    );
    fixture.componentInstance.openDiagnosisDialog();
    fixture.detectChanges();
    setGoal(fixture, 'Find reliability risks.');
    submitDiagnosis(fixture);
    fixture.detectChanges();

    const card = (fixture.nativeElement as HTMLElement).querySelector(
      '.recommendation-card',
    ) as HTMLDetailsElement;
    const summary = card.querySelector('summary') as HTMLElement;
    summary.click();
    fixture.detectChanges();

    const details = card.querySelector('.recommendation-details') as HTMLElement;
    expect(details.textContent).toContain('Model judgment — no supporting finding');
    expect(details.textContent).not.toContain('Synergies');
    expect(details.textContent).not.toContain('Conflicts');
  });

  describe('evidence behind the recommendations', () => {
    const loopFinding = {
      key: 'app/checkout.py:6',
      kind: 'queryInLoop',
      componentId: 'component-id',
      detail: 'execute() is called inside a loop, once per item',
    } as const;

    function showCompleted(recommendations: DiagnosisRecommendation[]): void {
      createDiagnosis.mockReturnValue(of(diagnosis({ status: 'COMPLETED', recommendations })));
      fixture.componentInstance.openDiagnosisDialog();
      fixture.detectChanges();
      setGoal(fixture, 'Find reliability risks.');
      submitDiagnosis(fixture);
      fixture.detectChanges();
    }

    function firstCard(): HTMLDetailsElement {
      return (fixture.nativeElement as HTMLElement).querySelector(
        '.recommendation-card',
      ) as HTMLDetailsElement;
    }

    function expandFirstCard(): { summary: HTMLElement; details: HTMLElement } {
      const card = firstCard();
      const summary = card.querySelector('summary') as HTMLElement;
      summary.click();
      fixture.detectChanges();
      return { summary, details: card.querySelector('.recommendation-details') as HTMLElement };
    }

    it('does not fetch evidence before diagnosis completion', () => {
      createDiagnosis.mockReturnValue(of(diagnosis({ status: 'RUNNING' })));
      fixture.componentInstance.openDiagnosisDialog();
      fixture.detectChanges();
      setGoal(fixture, 'Improve checkout reliability.');
      submitDiagnosis(fixture);

      expect(getDiagnosisEvidence).not.toHaveBeenCalled();
    });

    it('fetches the evidence once, together with the result of a completed diagnosis', () => {
      showCompleted([diagnosisRecommendation([])]);

      expect(getDiagnosisResult).toHaveBeenCalledTimes(1);
      expect(getDiagnosisEvidence).toHaveBeenCalledTimes(1);
      expect(getDiagnosisEvidence).toHaveBeenCalledWith(projectId, 'diagnosis-id');
    });

    it('fetches the evidence once when polling reaches COMPLETED', async () => {
      vi.useFakeTimers();
      createDiagnosis.mockReturnValue(of(diagnosis({ status: 'RUNNING' })));
      getDiagnosis
        .mockReturnValueOnce(of(diagnosis({ status: 'RUNNING' })))
        .mockReturnValueOnce(of(diagnosis({ status: 'COMPLETED' })));
      fixture.componentInstance.openDiagnosisDialog();
      fixture.detectChanges();
      setGoal(fixture, 'Find reliability risks.');
      submitDiagnosis(fixture);

      await vi.advanceTimersByTimeAsync(0);
      expect(getDiagnosisEvidence).not.toHaveBeenCalled();
      await vi.advanceTimersByTimeAsync(2000);
      await vi.advanceTimersByTimeAsync(6000);

      expect(getDiagnosisEvidence).toHaveBeenCalledTimes(1);
      expect(getDiagnosisEvidence).toHaveBeenCalledWith(projectId, 'diagnosis-id');
    });

    it.each([
      ['sufficient', 'Sufficient evidence'],
      ['limited', 'Limited evidence'],
      ['none', 'No evidence'],
    ] as const)(
      'labels a %s recommendation "%s" on the collapsed card and gives the reason inside',
      (level, label) => {
        getDiagnosisEvidence.mockReturnValue(
          of(
            diagnosisEvidence({
              recommendations: [
                {
                  rank: 1,
                  title: 'Add an index for customer lookup',
                  bottleneck: { type: 'database', componentId: 'component-id' },
                  citedFindings: [],
                  evidenceStatus: { level, reason: `The reason for ${level}.` },
                },
              ],
            }),
          ),
        );
        showCompleted([diagnosisRecommendation([])]);

        const badge = firstCard().querySelector('summary .evidence-badge') as HTMLElement;
        expect(badge.textContent?.trim()).toBe(label);
        expect(badge.getAttribute('data-level')).toBe(level);

        const { details } = expandFirstCard();
        expect(details.textContent).toContain(label);
        expect(details.textContent).toContain(`The reason for ${level}.`);
      },
    );

    it('explains each cited finding, and says when its details were not recorded', () => {
      getDiagnosisEvidence.mockReturnValue(
        of(
          diagnosisEvidence({
            recorded: { findings: true, codeChanges: true },
            findings: [loopFinding],
          }),
        ),
      );
      showCompleted([diagnosisRecommendation([loopFinding.key, 'public.orders(customer_id)'])]);

      const { details } = expandFirstCard();
      const text = details.textContent ?? '';

      expect(text).toContain('Query inside a loop');
      expect(text).toContain(loopFinding.detail);
      expect(text).toContain(loopFinding.key);
      expect(text).toContain('public.orders(customer_id)');
      expect(text.match(/Details not recorded for this diagnosis/g)).toHaveLength(1);
    });

    it('shows no badge and a loading message until the evidence arrives', () => {
      const pending = new Subject<DiagnosisEvidence>();
      getDiagnosisEvidence.mockReturnValue(pending);
      showCompleted([diagnosisRecommendation([loopFinding.key])]);

      expect(firstCard().querySelector('.evidence-badge')).toBeNull();
      const { details } = expandFirstCard();
      expect(details.textContent).toContain('Loading evidence…');
      expect(details.textContent).not.toContain(loopFinding.key);

      pending.next(diagnosisEvidence());
      pending.complete();
      fixture.detectChanges();
      expect(firstCard().querySelector('.evidence-badge')).not.toBeNull();
      expect(details.textContent).not.toContain('Loading evidence…');
    });

    it('keeps the result and recommendations when the evidence cannot be loaded', () => {
      getDiagnosisEvidence.mockReturnValue(
        throwError(
          () =>
            new HttpErrorResponse({
              status: 503,
              statusText: 'Service Unavailable',
              error: { detail: 'The evidence service is unavailable.' },
            }),
        ),
      );
      showCompleted([diagnosisRecommendation(['public.orders(customer_id)'])]);

      const element = fixture.nativeElement as HTMLElement;
      expect(fixture.componentInstance.selectedDiagnosis()?.status).toBe('COMPLETED');
      expect(element.textContent).not.toContain('Result unavailable');
      expect(element.textContent).toContain('Add an index for customer lookup');
      expect(firstCard().querySelector('.evidence-badge')).toBeNull();

      const { details } = expandFirstCard();
      expect(details.textContent).toContain(
        'Evidence unavailable. The recommendations are still complete.',
      );
      expect(details.textContent).toContain('public.orders(customer_id)');
      expect(details.textContent).not.toContain('Details not recorded');
    });

    it('ignores a late evidence reply once the diagnosis is no longer selected', () => {
      const pending = new Subject<DiagnosisEvidence>();
      getDiagnosisEvidence.mockReturnValue(pending);
      getDiagnosis.mockReturnValue(
        of(diagnosis({ status: 'COMPLETED', recommendations: [diagnosisRecommendation([])] })),
      );
      queryParams.next(convertToParamMap({ diagnosis: 'diagnosis-id' }));
      fixture.detectChanges();
      expect(fixture.componentInstance.evidenceLoading()).toBe(true);

      queryParams.next(convertToParamMap({}));
      fixture.detectChanges();
      pending.next(diagnosisEvidence());
      pending.complete();
      fixture.detectChanges();

      expect(fixture.componentInstance.selectedDiagnosis()).toBeNull();
      expect(fixture.componentInstance.diagnosisEvidence()).toBeNull();
      expect(fixture.componentInstance.evidenceLoading()).toBe(false);
    });

    it('shows the measured runs in their own section between the variant results and the recommendations', () => {
      getDiagnosisEvidence.mockReturnValue(
        of(
          diagnosisEvidence({
            variants: [
              {
                id: 'baseline',
                recommendationRanks: [],
                disposition: 'scored',
                codeChanges: [],
                runs: [
                  {
                    runNumber: 1,
                    seed: 0,
                    outcome: 'ok',
                    metrics: { latencyP95: 120.5 },
                    correctness: [{ type: 'testsPass', passed: true }],
                    startedAt: '2026-11-20T12:00:00Z',
                    finishedAt: '2026-11-20T12:00:30Z',
                  },
                ],
              },
            ],
          }),
        ),
      );
      showCompleted([diagnosisRecommendation([])]);

      const text = (fixture.nativeElement as HTMLElement).textContent ?? '';
      const panel = (fixture.nativeElement as HTMLElement).querySelector('app-evidence-panel');
      expect(panel?.textContent).toContain('Each variant ran 3 times for 30 s');
      expect(panel?.querySelector('table')?.textContent).toContain('120.5 ms');
      expect(text.indexOf('Variant results')).toBeLessThan(
        text.indexOf('Evidence behind the numbers'),
      );
      expect(text.indexOf('Evidence behind the numbers')).toBeLessThan(
        text.indexOf('Recommendations'),
      );
    });

    it('shows loading in the evidence section until the evidence arrives', () => {
      getDiagnosisEvidence.mockReturnValue(new Subject<DiagnosisEvidence>());
      showCompleted([diagnosisRecommendation([])]);

      const panel = (fixture.nativeElement as HTMLElement).querySelector('app-evidence-panel');
      expect(panel?.textContent).toContain('Loading evidence…');
      expect(panel?.querySelector('table')).toBeNull();
    });

    it('keeps the variant results when the evidence section cannot load', () => {
      getDiagnosisEvidence.mockReturnValue(
        throwError(() => new HttpErrorResponse({ status: 503, statusText: 'Service Unavailable' })),
      );
      showCompleted([diagnosisRecommendation([])]);

      const element = fixture.nativeElement as HTMLElement;
      expect(element.querySelector('app-evidence-panel')?.textContent).toContain(
        'Evidence unavailable. The results above are still complete.',
      );
      expect(element.textContent).toContain('Variant results');
      expect(element.textContent).not.toContain('Result unavailable');
    });
  });

  it('allows multiple recommendations to stay expanded at once', () => {
    createDiagnosis.mockReturnValue(
      of(
        diagnosis({
          status: 'COMPLETED',
          recommendations: [
            diagnosisRecommendation([]),
            {
              ...diagnosisRecommendation([]),
              rank: 2,
              title: 'Cache the price lookup',
            },
          ],
        }),
      ),
    );
    fixture.componentInstance.openDiagnosisDialog();
    fixture.detectChanges();
    setGoal(fixture, 'Find reliability risks.');
    submitDiagnosis(fixture);
    fixture.detectChanges();

    const cards = Array.from(
      (fixture.nativeElement as HTMLElement).querySelectorAll('.recommendation-card'),
    ) as HTMLDetailsElement[];
    cards.forEach((card) => {
      (card.querySelector('summary') as HTMLElement).click();
    });
    fixture.detectChanges();

    expect(cards.map((card) => card.open)).toEqual([true, true]);
  });

  it('resets recommendation disclosure when the selected diagnosis changes', () => {
    getDiagnosis.mockImplementation((_projectId: string, id: string) =>
      of(
        diagnosis({
          id,
          status: 'COMPLETED',
          request_payload: { goal: `Goal for ${id}` },
          recommendations: [
            {
              ...diagnosisRecommendation([]),
              title: `Recommendation for ${id}`,
            },
          ],
        }),
      ),
    );
    getDiagnosisResult.mockReturnValue(of(diagnosisResult()));
    queryParams.next(convertToParamMap({ diagnosis: 'first-run' }));
    fixture.detectChanges();

    const firstCard = (fixture.nativeElement as HTMLElement).querySelector(
      '.recommendation-card',
    ) as HTMLDetailsElement;
    (firstCard.querySelector('summary') as HTMLElement).click();
    fixture.detectChanges();
    expect(firstCard.open).toBe(true);

    queryParams.next(convertToParamMap({ diagnosis: 'second-run' }));
    fixture.detectChanges();

    const secondCard = (fixture.nativeElement as HTMLElement).querySelector(
      '.recommendation-card',
    ) as HTMLDetailsElement;
    expect(secondCard).toBe(firstCard);
    expect(secondCard.open).toBe(false);
    expect(secondCard.querySelector('summary')?.textContent).toContain(
      'Recommendation for second-run',
    );
  });

  it('keeps the empty recommendations state when a completed diagnosis has no recommendations', () => {
    createDiagnosis.mockReturnValue(of(diagnosis({ status: 'COMPLETED', recommendations: [] })));
    fixture.componentInstance.openDiagnosisDialog();
    fixture.detectChanges();
    setGoal(fixture, 'Find reliability risks.');
    submitDiagnosis(fixture);
    fixture.detectChanges();

    const element = fixture.nativeElement as HTMLElement;
    expect(element.querySelectorAll('.recommendation-card')).toHaveLength(0);
    expect(element.querySelector('.recommendations-unavailable')).not.toBeNull();
  });

  it('keeps diagnosis COMPLETED when result retrieval fails', () => {
    getDiagnosisResult.mockReturnValue(
      throwError(
        () =>
          new HttpErrorResponse({
            status: 503,
            statusText: 'Service Unavailable',
            error: { detail: 'The result service is unavailable.' },
          }),
      ),
    );
    createDiagnosis.mockReturnValue(of(diagnosis({ status: 'COMPLETED' })));
    fixture.componentInstance.openDiagnosisDialog();
    fixture.detectChanges();
    setGoal(fixture, 'Find reliability risks.');
    submitDiagnosis(fixture);
    fixture.detectChanges();

    expect(fixture.componentInstance.selectedDiagnosis()?.status).toBe('COMPLETED');
    expect(fixture.nativeElement.textContent).toContain('Result unavailable');
    expect(fixture.nativeElement.textContent).toContain('The result service is unavailable.');
    expect(fixture.nativeElement.textContent).toContain('The diagnosis itself is still complete.');
    expect(fixture.nativeElement.textContent).not.toContain('Diagnosis failed');
  });

  it('fetches the result once when polling reaches COMPLETED', async () => {
    vi.useFakeTimers();
    createDiagnosis.mockReturnValue(of(diagnosis({ status: 'RUNNING' })));
    getDiagnosis
      .mockReturnValueOnce(of(diagnosis({ status: 'RUNNING' })))
      .mockReturnValueOnce(of(diagnosis({ status: 'COMPLETED' })));
    fixture.componentInstance.openDiagnosisDialog();
    fixture.detectChanges();
    setGoal(fixture, 'Find reliability risks.');
    submitDiagnosis(fixture);

    await vi.advanceTimersByTimeAsync(0);
    expect(getDiagnosisResult).not.toHaveBeenCalled();
    await vi.advanceTimersByTimeAsync(2000);
    await vi.advanceTimersByTimeAsync(6000);

    expect(getDiagnosisResult).toHaveBeenCalledTimes(1);
    expect(getDiagnosisResult).toHaveBeenCalledWith(projectId, 'diagnosis-id');
    vi.useRealTimers();
  });

  it('keeps the dialog and goal open with the backend detail after a 422 response', () => {
    createDiagnosis.mockReturnValue(
      throwError(
        () =>
          new HttpErrorResponse({
            status: 422,
            statusText: 'Unprocessable Entity',
            error: {
              title: 'Validation failed',
              status: 422,
              detail: 'The goal is not specific enough.',
            },
          }),
      ),
    );
    fixture.componentInstance.openDiagnosisDialog();
    fixture.detectChanges();
    setGoal(fixture, 'Review the system.');

    submitDiagnosis(fixture);

    expect(fixture.nativeElement.querySelector('dialog')).not.toBeNull();
    expect((fixture.nativeElement.querySelector('textarea') as HTMLTextAreaElement).value).toBe(
      'Review the system.',
    );
    expect(fixture.nativeElement.querySelector('[role="alert"]')?.textContent).toContain(
      'The goal is not specific enough.',
    );
  });

  it('shows every field problem from the backend, not the generic detail, after a 422 response', () => {
    createDiagnosis.mockReturnValue(
      throwError(
        () =>
          new HttpErrorResponse({
            status: 422,
            statusText: 'Unprocessable Entity',
            error: {
              title: 'Unprocessable Content',
              status: 422,
              detail: 'The request is invalid.',
              errors: [
                {
                  path: 'request_payload.sandbox.port',
                  message: 'port must be between 1 and 65535',
                },
                {
                  path: 'request_payload.sandbox.requests[0].path',
                  message: 'path must start with /',
                },
              ],
            },
          }),
      ),
    );
    fixture.componentInstance.openDiagnosisDialog();
    fixture.detectChanges();
    setGoal(fixture, 'Review the system.');

    submitDiagnosis(fixture);

    const alertText = fixture.nativeElement.querySelector('[role="alert"]')?.textContent;
    expect(alertText).toContain('port must be between 1 and 65535');
    expect(alertText).toContain('path must start with /');
    expect(alertText).not.toContain('The request is invalid.');
  });

  it('prefixes a field problem with its path when the message does not already name the field', () => {
    createDiagnosis.mockReturnValue(
      throwError(
        () =>
          new HttpErrorResponse({
            status: 422,
            statusText: 'Unprocessable Entity',
            error: {
              title: 'Unprocessable Content',
              status: 422,
              detail: 'The request is invalid.',
              errors: [
                { path: 'query.page', message: 'Input should be greater than or equal to 0' },
              ],
            },
          }),
      ),
    );
    fixture.componentInstance.openDiagnosisDialog();
    fixture.detectChanges();
    setGoal(fixture, 'Review the system.');

    submitDiagnosis(fixture);

    const alertText = fixture.nativeElement.querySelector('[role="alert"]')?.textContent;
    expect(alertText).toContain('query.page: Input should be greater than or equal to 0');
  });

  function showCompletedDashboard(): void {
    listDiagnoses.mockReturnValue(
      of(
        diagnosisPage([
          diagnosisRun({
            id: 'running-run',
            status: 'RUNNING',
            completedAt: null,
            findingCount: null,
          }),
          diagnosisRun(),
        ]),
      ),
    );
    getDiagnosis.mockReturnValue(
      of(
        diagnosis({
          id: 'completed-run',
          status: 'COMPLETED',
          recommendations: [
            diagnosisRecommendation(['customers table has no index']),
            {
              ...diagnosisRecommendation([]),
              rank: 2,
              title: 'Cache the price lookup',
              bottleneck: { type: 'cpu', componentId: 'component-id' },
              expectedGain: { metric: 'latencyP95', estimatedImprovementPercent: 40 },
            },
          ],
        }),
      ),
    );
    fixture.componentInstance.reloadDashboard();
    fixture.detectChanges();
  }

  it('shows the latest completed diagnosis and its recommendations', () => {
    showCompletedDashboard();
    const element = fixture.nativeElement as HTMLElement;

    expect(getDiagnosis).toHaveBeenCalledWith(projectId, 'completed-run');
    expect(element.querySelector('app-diagnosis-latest-summary')?.textContent).toContain(
      'Make checkout faster',
    );
    expect(element.textContent).toContain('Add an index for customer lookup');
    expect(element.textContent).toContain('Checkout API');
    expect(element.textContent).toContain('Est. 25% on latencyP95');
    expect(element.textContent).toContain('2 shown');
  });

  it('filters recommendations by bottleneck and sorts them by estimated gain', () => {
    showCompletedDashboard();
    const element = fixture.nativeElement as HTMLElement;
    const cpuChip = [...element.querySelectorAll('app-diagnosis-bottleneck-filters button')].find(
      (button) => button.textContent?.includes('CPU'),
    ) as HTMLButtonElement;

    cpuChip.click();
    fixture.detectChanges();
    expect(element.textContent).toContain('Cache the price lookup');
    expect(element.textContent).not.toContain('Add an index for customer lookup');
    expect(element.textContent).toContain('1 shown');

    fixture.componentInstance.setBottleneckFilter('');
    fixture.componentInstance.updateToolbar({ key: 'sort', value: 'gain' });
    fixture.detectChanges();
    expect(
      [...element.querySelectorAll('.finding-title')].map((title) => title.textContent?.trim()),
    ).toEqual(['Cache the price lookup', 'Add an index for customer lookup']);
  });

  it('links recent runs to their results and to History', () => {
    showCompletedDashboard();
    const links = [
      ...(fixture.nativeElement as HTMLElement).querySelectorAll('app-diagnosis-recent-runs a'),
    ];

    expect(links.map((link) => link.getAttribute('href'))).toEqual([
      `/projects/${projectId}/diagnoses/history`,
      `/projects/${projectId}/diagnoses?diagnosis=running-run`,
      `/projects/${projectId}/diagnoses?diagnosis=completed-run`,
    ]);
  });

  it('shows an error with a retry when the diagnoses cannot be loaded', () => {
    listDiagnoses.mockReturnValueOnce(throwError(() => new HttpErrorResponse({ status: 503 })));
    fixture.componentInstance.reloadDashboard();
    fixture.detectChanges();
    const element = fixture.nativeElement as HTMLElement;
    expect(element.querySelector('app-error-panel')).not.toBeNull();

    (element.querySelector('app-error-panel .retry') as HTMLButtonElement).click();
    fixture.detectChanges();

    expect(element.querySelector('app-error-panel')).toBeNull();
    expect(element.textContent).toContain('No completed diagnosis yet');
  });

  it('returns to the dashboard when the diagnosis leaves the address', () => {
    getDiagnosis.mockReturnValue(of(diagnosis({ status: 'FAILED' })));
    queryParams.next(convertToParamMap({ diagnosis: 'diagnosis-id' }));
    fixture.detectChanges();
    expect(fixture.componentInstance.selectedDiagnosis()).not.toBeNull();

    queryParams.next(convertToParamMap({}));
    fixture.detectChanges();

    expect(fixture.componentInstance.selectedDiagnosis()).toBeNull();
    expect(listDiagnoses).toHaveBeenCalledTimes(2);
    expect(fixture.nativeElement.textContent).toContain('No completed diagnosis yet');
  });
});

function setGoal(fixture: ComponentFixture<PredeploymentDiagnosesPage>, value: string): void {
  const textarea = fixture.nativeElement.querySelector('textarea') as HTMLTextAreaElement;
  textarea.value = value;
  textarea.dispatchEvent(new Event('input', { bubbles: true }));
  fixture.detectChanges();
}

function submitDiagnosis(fixture: ComponentFixture<PredeploymentDiagnosesPage>): void {
  const form = fixture.nativeElement.querySelector('form') as HTMLFormElement;
  form.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }));
  fixture.detectChanges();
}

function diagnosisResult(overrides: Partial<DiagnosisResult> = {}): DiagnosisResult {
  const variants: DiagnosisVariantResult[] = (
    ['baseline', 'sandboxA', 'sandboxB', 'solo'] as const
  ).map((variantId) => ({
    variantId,
    disposition: 'notMeasured',
    runCount: 0,
  }));

  return {
    specHash: `sha256:${'a'.repeat(64)}`,
    source: 'none',
    workloadKind: 'synthetic',
    runsPerVariant: 3,
    variants,
    decision: { result: 'notMeasured', variantIds: [] },
    explanation: 'Real benchmarking has not been performed.',
    ...overrides,
  };
}

// By default the evidence has an entry for recommendation 1 and nothing recorded about findings.
function diagnosisEvidence(overrides: Partial<DiagnosisEvidence> = {}): DiagnosisEvidence {
  return {
    measuredWith: { durationSeconds: 30, virtualUsers: 4, runs: 3, seed: 0, source: 'sandbox' },
    recorded: { findings: false, codeChanges: false },
    findings: [],
    recommendations: [
      {
        rank: 1,
        title: 'Add an index for customer lookup',
        bottleneck: { type: 'database', componentId: 'component-id' },
        citedFindings: [],
        evidenceStatus: { level: 'limited', reason: 'Measured, but cites no findings.' },
      },
    ],
    variants: [],
    ...overrides,
  };
}

function diagnosisRecommendation(evidence: string[]): DiagnosisRecommendation {
  return {
    rank: 1,
    title: 'Add an index for customer lookup',
    bottleneck: { type: 'database', componentId: 'component-id' },
    rationale: 'The lookup can scan many records.',
    proposedChange: 'Add an index on the customer lookup column.',
    strategy: 'indexing',
    expectedGain: { metric: 'latencyP95', estimatedImprovementPercent: 25 },
    synergiesWith: [],
    conflictsWith: [],
    evidence,
  };
}

function diagnosisPage(content: DiagnosisSummary[]): DiagnosisPage {
  return { content, page: 0, size: 20, totalElements: content.length, totalPages: 1, last: true };
}

function diagnosisRun(overrides: Partial<DiagnosisSummary> = {}): DiagnosisSummary {
  return {
    id: 'completed-run',
    projectId: 'project-id',
    goal: 'Make checkout faster',
    status: 'COMPLETED',
    createdAt: '2026-10-31T23:27:00Z',
    completedAt: '2026-10-31T23:28:05Z',
    findingCount: 2,
    topBottleneckType: 'database',
    ...overrides,
  };
}

function loadedProjectDetails(projectId: string) {
  return {
    project: {
      id: projectId,
      name: 'Checkout',
      description: 'Online store',
      architectureType: 'serverless' as const,
    },
    repositories: [],
    components: [
      {
        id: 'component-id',
        repositoryId: null,
        name: 'Checkout API',
        componentType: 'SERVICE',
        description: null,
        technology: null,
        sourcePath: null,
      },
    ],
    relationships: [],
    environments: [],
    integrations: [],
    databaseMetadata: [],
  };
}
