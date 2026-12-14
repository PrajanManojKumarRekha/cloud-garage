import { ComponentFixture, TestBed } from '@angular/core/testing';

import { DiagnosisLatestSummary } from './diagnosis-latest-summary';

describe('DiagnosisLatestSummary', () => {
  let fixture: ComponentFixture<DiagnosisLatestSummary>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [DiagnosisLatestSummary],
    }).compileComponents();

    fixture = TestBed.createComponent(DiagnosisLatestSummary);
    fixture.componentRef.setInput('run', {
      id: 'run-1',
      goal: 'Make checkout faster',
      status: 'COMPLETED',
      startedAt: '2026-10-31T23:27:00Z',
      completedAt: '2026-10-31T23:28:05Z',
      duration: '1m 05s',
      recommendationCount: 5,
      topBottleneck: 'CPU',
    });
    fixture.detectChanges();
  });

  it('renders the goal, recommendation count, duration, and top bottleneck', () => {
    const text = fixture.nativeElement.textContent;

    expect(text).toContain('Make checkout faster');
    expect(text).toContain('5');
    expect(text).toContain('1m 05s');
    expect(text).toContain('CPU');
  });
});
