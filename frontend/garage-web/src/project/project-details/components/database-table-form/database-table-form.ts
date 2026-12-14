import { Component, inject, input, output } from '@angular/core';
import { FormArray, FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';

import {
  DatabaseColumnDto,
  DatabaseForeignKeyDto,
  ProjectComponentDto,
} from '../../../../shared/data-access/project/project.types';

export interface DatabaseTableDraft {
  databaseComponentId: string;
  tableName: string;
  schemaName: string | null;
  description: string | null;
  columns?: DatabaseColumnDto[];
  foreignKeys?: DatabaseForeignKeyDto[];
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
    columns: this.formBuilder.array([this.createColumn()]),
    foreignKeys: this.formBuilder.array<ReturnType<DatabaseTableForm['createForeignKey']>>([]),
  });

  get columns(): FormArray {
    return this.form.controls.columns;
  }

  get foreignKeys(): FormArray {
    return this.form.controls.foreignKeys;
  }

  addColumn(): void {
    this.columns.push(this.createColumn());
  }

  removeColumn(index: number): void {
    if (this.columns.length > 1) this.columns.removeAt(index);
  }

  addForeignKey(): void {
    this.foreignKeys.push(this.createForeignKey());
  }

  removeForeignKey(index: number): void {
    this.foreignKeys.removeAt(index);
  }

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
      columns: value.columns.map((column) => ({
        name: column.name.trim(),
        dataType: column.dataType.trim(),
        nullable: column.nullable,
        primaryKey: column.primaryKey,
      })),
      foreignKeys: value.foreignKeys.map((foreignKey) => ({
        name: this.optionalValue(foreignKey.name),
        columns: [foreignKey.column.trim()],
        referencedSchema: this.optionalValue(foreignKey.referencedSchema),
        referencedTable: foreignKey.referencedTable.trim(),
        referencedColumns: [foreignKey.referencedColumn.trim()],
      })),
    });
  }

  private createColumn() {
    return this.formBuilder.nonNullable.group({
      name: ['', [Validators.required, Validators.pattern(/\S/), Validators.maxLength(255)]],
      dataType: ['', [Validators.required, Validators.pattern(/\S/), Validators.maxLength(255)]],
      nullable: [true],
      primaryKey: [false],
    });
  }

  private createForeignKey() {
    return this.formBuilder.nonNullable.group({
      name: [''],
      column: ['', [Validators.required, Validators.pattern(/\S/)]],
      referencedSchema: [''],
      referencedTable: ['', [Validators.required, Validators.pattern(/\S/)]],
      referencedColumn: ['', [Validators.required, Validators.pattern(/\S/)]],
    });
  }

  private optionalValue(value: string): string | null {
    const trimmed = value.trim();
    return trimmed ? trimmed : null;
  }
}
