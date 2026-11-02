import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';

import { DashboardRecommendation } from '../../../../diagnosis/predeployment-diagnoses/diagnosis-dashboard.types';
import { LatestFindings } from './latest-findings';

const findings: DashboardRecommendation[] = [
  recommendation(1, 'Add an index for customer lookup', 'database', 'Database'),
  recommendation(2, 'Cache the price lookup', 'cpu', 'CPU'),
];

describe('LatestFindings', () => {
  let fixture: ComponentFixture<LatestFindings>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [LatestFindings],
      providers: [provideRouter([])],
    }).compileComponents();

    fixture = TestBed.createComponent(LatestFindings);
    fixture.componentRef.setInput('projectId', 'project-1');
    fixture.componentRef.setInput('findings', findings);
    fixture.detectChanges();
  });

  it('renders each recommendation with its rank, bottleneck, component, and estimate', () => {
    const element = fixture.nativeElement as HTMLElement;

    expect(element.querySelectorAll('.finding-row')).toHaveLength(2);
    expect(
      [...element.querySelectorAll('.rank-icon')].map((icon) => icon.textContent?.trim()),
    ).toEqual(['1', '2']);
    expect(element.textContent).toContain('Add an index for customer lookup');
    expect(element.textContent).toContain('The lookup can scan many records.');
    expect(element.textContent).toContain('Database');
    expect(element.textContent).toContain('Checkout API');
    expect(element.textContent).toContain('Est. 25% on latencyP95');
    expect(element.querySelector('time')).not.toBeNull();
  });

  it('links View all to the Predeployment page', () => {
    expect(fixture.nativeElement.querySelector('.view-all')?.getAttribute('href')).toBe(
      '/projects/project-1/diagnoses',
    );
  });

  it('shows an empty state when no diagnosis has completed', () => {
    fixture.componentRef.setInput('findings', []);
    fixture.detectChanges();

    expect(fixture.nativeElement.textContent).toContain('No findings yet.');
  });

  it('shows loading and error states', () => {
    fixture.componentRef.setInput('status', 'loading');
    fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain('Loading findings…');

    fixture.componentRef.setInput('status', 'error');
    fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain('Latest findings couldn’t be loaded.');
  });

  it('formats valid ISO timestamps as relative dates', () => {
    const now = new Date('2026-10-20T12:00:00Z');
    const component = fixture.componentInstance;

    expect(component.relativeTime('2026-10-20T08:00:00Z', now)).toBe('today');
    expect(component.relativeTime('2026-10-19T08:00:00Z', now)).toBe('1 day ago');
    expect(component.relativeTime('2026-10-17T08:00:00Z', now)).toBe('3 days ago');
  });

  it('handles invalid timestamps without throwing', () => {
    expect(fixture.componentInstance.relativeTime('not-a-date')).toBe('Unknown date');
  });
});

function recommendation(
  rank: number,
  title: string,
  bottleneckType: string,
  bottleneckLabel: string,
): DashboardRecommendation {
  return {
    id: `run-1-${rank}`,
    rank,
    title,
    rationale: 'The lookup can scan many records.',
    proposedChange: 'Add an index on the customer lookup column.',
    bottleneckType,
    bottleneckLabel,
    strategy: 'indexing',
    componentId: 'c-api',
    component: 'Checkout API',
    estimatedGainPercent: 25,
    estimatedGain: '25% on latencyP95',
    evidence: [],
    createdAt: '2026-10-19T14:05:00Z',
  };
}
