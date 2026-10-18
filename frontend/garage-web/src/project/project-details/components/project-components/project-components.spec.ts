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

  it('shows the component form when Add component is clicked', () => {
    fixture.componentRef.setInput('components', []);
    fixture.detectChanges();

    const addButton = fixture.nativeElement.querySelector(
      'button',
    ) as HTMLButtonElement;

    addButton.click();
    fixture.detectChanges();

    expect(
      fixture.nativeElement.querySelector('app-component-form'),
    ).not.toBeNull();
  });

  it('hides the component form when Cancel is clicked', () => {
    fixture.componentRef.setInput('components', []);
    fixture.detectChanges();

    const addButton = fixture.nativeElement.querySelector(
      'button',
    ) as HTMLButtonElement;

    addButton.click();
    fixture.detectChanges();

    const buttons = Array.from(
      fixture.nativeElement.querySelectorAll('button'),
    ) as HTMLButtonElement[];

    const cancelButton = buttons.find((button) =>
      button.textContent?.includes('Cancel'),
    )!;

    cancelButton.click();
    fixture.detectChanges();

    expect(
      fixture.nativeElement.querySelector('app-component-form'),
    ).toBeNull();
  });

  it('emits a component draft and closes the form after a valid submission', () => {
    fixture.componentRef.setInput('components', []);
    fixture.detectChanges();

    const component = fixture.componentInstance;
    const emitted: unknown[] = [];

    component.componentAdded.subscribe((value) => emitted.push(value));

    component.showAddForm();
    fixture.detectChanges();

    const draft = {
      name: 'Project Service',
      componentType: 'SERVICE' as const,
      description: 'Stores project metadata.',
      technology: 'Spring Boot',
      sourcePath: 'backend/project-service',
      repositoryId: null,
    };

    component.addComponent(draft);
    fixture.detectChanges();

    expect(emitted).toEqual([draft]);
    expect(
      fixture.nativeElement.querySelector('app-component-form'),
    ).toBeNull();
  });
});