import { RouterLink } from '@angular/router';
import { Component, inject, input, output } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';

import {
  ArchitectureType,
  ProjectDraft,
} from '../../../../shared/data-access/project/project.types';

@Component({
  selector: 'app-project-form',
  imports: [ReactiveFormsModule, RouterLink],
  templateUrl: './project-form.html',
  styleUrl: './project-form.scss',
})
export class ProjectForm {
  private readonly formBuilder = inject(FormBuilder);

  readonly projectSubmitted = output<ProjectDraft>();
  readonly submitting = input(false);
  readonly projectForm = this.formBuilder.nonNullable.group({
    name: ['', [Validators.required, Validators.pattern(/\S/), Validators.maxLength(80)]],
    description: ['', [Validators.required, Validators.pattern(/\S/), Validators.maxLength(500)]],
    architectureType: this.formBuilder.nonNullable.control<ArchitectureType | ''>(
      '',
      Validators.required,
    ),
  });

  submit(): void {
    if (this.submitting()) return;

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
