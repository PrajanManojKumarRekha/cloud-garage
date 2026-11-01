import { ComponentFixture, TestBed } from '@angular/core/testing';

import { DiagnosisBottleneckFilters } from './diagnosis-bottleneck-filters';

describe('DiagnosisBottleneckFilters', () => {
  let fixture: ComponentFixture<DiagnosisBottleneckFilters>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [DiagnosisBottleneckFilters],
    }).compileComponents();

    fixture = TestBed.createComponent(DiagnosisBottleneckFilters);
    fixture.componentRef.setInput('bottlenecks', [
      { type: 'cpu', label: 'CPU', count: 2 },
      { type: 'database', label: 'Database', count: 1 },
    ]);
    fixture.componentRef.setInput('total', 3);
    fixture.componentRef.setInput('selected', '');
    fixture.detectChanges();
  });

  it('renders an All chip and one chip per bottleneck type, and emits the chosen type', () => {
    const selected: string[] = [];
    fixture.componentInstance.selectedChange.subscribe((type) => selected.push(type));
    const text = fixture.nativeElement.textContent;

    expect(text).toContain('All3');
    expect(text).toContain('CPU2');
    expect(text).toContain('Database1');

    (fixture.nativeElement.querySelectorAll('button')[1] as HTMLButtonElement).click();
    expect(selected).toEqual(['cpu']);
  });
});
