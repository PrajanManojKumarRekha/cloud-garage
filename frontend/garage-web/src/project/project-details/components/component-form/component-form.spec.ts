import { ComponentFixture, TestBed } from '@angular/core/testing';

import { ComponentForm } from './component-form';

describe('ComponentForm', () => {
  let fixture: ComponentFixture<ComponentForm>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [ComponentForm],
    }).compileComponents();

    fixture = TestBed.createComponent(ComponentForm);
    fixture.detectChanges();
  });

  it('shows validation errors when required fields are empty', () => {
    const form = fixture.nativeElement.querySelector('form') as HTMLFormElement;

    form.dispatchEvent(new Event('submit'));
    fixture.detectChanges();

    const text = fixture.nativeElement.textContent;

    expect(text).toContain('Enter a component name');
    expect(text).toContain('Select a component type');
  });

  it('emits a trimmed component draft when the form is valid', () => {
    const component = fixture.componentInstance;
    const emitted: unknown[] = [];

    component.submitted.subscribe((value) => emitted.push(value));

    component.form.setValue({
      name: '  Project Service  ',
      componentType: 'SERVICE',
      description: '  Stores project metadata.  ',
      technology: '  Spring Boot  ',
      sourcePath: '  backend/project-service  ',
      repositoryId: '',
    });

    component.submit();

    expect(emitted).toEqual([
      {
        name: 'Project Service',
        componentType: 'SERVICE',
        description: 'Stores project metadata.',
        technology: 'Spring Boot',
        sourcePath: 'backend/project-service',
        repositoryId: null,
      },
    ]);
  });

  it('renders readable component type labels while preserving enum values', () => {
    const select = fixture.nativeElement.querySelector('#component-type') as HTMLSelectElement;
    const options = Array.from(select.options);

    expect(options.map((option) => option.textContent?.trim())).toEqual([
      'Select a component type',
      'Application',
      'Module',
      'Service',
      'Frontend',
      'Gateway',
      'Worker',
      'Database',
      'Cache',
      'Queue',
      'External Service',
      'Function',
    ]);
    expect(options.find((option) => option.textContent?.trim() === 'External Service')?.value).toBe(
      'EXTERNAL_SERVICE',
    );
  });
});
