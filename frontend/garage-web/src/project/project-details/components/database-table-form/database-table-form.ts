import { Component, inject, input, output } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';

import { ProjectComponentDto } from '../../../../shared/data-access/project/project.types';

export interface DatabaseTableDraft {
  databaseComponentId: string;
  tableName: string;
  schemaName: string | null;
  description: string | null;
}

@Component({
  selector: 'app-database-table-form',
  imports: [ReactiveFormsModule],
  templateUrl: './database-table-form.html',
  styleUrl: './database-table-form.scss',
})
export class DatabaseTableForm {
  private readonly formBuilder = inject(FormBuilder);

  readonly databaseComponents = input.required<ProjectComponentDto[]>();
  readonly showCancel = input(false);
  readonly saving = input(false);
  readonly errorMessage = input<string | null>(null);
  readonly submitted = output<DatabaseTableDraft>();
  readonly cancelRequested = output<void>();

  readonly form = this.formBuilder.nonNullable.group({
    databaseComponentId: ['', Validators.required],
    tableName: ['', [Validators.required, Validators.pattern(/\S/), Validators.maxLength(255)]],
    schemaName: [''],
    description: [''],
  });

  submit(): void {
    if (this.saving() || this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }

    const value = this.form.getRawValue();
    this.submitted.emit({
      databaseComponentId: value.databaseComponentId,
      tableName: value.tableName.trim(),
      schemaName: this.optionalValue(value.schemaName),
      description: this.optionalValue(value.description),
    });
  }

  private optionalValue(value: string): string | null {
    const trimmed = value.trim();
    return trimmed ? trimmed : null;
  }
}
