import { ComponentFixture, TestBed } from '@angular/core/testing';

import { DiagnosisToolbar } from './diagnosis-toolbar';

describe('DiagnosisToolbar', () => {
  let fixture: ComponentFixture<DiagnosisToolbar>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [DiagnosisToolbar],
    }).compileComponents();

    fixture = TestBed.createComponent(DiagnosisToolbar);
    fixture.detectChanges();
  });

  it('renders search, severity, component, and sort controls', () => {
    const element = fixture.nativeElement as HTMLElement;

    expect(element.querySelector('input[type="search"]')).not.toBeNull();
    expect(element.querySelectorAll('select')).toHaveLength(3);
    expect(element.textContent).toContain('All severities');
    expect(element.textContent).toContain('All components');
    expect(element.textContent).toContain('Latest run');
  });
});
