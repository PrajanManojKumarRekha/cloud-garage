import { ComponentFixture, TestBed } from '@angular/core/testing';

import { DiagnosisToolbar } from './diagnosis-toolbar';

describe('DiagnosisToolbar', () => {
  let fixture: ComponentFixture<DiagnosisToolbar>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [DiagnosisToolbar],
    }).compileComponents();

    fixture = TestBed.createComponent(DiagnosisToolbar);
    fixture.componentRef.setInput('components', [
      { id: 'c-api', name: 'Checkout API', recommendationCount: 1 },
    ]);
    fixture.detectChanges();
  });

  it('renders search, the project components, and sort controls', () => {
    const element = fixture.nativeElement as HTMLElement;

    expect(element.querySelector('input[type="search"]')).not.toBeNull();
    expect(element.querySelectorAll('select')).toHaveLength(2);
    expect(element.textContent).toContain('All components');
    expect(element.textContent).toContain('Checkout API');
    expect(element.textContent).toContain('Largest estimated gain');
  });
});
