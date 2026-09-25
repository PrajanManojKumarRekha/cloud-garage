import { Component, inject, input, output } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';

import { ProjectDraft } from '../../../shared/project-types';

@Component({
  selector: 'app-project-form',
  imports: [ReactiveFormsModule],
  templateUrl: './project-form.html',
  styleUrl: './project-form.scss',
})
export class ProjectForm {
  private readonly formBuilder = inject(FormBuilder);

  readonly projectSubmitted = output<ProjectDraft>();
  readonly submitting = input(false);
  readonly projectForm = this.formBuilder.nonNullable.group({
    name: ['', [Validators.required, Validators.maxLength(80)]],
    description: ['', Validators.maxLength(500)],
    repositoryUrl: ['', [Validators.required, Validators.pattern(/^https?:\/\/.+/)]],
  });

  submit(): void {
    if (this.projectForm.invalid) {
      this.projectForm.markAllAsTouched();
      return;
    }

    this.projectSubmitted.emit(this.projectForm.getRawValue());
  }
}
