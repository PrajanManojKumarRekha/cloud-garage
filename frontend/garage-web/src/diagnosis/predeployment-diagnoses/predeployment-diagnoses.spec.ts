import { HttpErrorResponse } from '@angular/common/http';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { ActivatedRoute, convertToParamMap, ParamMap } from '@angular/router';
import { BehaviorSubject, of, Subject, throwError } from 'rxjs';

import { DiagnosisService } from '../../shared/data-access/diagnosis/diagnosis.service';
import { DiagnosisDetail } from '../../shared/data-access/diagnosis/diagnosis.types';
import { PredeploymentDiagnosesPage } from './predeployment-diagnoses';

describe('PredeploymentDiagnosesPage', () => {
  const projectId = '0f070293-4040-4d38-8730-8085e49226a1';
  let fixture: ComponentFixture<PredeploymentDiagnosesPage>;
  let createDiagnosis: ReturnType<typeof vi.fn>;
  let getDiagnosis: ReturnType<typeof vi.fn>;
  let confirmDiagnosis: ReturnType<typeof vi.fn>;
  let routeParams: BehaviorSubject<ParamMap>;

  beforeEach(async () => {
    createDiagnosis = vi.fn().mockReturnValue(of({}));
    getDiagnosis = vi.fn().mockReturnValue(of(diagnosis()));
    confirmDiagnosis = vi.fn().mockReturnValue(of({}));
    routeParams = new BehaviorSubject(convertToParamMap({ projectId }));
    await TestBed.configureTestingModule({
      imports: [PredeploymentDiagnosesPage],
      providers: [
        {
          provide: ActivatedRoute,
          useValue: { paramMap: routeParams.asObservable() },
        },
        {
          provide: DiagnosisService,
          useValue: {
            createProjectDiagnosis: createDiagnosis,
            getProjectDiagnosis: getDiagnosis,
            confirmProjectDiagnosisSpec: confirmDiagnosis,
          },
        },
      ],
    }).compileComponents();

    fixture = TestBed.createComponent(PredeploymentDiagnosesPage);
    fixture.detectChanges();
  });

  afterEach(() => vi.useRealTimers());

  it('renders the diagnosis header, toolbar, and summary cards', () => {
    const element = fixture.nativeElement as HTMLElement;

    expect(element.textContent).toContain('Cloud diagnostics');
    expect(element.textContent).toContain('Predeployment diagnoses');
    expect(element.textContent).toContain('Find bottlenecks before they reach production.');
    expect(element.querySelector('app-diagnosis-toolbar')).not.toBeNull();
    expect(element.querySelector('app-diagnosis-latest-summary')).not.toBeNull();
    expect(element.querySelector('app-diagnosis-summary')).not.toBeNull();
    expect(element.textContent).toContain('12');
    expect(element.textContent).toContain('Analysis complete');
  });

  it('opens the diagnosis dialog from the Run diagnosis button', () => {
    const button = fixture.nativeElement.querySelector('.run-button') as HTMLButtonElement;

    button.click();
    fixture.detectChanges();

    expect(fixture.nativeElement.querySelector('dialog')).not.toBeNull();
    expect(fixture.nativeElement.textContent).toContain('Run predeployment diagnosis');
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
    expect(fixture.nativeElement.textContent).toContain('Diagnosis completed');
    expect(fixture.nativeElement.querySelector('app-diagnosis-summary')).toBeNull();
    vi.useRealTimers();
  });

  it('stops polling at FAILED and shows the backend failure message', async () => {
    vi.useFakeTimers();
    createDiagnosis.mockReturnValue(of(diagnosis()));
    getDiagnosis.mockReturnValue(
      of(diagnosis({ status: 'FAILED', error_message: 'The language model is unavailable.' })),
    );
    fixture.componentInstance.openDiagnosisDialog();
    fixture.detectChanges();
    setGoal(fixture, 'Improve checkout reliability.');
    submitDiagnosis(fixture);
    await vi.advanceTimersByTimeAsync(0);
    fixture.detectChanges();
    await vi.advanceTimersByTimeAsync(6000);

    expect(getDiagnosis).toHaveBeenCalledTimes(1);
    expect(fixture.nativeElement.textContent).toContain('The language model is unavailable.');
    expect(fixture.nativeElement.querySelector('app-diagnosis-summary')).toBeNull();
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

  it('renders toolbar controls', () => {
    const element = fixture.nativeElement as HTMLElement;

    expect(element.querySelector('input[type="search"]')).not.toBeNull();
    expect(element.querySelectorAll('select')).toHaveLength(3);
  });

  it('filters visible findings when a severity chip is selected', () => {
    const element = fixture.nativeElement as HTMLElement;
    const highChip = [...element.querySelectorAll('app-diagnosis-severity-filters button')].find(
      (button) => button.textContent?.includes('High'),
    ) as HTMLButtonElement;

    highChip.click();
    fixture.detectChanges();

    expect(element.textContent).toContain('N+1 queries in predictions');
    expect(element.textContent).not.toContain('Inefficient database index');
    expect(element.textContent).not.toContain('Large bundle size');
    expect(element.textContent).toContain('1 shown');
  });

  it('renders the recent runs and analyzed components side panels from page data', () => {
    const element = fixture.nativeElement as HTMLElement;

    expect(element.querySelector('app-diagnosis-recent-runs')).not.toBeNull();
    expect(element.querySelector('app-diagnosis-components-analyzed')).not.toBeNull();
    expect(element.textContent).toContain('Recent runs');
    expect(element.textContent).toContain('Components analyzed');
    expect(element.textContent).toContain('Diagnosis Service');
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
