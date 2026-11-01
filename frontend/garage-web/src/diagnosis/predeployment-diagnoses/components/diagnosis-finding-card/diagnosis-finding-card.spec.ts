import { ComponentFixture, TestBed } from '@angular/core/testing';

import { DashboardRecommendation } from '../../diagnosis-dashboard.types';
import { DiagnosisFindingCard } from './diagnosis-finding-card';

const recommendation: DashboardRecommendation = {
  id: 'run-1-1',
  rank: 1,
  title: 'Add an index for customer lookup',
  rationale: 'The lookup can scan many records.',
  proposedChange: 'Add an index on the customer lookup column.',
  bottleneckType: 'database',
  bottleneckLabel: 'Database',
  strategy: 'indexing',
  componentId: 'c-api',
  component: 'Checkout API',
  estimatedGainPercent: 25,
  estimatedGain: '25% on latencyP95',
  evidence: ['customers table has no index'],
  createdAt: '2026-10-31T23:28:05Z',
};

describe('DiagnosisFindingCard', () => {
  let fixture: ComponentFixture<DiagnosisFindingCard>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [DiagnosisFindingCard],
    }).compileComponents();

    fixture = TestBed.createComponent(DiagnosisFindingCard);
    fixture.componentRef.setInput('finding', recommendation);
    fixture.detectChanges();
  });

  it('shows rank and estimate, and expands the evidence and proposed change', () => {
    const element = fixture.nativeElement as HTMLElement;
    const toggle = element.querySelector('.finding-toggle') as HTMLButtonElement;

    expect(element.querySelector('.finding-icon')?.textContent).toContain('1');
    expect(element.textContent).toContain('Database');
    expect(element.textContent).toContain('Est. 25% on latencyP95');
    expect(element.textContent).not.toContain('Proposed change');

    toggle.click();
    fixture.detectChanges();
    expect(element.textContent).toContain('customers table has no index');
    expect(element.textContent).toContain('Add an index on the customer lookup column.');

    toggle.click();
    fixture.detectChanges();
    expect(element.textContent).not.toContain('Proposed change');
  });

  it('says when a recommendation is model judgment with no supporting evidence', () => {
    fixture.componentRef.setInput('finding', { ...recommendation, evidence: [] });
    fixture.componentInstance.toggle();
    fixture.detectChanges();

    expect(fixture.nativeElement.textContent).toContain('Model judgment — no supporting finding');
  });
});
