import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';

import { DiagnosisRecentRuns } from './diagnosis-recent-runs';

describe('DiagnosisRecentRuns', () => {
  let fixture: ComponentFixture<DiagnosisRecentRuns>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [DiagnosisRecentRuns],
      providers: [provideRouter([])],
    }).compileComponents();

    fixture = TestBed.createComponent(DiagnosisRecentRuns);
    fixture.componentRef.setInput('projectId', 'project-1');
    fixture.componentRef.setInput('runs', [
      {
        id: 'run-2',
        goal: 'Make checkout faster',
        status: 'RUNNING',
        createdAt: '2026-10-31T23:30:00Z',
        recommendationCount: null,
        duration: null,
      },
      {
        id: 'run-1',
        goal: 'Make checkout faster',
        status: 'COMPLETED',
        createdAt: '2026-10-31T23:27:00Z',
        recommendationCount: 5,
        duration: '1m 05s',
      },
    ]);
    fixture.detectChanges();
  });

  it('links each run to its results and View all to History', () => {
    const element = fixture.nativeElement as HTMLElement;

    expect(element.textContent).toContain('In progress');
    expect(element.textContent).toContain('Complete');
    expect(element.textContent).toContain('5 recommendations');
    expect(element.textContent).toContain('1m 05s');
    expect([...element.querySelectorAll('a')].map((link) => link.getAttribute('href'))).toEqual([
      '/projects/project-1/diagnoses/history',
      '/projects/project-1/diagnoses?diagnosis=run-2',
      '/projects/project-1/diagnoses?diagnosis=run-1',
    ]);
  });

  it('says so when the project has no runs yet', () => {
    fixture.componentRef.setInput('runs', []);
    fixture.detectChanges();

    expect(fixture.nativeElement.textContent).toContain('No diagnoses have been run yet.');
  });
});
