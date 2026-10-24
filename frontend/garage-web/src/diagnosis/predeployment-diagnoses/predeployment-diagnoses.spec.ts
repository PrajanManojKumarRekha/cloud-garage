import { ComponentFixture, TestBed } from '@angular/core/testing';

import { PredeploymentDiagnosesPage } from './predeployment-diagnoses';

describe('PredeploymentDiagnosesPage', () => {
  let fixture: ComponentFixture<PredeploymentDiagnosesPage>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [PredeploymentDiagnosesPage],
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

  it('handles the run diagnosis action without making an API call', () => {
    const button = fixture.nativeElement.querySelector('.run-button') as HTMLButtonElement;

    button.click();
    fixture.detectChanges();

    expect(fixture.componentInstance.runRequested()).toBe(true);
    expect(fixture.nativeElement.textContent).toContain('Diagnosis run requested.');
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
