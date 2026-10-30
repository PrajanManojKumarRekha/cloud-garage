import { HttpErrorResponse } from '@angular/common/http';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { ActivatedRoute, convertToParamMap } from '@angular/router';
import { of, Subject, throwError } from 'rxjs';

import { DiagnosisService } from '../../shared/data-access/diagnosis/diagnosis.service';
import { PredeploymentDiagnosesPage } from './predeployment-diagnoses';

describe('PredeploymentDiagnosesPage', () => {
  const projectId = '0f070293-4040-4d38-8730-8085e49226a1';
  let fixture: ComponentFixture<PredeploymentDiagnosesPage>;
  let createDiagnosis: ReturnType<typeof vi.fn>;

  beforeEach(async () => {
    createDiagnosis = vi.fn().mockReturnValue(of({}));
    await TestBed.configureTestingModule({
      imports: [PredeploymentDiagnosesPage],
      providers: [
        {
          provide: ActivatedRoute,
          useValue: { paramMap: of(convertToParamMap({ projectId })) },
        },
        {
          provide: DiagnosisService,
          useValue: { createProjectDiagnosis: createDiagnosis },
        },
      ],
    }).compileComponents();

    fixture = TestBed.createComponent(PredeploymentDiagnosesPage);
    fixture.detectChanges();
  });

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
