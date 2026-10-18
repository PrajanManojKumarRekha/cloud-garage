import { ComponentFixture, TestBed } from '@angular/core/testing';

import { ProjectComponents } from './project-components';

describe('ProjectComponents', () => {
  let fixture: ComponentFixture<ProjectComponents>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [ProjectComponents],
    }).compileComponents();

    fixture = TestBed.createComponent(ProjectComponents);
  });

  it('shows an empty state when no components are configured', () => {
    fixture.componentRef.setInput('components', []);
    fixture.detectChanges();

    expect(fixture.nativeElement.textContent).toContain(
      'No components have been configured yet.',
    );
  });

  it('renders configured project components', () => {
    fixture.componentRef.setInput('components', [
      {
        id: 'component-1',
        repositoryId: null,
        name: 'Project Service',
        componentType: 'SERVICE',
        description: 'Stores project metadata.',
        technology: 'Spring Boot',
        sourcePath: 'backend/project-service',
      },
    ]);
    fixture.detectChanges();

    const text = fixture.nativeElement.textContent;

    expect(text).toContain('Project Service');
    expect(text).toContain('SERVICE');
    expect(text).toContain('Spring Boot');
    expect(text).toContain('backend/project-service');
  });
});