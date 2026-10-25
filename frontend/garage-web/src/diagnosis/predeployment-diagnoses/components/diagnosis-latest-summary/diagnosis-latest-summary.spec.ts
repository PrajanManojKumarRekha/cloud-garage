import { ComponentFixture, TestBed } from '@angular/core/testing';

import { DIAGNOSIS_DASHBOARD_FIXTURE } from '../../diagnosis-dashboard.fixture';
import { DiagnosisLatestSummary } from './diagnosis-latest-summary';

describe('DiagnosisLatestSummary', () => {
  let fixture: ComponentFixture<DiagnosisLatestSummary>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [DiagnosisLatestSummary],
    }).compileComponents();

    fixture = TestBed.createComponent(DiagnosisLatestSummary);
    fixture.componentRef.setInput('run', DIAGNOSIS_DASHBOARD_FIXTURE.latestRun);
    fixture.detectChanges();
  });

  it('renders latest run values', () => {
    expect(fixture.nativeElement.textContent).toContain('Analysis complete');
    expect(fixture.nativeElement.textContent).toContain('12');
    expect(fixture.nativeElement.textContent).toContain('4m 32s');
    expect(fixture.nativeElement.textContent).toContain('HIGH');
  });
});
