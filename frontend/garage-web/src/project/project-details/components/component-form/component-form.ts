import { Component, inject, input, output } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';

import { RepositoryDto } from '../../../../shared/data-access/project/project.types';
import { repositoryFullName } from '../../../../shared/data-access/project/repository-name';

// Only the types the Project Service stores; its database rejects any other value.
export const SAVED_COMPONENT_TYPES = [
  'SERVICE',
  'FRONTEND',
  'GATEWAY',
  'WORKER',
  'DATABASE',
  'OTHER',
] as const;

export type SavedComponentType = (typeof SAVED_COMPONENT_TYPES)[number];

export interface ComponentDraft {
  name: string;
  componentType: SavedComponentType;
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
  readonly repositories = input<RepositoryDto[]>([]);
  readonly saving = input(false);
  readonly errorMessage = input<string | null>(null);
  readonly componentTypes = SAVED_COMPONENT_TYPES;
  readonly componentTypeLabels: Record<SavedComponentType, string> = {
    SERVICE: 'Service',
    FRONTEND: 'Frontend',
    GATEWAY: 'Gateway',
    WORKER: 'Worker',
    DATABASE: 'Database',
    OTHER: 'Other',
  };
  protected readonly repositoryName = repositoryFullName;

  readonly form = this.formBuilder.nonNullable.group({
    name: ['', [Validators.required, Validators.pattern(/\S/), Validators.maxLength(80)]],
    componentType: this.formBuilder.nonNullable.control<SavedComponentType | ''>(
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
