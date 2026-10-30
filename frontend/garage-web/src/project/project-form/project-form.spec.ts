import { provideRouter } from '@angular/router';
import { TestBed } from '@angular/core/testing';
import { ProjectForm } from './project-form';

describe('ProjectForm', () => {
  function setup() {
    TestBed.configureTestingModule({ providers: [provideRouter([])] });
    const fixture = TestBed.createComponent(ProjectForm);
    const form = fixture.componentInstance;
    const emit = vi.spyOn(form.projectSubmitted, 'emit');
    return { fixture, form, emit };
  }
  it('reveals required errors without submitting an empty form', () => {
    const { fixture, form, emit } = setup();
    form.submit();
    fixture.detectChanges();
    expect(emit).not.toHaveBeenCalled();
    expect(fixture.nativeElement.querySelectorAll('.error').length).toBe(3);
  });
  it('rejects whitespace-only and oversized text', () => {
    const { form, emit } = setup();
    for (const [name, description] of [
      ['   ', 'Description'],
      ['Name', '   '],
      ['a'.repeat(81), 'Description'],
      ['Name', 'a'.repeat(501)],
    ]) {
      form.projectForm.setValue({ name, description, architectureType: 'monolith' });
      form.submit();
    }
    expect(emit).not.toHaveBeenCalled();
  });
  it('emits trimmed fields and accepts unknown architecture', () => {
    const { form, emit } = setup();
    form.projectForm.setValue({
      name: '  Garage  ',
      description: '  Cloud diagnostics  ',
      architectureType: 'unknown',
    });
    form.submit();
    expect(emit).toHaveBeenCalledWith({
      name: 'Garage',
      description: 'Cloud diagnostics',
      architectureType: 'unknown',
    });
  });
  it('prefills edit values without changing validation or emitted trimming', () => {
    const { fixture, form, emit } = setup();
    fixture.componentRef.setInput('initialValues', {
      name: 'Existing project',
      description: 'Existing description',
      architectureType: 'hybrid',
    });
    fixture.detectChanges();

    expect(form.projectForm.getRawValue()).toEqual({
      name: 'Existing project',
      description: 'Existing description',
      architectureType: 'hybrid',
    });

    form.projectForm.controls.name.setValue('  Updated project  ');
    form.submit();

    expect(emit).toHaveBeenCalledWith({
      name: 'Updated project',
      description: 'Existing description',
      architectureType: 'hybrid',
    });
  });
  it('shows field help only in the settings variant', () => {
    const { fixture } = setup();
    fixture.detectChanges();
    const element = fixture.nativeElement as HTMLElement;
    expect(element.querySelectorAll('.help').length).toBe(0);

    fixture.componentRef.setInput('variant', 'settings');
    fixture.detectChanges();
    expect(element.classList.contains('settings')).toBe(true);
    expect(element.querySelectorAll('.help').length).toBe(3);
  });
  it('hides Cancel in settings and keeps it in the default variant', () => {
    const { fixture } = setup();
    fixture.detectChanges();
    const element = fixture.nativeElement as HTMLElement;
    expect(element.querySelector('.cancel')).not.toBeNull();

    fixture.componentRef.setInput('variant', 'settings');
    fixture.detectChanges();
    expect(element.querySelector('.cancel')).toBeNull();
  });
  it('tracks dirty state against the saved values in settings', () => {
    const { fixture, form } = setup();
    const saved = {
      name: 'Existing project',
      description: 'Existing description',
      architectureType: 'hybrid' as const,
    };
    fixture.componentRef.setInput('variant', 'settings');
    fixture.componentRef.setInput('initialValues', saved);
    fixture.detectChanges();
    const button = (fixture.nativeElement as HTMLElement).querySelector<HTMLButtonElement>(
      'button[type="submit"]',
    )!;
    expect(button.disabled).toBe(true);

    form.projectForm.controls.name.setValue('Changed');
    fixture.detectChanges();
    expect(button.disabled).toBe(false);

    form.projectForm.controls.name.setValue('Existing project');
    fixture.detectChanges();
    expect(button.disabled).toBe(true);

    form.projectForm.controls.description.setValue('Newer description');
    fixture.detectChanges();
    expect(button.disabled).toBe(false);

    const updated = { ...saved, description: 'Newer description' };
    fixture.componentRef.setInput('initialValues', updated);
    fixture.detectChanges();
    expect(form.projectForm.getRawValue()).toEqual(updated);
    expect(button.disabled).toBe(true);
  });
  it('keeps Save disabled while saving in settings', () => {
    const { fixture, form } = setup();
    fixture.componentRef.setInput('variant', 'settings');
    fixture.componentRef.setInput('initialValues', {
      name: 'A',
      description: 'B',
      architectureType: 'hybrid',
    });
    fixture.detectChanges();
    form.projectForm.controls.name.setValue('Changed');
    fixture.componentRef.setInput('submitting', true);
    fixture.componentRef.setInput('submittingLabel', 'Saving…');
    fixture.detectChanges();
    const button = (fixture.nativeElement as HTMLElement).querySelector<HTMLButtonElement>(
      'button[type="submit"]',
    )!;
    expect(button.disabled).toBe(true);
    expect(button.textContent).toContain('Saving…');
  });
  it('accepts text at the maximum allowed lengths', () => {
    const { form, emit } = setup();

    const name = 'a'.repeat(80);
    const description = 'b'.repeat(500);

    form.projectForm.setValue({
      name,
      description,
      architectureType: 'monolith',
    });

    form.submit();

    expect(emit).toHaveBeenCalledWith({
      name,
      description,
      architectureType: 'monolith',
    });
  });
  it('requires an architecture type before submitting', () => {
    const { form, emit } = setup();

    form.projectForm.setValue({
      name: 'Garage',
      description: 'Cloud diagnostics',
      architectureType: '',
    });

    form.submit();

    expect(form.projectForm.controls.architectureType.hasError('required')).toBe(true);
    expect(emit).not.toHaveBeenCalled();
  });
  it('prevents submission while a request is in progress', () => {
    const { fixture, form, emit } = setup();
    form.projectForm.setValue({
      name: 'Garage',
      description: 'Cloud diagnostics',
      architectureType: 'microservices',
    });
    fixture.componentRef.setInput('submitting', true);
    form.submit();
    expect(emit).not.toHaveBeenCalled();
  });
  it('locks the fields and marks the form busy while submitting', () => {
    const { fixture } = setup();
    fixture.componentRef.setInput('submitting', true);
    fixture.detectChanges();
    const element = fixture.nativeElement as HTMLElement;

    expect(element.querySelector<HTMLFieldSetElement>('fieldset')?.disabled).toBe(true);
    expect(element.querySelector('#project-name')?.matches(':disabled')).toBe(true);
    expect(element.querySelector('form')?.getAttribute('aria-busy')).toBe('true');
  });
});
