import { ComponentFixture, TestBed } from '@angular/core/testing';

import { RepositoryDto } from '../../../../shared/data-access/project/project.types';
import { ComponentDraft, ComponentForm } from './component-form';

describe('ComponentForm', () => {
  let fixture: ComponentFixture<ComponentForm>;
  const repository: RepositoryDto = {
    id: '5d0f8e2a-3b1c-4f6e-9a7d-2c4b6e8f0a12',
    name: 'test',
    repositoryUrl: 'https://github.com/himson2006/test',
    provider: 'github',
    defaultBranch: 'main',
  };

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [ComponentForm],
    }).compileComponents();

    fixture = TestBed.createComponent(ComponentForm);
    fixture.detectChanges();
  });

  function page(): HTMLElement {
    return fixture.nativeElement as HTMLElement;
  }

  function optionTexts(selector: string): string[] {
    const select = page().querySelector(selector) as HTMLSelectElement;
    return Array.from(select.options).map((option) => option.textContent?.trim() ?? '');
  }

  it('shows validation errors when required fields are empty', () => {
    const form = page().querySelector('form') as HTMLFormElement;

    form.dispatchEvent(new Event('submit'));
    fixture.detectChanges();

    expect(page().textContent).toContain('Enter a component name');
    expect(page().textContent).toContain('Select a component type');
  });

  it('emits a trimmed component draft when the form is valid', () => {
    const component = fixture.componentInstance;
    const emitted: ComponentDraft[] = [];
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

  it('offers only the component types the Project Service stores', () => {
    expect(optionTexts('#component-type')).toEqual([
      'Select a component type',
      'Service',
      'Frontend',
      'Gateway',
      'Worker',
      'Database',
      'Other',
    ]);
    const select = page().querySelector('#component-type') as HTMLSelectElement;
    expect(Array.from(select.options).at(-1)?.value).toBe('OTHER');
  });

  it('lets the user pick one of the linked repositories', () => {
    fixture.componentRef.setInput('repositories', [repository]);
    fixture.detectChanges();
    expect(optionTexts('#component-repository')).toEqual([
      'No repository',
      'himson2006/test (github)',
    ]);

    const component = fixture.componentInstance;
    const emitted: ComponentDraft[] = [];
    component.submitted.subscribe((value) => emitted.push(value));
    component.form.setValue({
      name: 'Project Service',
      componentType: 'SERVICE',
      description: '',
      technology: '',
      sourcePath: 'backend/project-service',
      repositoryId: repository.id,
    });
    component.submit();

    expect(emitted[0].repositoryId).toBe(repository.id);
  });

  it('points to Integrations when no repository is linked', () => {
    expect(page().querySelector('#component-repository-hint')?.textContent).toContain(
      'Link a repository in Settings → Integrations',
    );
  });

  it('does not submit again while a save is in progress', () => {
    fixture.componentRef.setInput('saving', true);
    fixture.detectChanges();
    const component = fixture.componentInstance;
    const emitted: ComponentDraft[] = [];
    component.submitted.subscribe((value) => emitted.push(value));

    component.form.patchValue({ name: 'Project Service', componentType: 'SERVICE' });
    component.submit();

    const submit = page().querySelector('button[type="submit"]') as HTMLButtonElement;
    expect(submit.disabled).toBe(true);
    expect(submit.textContent?.trim()).toBe('Saving…');
    expect(emitted).toEqual([]);
  });
});
