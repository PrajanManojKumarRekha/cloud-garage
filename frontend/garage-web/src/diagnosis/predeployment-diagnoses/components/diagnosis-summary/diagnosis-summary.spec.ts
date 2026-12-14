import { ComponentFixture, TestBed } from '@angular/core/testing';

import { DiagnosisSummary } from './diagnosis-summary';

describe('DiagnosisSummary', () => {
  let fixture: ComponentFixture<DiagnosisSummary>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [DiagnosisSummary],
    }).compileComponents();

    fixture = TestBed.createComponent(DiagnosisSummary);
    fixture.componentRef.setInput('summary', {
      latestRun: {
        id: 'run-1',
        goal: 'Make checkout faster',
        status: 'COMPLETED',
        startedAt: '2026-10-31T23:27:00Z',
        completedAt: '2026-10-31T23:28:05Z',
        duration: '1m 05s',
        recommendationCount: 5,
        topBottleneck: 'CPU',
      },
      bottlenecks: [
        { type: 'cpu', label: 'CPU', count: 3 },
        { type: 'database', label: 'Database', count: 2 },
      ],
      totalRecommendations: 5,
      componentCount: 1,
    });
    fixture.detectChanges();
  });

  it('renders the recommendation total and the count per bottleneck type', () => {
    const text = fixture.nativeElement.textContent;

    expect(text).toContain('Project health snapshot');
    expect(text).toContain('5');
    expect(text).toContain('1 component');
    expect(text).toContain('3 CPU');
    expect(text).toContain('2 Database');
  });
});
