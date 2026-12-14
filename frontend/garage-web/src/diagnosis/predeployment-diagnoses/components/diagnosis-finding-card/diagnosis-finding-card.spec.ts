import { ComponentFixture, TestBed } from '@angular/core/testing';

import { DashboardRecommendation } from '../../diagnosis-dashboard.types';
import { DiagnosisFindingCard } from './diagnosis-finding-card';

const recommendation: DashboardRecommendation = {
  id: 'run-1-1',
  rank: 1,
  title: 'Add an index for customer lookup',
  rationale:
    'The lookup can scan many records and repeatedly reads the same unindexed customer key, increasing database work as the table grows.',
  proposedChange: 'Add an index on the customer lookup column.',
  bottleneckType: 'database',
  bottleneckLabel: 'Database',
  strategy: 'indexing',
  componentId: 'c-api',
  component: 'Checkout API',
  estimatedGainPercent: 25,
  estimatedGain: '25% on latencyP95',
  evidence: ['customers table has no index', 'the query plan reports a full table scan'],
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

  it('shows rank, complete title and metadata while collapsed, then expands complete details', () => {
    const element = fixture.nativeElement as HTMLElement;
    const toggle = element.querySelector('.finding-toggle') as HTMLButtonElement;

    expect(element.querySelector('.finding-icon')?.textContent).toContain('1');
    expect(element.querySelector('.finding-title')?.textContent).toBe(recommendation.title);
    expect(element.textContent).toContain('Database');
    expect(element.textContent).toContain('indexing');
    expect(element.textContent).toContain('Checkout API');
    expect(element.textContent).toContain('Est. 25% on latencyP95');
    expect(element.querySelector('.finding-meta')?.lastElementChild?.textContent ?? '').toMatch(
      /\d{1,2}:\d{2}/,
    );
    expect(element.textContent).not.toContain(recommendation.rationale);
    expect(element.textContent).not.toContain(recommendation.componentId);
    expect(element.textContent).not.toContain('Proposed change');
    expect(element.textContent).not.toContain('customers table has no index');
    expect(toggle.getAttribute('aria-expanded')).toBe('false');

    toggle.click();
    fixture.detectChanges();
    expect(element.textContent).toContain(recommendation.rationale);
    expect(element.textContent).toContain('customers table has no index');
    expect(element.textContent).toContain('the query plan reports a full table scan');
    expect(element.textContent).toContain('Add an index on the customer lookup column.');
    expect(element.textContent).toContain(recommendation.componentId);
    expect(toggle.getAttribute('aria-expanded')).toBe('true');

    toggle.click();
    fixture.detectChanges();
    expect(element.textContent).not.toContain(recommendation.rationale);
    expect(element.textContent).not.toContain('Proposed change');
    expect(element.textContent).not.toContain('customers table has no index');
    expect(element.textContent).not.toContain('the query plan reports a full table scan');
    expect(element.textContent).not.toContain(recommendation.componentId);
    expect(toggle.getAttribute('aria-expanded')).toBe('false');
  });

  it('says when a recommendation is model judgment with no supporting evidence', () => {
    fixture.componentRef.setInput('finding', { ...recommendation, evidence: [] });
    fixture.detectChanges();
    expect(fixture.nativeElement.textContent).not.toContain(
      'Model judgment — no supporting finding',
    );

    fixture.componentInstance.toggle();
    fixture.detectChanges();

    expect(fixture.nativeElement.textContent).toContain('Model judgment — no supporting finding');
  });
});
