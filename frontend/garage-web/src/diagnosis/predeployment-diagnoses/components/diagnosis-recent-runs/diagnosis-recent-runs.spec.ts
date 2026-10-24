import { ComponentFixture, TestBed } from '@angular/core/testing';

import { DIAGNOSIS_RECENT_RUNS_FIXTURE } from '../../diagnosis-dashboard.fixture';
import { DiagnosisRecentRuns } from './diagnosis-recent-runs';

describe('DiagnosisRecentRuns', () => {
  let fixture: ComponentFixture<DiagnosisRecentRuns>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [DiagnosisRecentRuns],
    }).compileComponents();

    fixture = TestBed.createComponent(DiagnosisRecentRuns);
    fixture.componentRef.setInput('runs', DIAGNOSIS_RECENT_RUNS_FIXTURE);
    fixture.detectChanges();
  });

  it('renders statuses, finding counts, and durations', () => {
    const text = fixture.nativeElement.textContent;

    expect(text).toContain('Recent runs');
    expect(text).toContain('Complete');
    expect(text).toContain('12 findings');
    expect(text).toContain('4m 32s');
    expect(text).toContain('Failed');
    expect(text).toContain('1m 05s');
  });
});
