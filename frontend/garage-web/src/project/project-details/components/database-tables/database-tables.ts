import { computed, Component, input, signal } from '@angular/core';

import { DatabaseTableDto } from '../../../../shared/data-access/project/project.types';

@Component({
  selector: 'app-database-tables',
  templateUrl: './database-tables.html',
  styleUrl: './database-tables.scss',
})
export class DatabaseTables {
  readonly tables = input.required<DatabaseTableDto[]>();
  readonly selectedSchema = signal('All');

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

  selectSchema(schema: string): void {
    this.selectedSchema.set(schema);
  }
}
