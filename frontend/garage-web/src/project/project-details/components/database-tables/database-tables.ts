import {
  Component,
  computed,
  ElementRef,
  effect,
  HostListener,
  input,
  output,
  signal,
  viewChild,
} from '@angular/core';

import {
  DatabaseTableDto,
  ProjectComponentDto,
} from '../../../../shared/data-access/project/project.types';
import { RequestStatus } from '../../../../shared/types/request-status';
import { DatabaseTableDraft, DatabaseTableForm } from '../database-table-form/database-table-form';

@Component({
  selector: 'app-database-tables',
  imports: [DatabaseTableForm],
  templateUrl: './database-tables.html',
  styleUrl: './database-tables.scss',
})
export class DatabaseTables {
  readonly tables = input.required<DatabaseTableDto[]>();
  readonly databaseComponents = input<ProjectComponentDto[]>([]);
  readonly saving = input(false);
  readonly saveError = input<string | null>(null);
  readonly saveStatus = input<RequestStatus>('idle');
  readonly tableAdded = output<DatabaseTableDraft>();

  readonly selectedSchema = signal('All');
  readonly addingTable = signal(false);
  private readonly tableDialog = viewChild<ElementRef<HTMLDialogElement>>('tableDialog');
  private previousSaving = false;

  readonly schemas = computed(() => [
    'All',
    ...new Set(
      this.tables()
        .map((table) => table.schemaName)
        .filter((schema): schema is string => schema !== null),
    ),
  ]);

  readonly filteredTables = computed(() => {
    const schema = this.selectedSchema();
    return schema === 'All'
      ? this.tables()
      : this.tables().filter((table) => table.schemaName === schema);
  });

  constructor() {
    effect(() => {
      const dialog = this.tableDialog()?.nativeElement;
      if (dialog && !dialog.open && typeof dialog.showModal === 'function') {
        dialog.showModal();
      }
    });

    effect(() => {
      const saving = this.saving();
      if (this.previousSaving && !saving && this.saveStatus() === 'success') {
        this.addingTable.set(false);
      }
      this.previousSaving = saving;
    });
  }

  selectSchema(schema: string): void {
    this.selectedSchema.set(schema);
  }

  showAddForm(): void {
    this.addingTable.set(true);
  }

  cancelAdd(): void {
    this.addingTable.set(false);
  }

  addTable(draft: DatabaseTableDraft): void {
    if (this.saving()) return;
    this.tableAdded.emit(draft);
  }

  @HostListener('document:keydown.escape')
  closeOnEscape(): void {
    if (this.addingTable() && !this.saving()) {
      this.cancelAdd();
    }
  }
}
