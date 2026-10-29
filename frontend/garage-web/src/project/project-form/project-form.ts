import { RouterLink } from '@angular/router';
import { Component, computed, effect, inject, input, output } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';

import { ArchitectureType, ProjectDraft } from '../../shared/data-access/project/project.types';

@Component({
  selector: 'app-project-form',
  imports: [ReactiveFormsModule, RouterLink],
  templateUrl: './project-form.html',
  styleUrl: './project-form.scss',
  host: { '[class.settings]': "variant() === 'settings'" },
})
export class ProjectForm {
  private readonly formBuilder = inject(FormBuilder);

  readonly projectSubmitted = output<ProjectDraft>();
  readonly submitting = input(false);
  readonly initialValues = input<ProjectDraft | null>(null);
  readonly submitLabel = input('Create project');
  readonly submittingLabel = input('Creating project…');
  readonly cancelLink = input('/projects');
  readonly showCancel = input(true);
  readonly variant = input<'default' | 'settings'>('default');
  readonly projectForm = this.formBuilder.nonNullable.group({
    name: ['', [Validators.required, Validators.pattern(/\S/), Validators.maxLength(80)]],
    description: ['', [Validators.required, Validators.pattern(/\S/), Validators.maxLength(500)]],
    architectureType: this.formBuilder.nonNullable.control<ArchitectureType | ''>(
      '',
      Validators.required,
    ),
  });

  constructor() {
    effect(() => {
      const initialValues = this.initialValues();
      if (initialValues) this.projectForm.setValue(initialValues);
    });
  }

  private readonly currentValue = toSignal(this.projectForm.valueChanges, {
    initialValue: this.projectForm.getRawValue(),
  });

  // Compares trimmed current values with the saved baseline, so reverting an edit is clean again.
  readonly unchanged = computed(() => {
    const initial = this.initialValues();
    const value = this.currentValue();
    return (
      !!initial &&
      value.name?.trim() === initial.name.trim() &&
      value.description?.trim() === initial.description.trim() &&
      value.architectureType === initial.architectureType
    );
  });

  readonly saveDisabled = computed(
    () => this.submitting() || (this.variant() === 'settings' && this.unchanged()),
  );

  submit(): void {
    if (this.saveDisabled()) return;

    if (this.projectForm.invalid) {
      this.projectForm.markAllAsTouched();
      return;
    }

    const { name, description, architectureType } = this.projectForm.getRawValue();
    if (!architectureType) return;

    this.projectSubmitted.emit({
      name: name.trim(),
      description: description.trim(),
      architectureType,
    });
  }
}
