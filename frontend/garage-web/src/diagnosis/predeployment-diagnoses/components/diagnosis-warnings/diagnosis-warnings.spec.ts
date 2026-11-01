import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';

import { DiagnosisWarnings } from './diagnosis-warnings';

describe('DiagnosisWarnings', () => {
  const projectId = '0f070293-4040-4d38-8730-8085e49226a1';
  let fixture: ComponentFixture<DiagnosisWarnings>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [DiagnosisWarnings],
      providers: [provideRouter([])],
    }).compileComponents();

    fixture = TestBed.createComponent(DiagnosisWarnings);
    fixture.componentRef.setInput('projectId', projectId);
  });

  it('lists each warning and links to the project integrations', () => {
    fixture.componentRef.setInput('warnings', [
      'Repository "app" needs reconnecting, so its files were not read.',
      'Only the project setup files of "web" were read.',
    ]);
    fixture.detectChanges();
    const element = fixture.nativeElement as HTMLElement;

    expect(Array.from(element.querySelectorAll('li')).map((item) => item.textContent)).toEqual([
      'Repository "app" needs reconnecting, so its files were not read.',
      'Only the project setup files of "web" were read.',
    ]);
    expect(element.querySelector('a')?.getAttribute('href')).toBe(
      `/projects/${projectId}/settings/integrations`,
    );
  });

  it('renders nothing when every file was read', () => {
    fixture.componentRef.setInput('warnings', []);
    fixture.detectChanges();

    expect((fixture.nativeElement as HTMLElement).querySelector('section')).toBeNull();
  });
});
