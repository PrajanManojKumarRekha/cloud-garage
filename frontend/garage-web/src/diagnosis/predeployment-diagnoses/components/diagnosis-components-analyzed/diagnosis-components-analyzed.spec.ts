import { ComponentFixture, TestBed } from '@angular/core/testing';

import { DiagnosisComponentsAnalyzed } from './diagnosis-components-analyzed';

describe('DiagnosisComponentsAnalyzed', () => {
  let fixture: ComponentFixture<DiagnosisComponentsAnalyzed>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [DiagnosisComponentsAnalyzed],
    }).compileComponents();

    fixture = TestBed.createComponent(DiagnosisComponentsAnalyzed);
    fixture.componentRef.setInput('components', [
      { id: 'c-api', name: 'Checkout API', recommendationCount: 2 },
      { id: 'c-web', name: 'Web client', recommendationCount: 0 },
    ]);
    fixture.detectChanges();
  });

  it('shows how many recommendations point at each component', () => {
    const text = fixture.nativeElement.textContent;

    expect(text).toContain('Components analyzed');
    expect(text).toContain('Checkout API');
    expect(text).toContain('2 recommendations');
    expect(text).toContain('Web client');
    expect(fixture.nativeElement.querySelectorAll('.complete')).toHaveLength(1);
  });
});
