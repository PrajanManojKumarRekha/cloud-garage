import { ComponentFixture, TestBed } from '@angular/core/testing';

import { DIAGNOSIS_FINDINGS_FIXTURE } from '../../diagnosis-dashboard.fixture';
import { DiagnosisFindingCard } from './diagnosis-finding-card';

describe('DiagnosisFindingCard', () => {
  let fixture: ComponentFixture<DiagnosisFindingCard>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [DiagnosisFindingCard],
    }).compileComponents();

    fixture = TestBed.createComponent(DiagnosisFindingCard);
    fixture.componentRef.setInput('finding', DIAGNOSIS_FINDINGS_FIXTURE[0]);
    fixture.detectChanges();
  });

  it('expands and collapses evidence and recommendation', () => {
    const element = fixture.nativeElement as HTMLElement;
    const toggle = element.querySelector('.finding-toggle') as HTMLButtonElement;

    expect(element.textContent).not.toContain('Evidence');
    toggle.click();
    fixture.detectChanges();
    expect(element.textContent).toContain('Evidence');
    expect(element.textContent).toContain('Recommendation');

    toggle.click();
    fixture.detectChanges();
    expect(element.textContent).not.toContain('Evidence');
  });
});
