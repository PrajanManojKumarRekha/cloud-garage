import { ComponentFixture, TestBed } from '@angular/core/testing';

import { DIAGNOSIS_DASHBOARD_FIXTURE } from '../../diagnosis-dashboard.fixture';
import { DiagnosisSummary } from './diagnosis-summary';

describe('DiagnosisSummary', () => {
  let fixture: ComponentFixture<DiagnosisSummary>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [DiagnosisSummary],
    }).compileComponents();

    fixture = TestBed.createComponent(DiagnosisSummary);
    fixture.componentRef.setInput('summary', DIAGNOSIS_DASHBOARD_FIXTURE);
    fixture.detectChanges();
  });

  it('renders summary and severity values', () => {
    const text = fixture.nativeElement.textContent;

    expect(text).toContain('Project health snapshot');
    expect(text).toContain('12');
    expect(text).toContain('8 components');
    expect(text).toContain('3 High');
    expect(text).toContain('6 Medium');
  });
});
