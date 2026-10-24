import { ComponentFixture, TestBed } from '@angular/core/testing';

import { DiagnosisSeverityFilters } from './diagnosis-severity-filters';

describe('DiagnosisSeverityFilters', () => {
  let fixture: ComponentFixture<DiagnosisSeverityFilters>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [DiagnosisSeverityFilters],
    }).compileComponents();

    fixture = TestBed.createComponent(DiagnosisSeverityFilters);
    fixture.componentRef.setInput('counts', {
      ALL: 4,
      CRITICAL: 0,
      HIGH: 1,
      MEDIUM: 2,
      LOW: 1,
    });
    fixture.componentRef.setInput('selected', 'ALL');
    fixture.detectChanges();
  });

  it('renders each severity chip with its count', () => {
    const text = fixture.nativeElement.textContent;

    expect(text).toContain('All4');
    expect(text).toContain('High1');
    expect(text).toContain('Medium2');
    expect(text).toContain('Low1');
  });
});
