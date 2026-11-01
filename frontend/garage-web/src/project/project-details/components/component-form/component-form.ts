import { Component, inject, input, output } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';

import {
  COMPONENT_TYPES,
  ComponentType,
} from '../../../../shared/data-access/project/project.types';

export interface ComponentDraft {
  name: string;
  componentType: ComponentType;
  description: string | null;
  technology: string | null;
  sourcePath: string | null;
  repositoryId: string | null;
}

@Component({
  selector: 'app-component-form',
  imports: [ReactiveFormsModule],
  templateUrl: './component-form.html',
  styleUrl: './component-form.scss',
})
export class ComponentForm {
  private readonly formBuilder = inject(FormBuilder);

  readonly submitted = output<ComponentDraft>();
  readonly cancelRequested = output<void>();
  readonly showCancel = input(false);
  readonly saving = input(false);
  readonly errorMessage = input<string | null>(null);
  readonly componentTypes = COMPONENT_TYPES;
  readonly componentTypeLabels: Record<ComponentType, string> = {
    APPLICATION: 'Application',
    MODULE: 'Module',
    SERVICE: 'Service',
    FRONTEND: 'Frontend',
    GATEWAY: 'Gateway',
    WORKER: 'Worker',
    DATABASE: 'Database',
    CACHE: 'Cache',
    QUEUE: 'Queue',
    EXTERNAL_SERVICE: 'External Service',
    FUNCTION: 'Function',
  };

  readonly form = this.formBuilder.nonNullable.group({
    name: ['', [Validators.required, Validators.pattern(/\S/), Validators.maxLength(80)]],
    componentType: this.formBuilder.nonNullable.control<ComponentType | ''>(
      '',
      Validators.required,
    ),
    description: [''],
    technology: [''],
    sourcePath: [''],
    repositoryId: [''],
  });

  submit(): void {
    if (this.saving() || this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }

    const value = this.form.getRawValue();
    if (!value.componentType) return;

    this.submitted.emit({
      name: value.name.trim(),
      componentType: value.componentType,
      description: this.optionalValue(value.description),
      technology: this.optionalValue(value.technology),
      sourcePath: this.optionalValue(value.sourcePath),
      repositoryId: this.optionalValue(value.repositoryId),
    });
  }

  private optionalValue(value: string): string | null {
    const trimmed = value.trim();
    return trimmed ? trimmed : null;
  }
}
