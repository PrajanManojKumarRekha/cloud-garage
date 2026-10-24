import { ComponentFixture, TestBed } from '@angular/core/testing';

import { DIAGNOSIS_ANALYZED_COMPONENTS_FIXTURE } from '../../diagnosis-dashboard.fixture';
import { DiagnosisComponentsAnalyzed } from './diagnosis-components-analyzed';

describe('DiagnosisComponentsAnalyzed', () => {
  let fixture: ComponentFixture<DiagnosisComponentsAnalyzed>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [DiagnosisComponentsAnalyzed],
    }).compileComponents();

    fixture = TestBed.createComponent(DiagnosisComponentsAnalyzed);
    fixture.componentRef.setInput('components', DIAGNOSIS_ANALYZED_COMPONENTS_FIXTURE);
    fixture.detectChanges();
  });

  it('renders each analyzed component as complete', () => {
    const text = fixture.nativeElement.textContent;

    expect(text).toContain('Components analyzed');
    expect(text).toContain('Project Service');
    expect(text).toContain('Diagnosis Service');
    expect(fixture.nativeElement.querySelectorAll('.complete')).toHaveLength(4);
  });
});
