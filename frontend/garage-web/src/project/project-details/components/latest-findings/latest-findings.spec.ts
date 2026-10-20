import { ComponentFixture, TestBed } from '@angular/core/testing';

import { LatestFindingSummary } from '../../project-details.types';
import { LatestFindings } from './latest-findings';

const findings: LatestFindingSummary[] = [
  {
    id: 'high',
    title: 'N+1 queries in predictions',
    description: 'Multiple database queries detected while loading prediction data.',
    severity: 'HIGH',
    category: 'Performance',
    confidence: 92,
    createdAt: '2026-10-19T14:05:00Z',
  },
  {
    id: 'medium',
    title: 'Inefficient database index',
    description: 'A frequently filtered database column may be missing an index.',
    severity: 'MEDIUM',
    category: 'Database',
    confidence: 78,
    createdAt: '2026-10-18T09:30:00Z',
  },
  {
    id: 'low',
    title: 'Large bundle size',
    description: 'Frontend bundle size is above the recommended threshold.',
    severity: 'LOW',
    category: 'Frontend',
    confidence: 65,
    createdAt: '2026-10-16T16:45:00Z',
  },
];

describe('LatestFindings', () => {
  let fixture: ComponentFixture<LatestFindings>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [LatestFindings],
    }).compileComponents();

    fixture = TestBed.createComponent(LatestFindings);
    fixture.componentRef.setInput('findings', findings);
    fixture.detectChanges();
  });

  it('shows an empty state when no findings are available', () => {
    fixture.componentRef.setInput('findings', []);
    fixture.detectChanges();

    expect(fixture.nativeElement.textContent).toContain('No findings available yet.');
  });

  it('renders titles, descriptions, severity, category, confidence, and timestamps', () => {
    const text = fixture.nativeElement.textContent;

    expect(text).toContain('N+1 queries in predictions');
    expect(text).toContain('Multiple database queries detected while loading prediction data.');
    expect(text).toContain('High');
    expect(text).toContain('Performance');
    expect(text).toContain('92% confidence');
    expect(text).toContain('days ago');
    expect(fixture.nativeElement.querySelector('time')).not.toBeNull();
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

  it('renders all supported severities and multiple rows', () => {
    const rows = fixture.nativeElement.querySelectorAll('.finding-row');
    const badges = Array.from(
      fixture.nativeElement.querySelectorAll('.severity-badge'),
    ) as HTMLElement[];

    expect(rows).toHaveLength(3);
    expect(badges.map((badge) => badge.textContent?.trim())).toEqual([
      'High',
      'Medium',
      'Low',
    ]);
  });
});
