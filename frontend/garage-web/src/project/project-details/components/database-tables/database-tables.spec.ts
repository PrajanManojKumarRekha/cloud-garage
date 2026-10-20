import { ComponentFixture, TestBed } from '@angular/core/testing';

import { DatabaseTableDto } from '../../../../shared/data-access/project/project.types';
import { DatabaseTables } from './database-tables';

const tables: DatabaseTableDto[] = [
  {
    id: 'users',
    databaseComponentId: 'database',
    tableName: 'users',
    schemaName: 'public',
    description: null,
    columns: [
      {
        name: 'id',
        dataType: 'uuid',
        nullable: false,
        primaryKey: true,
      },
      {
        name: 'email',
        dataType: 'text',
        nullable: false,
        primaryKey: false,
      },
    ],
    foreignKeys: [],
    indexes: [],
    createdAt: '',
    updatedAt: '',
  },
  {
    id: 'audit-log',
    databaseComponentId: 'database',
    tableName: 'audit_log',
    schemaName: 'audit',
    description: null,
    columns: [],
    foreignKeys: [],
    indexes: [],
    createdAt: '',
    updatedAt: '',
  },
  {
    id: 'events',
    databaseComponentId: 'database',
    tableName: 'events',
    schemaName: null,
    description: null,
    columns: [],
    foreignKeys: [],
    indexes: [],
    createdAt: '',
    updatedAt: '',
  },
];

describe('DatabaseTables', () => {
  let fixture: ComponentFixture<DatabaseTables>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [DatabaseTables],
    }).compileComponents();

    fixture = TestBed.createComponent(DatabaseTables);
    fixture.componentRef.setInput('tables', tables);
    fixture.detectChanges();
  });

  it('shows the empty state when no tables are configured', () => {
    fixture.componentRef.setInput('tables', []);
    fixture.detectChanges();

    expect(fixture.nativeElement.textContent).toContain('No database tables available yet.');
  });

  it('renders table names, column counts, and available schemas', () => {
    const text = fixture.nativeElement.textContent;

    expect(text).toContain('users');
    expect(text).toContain('2 columns');
    expect(text).toContain('public');
    expect(text).toContain('audit_log');
    expect(text).toContain('events');
  });

  it('filters tables by schema and switches back to all tables', () => {
    const buttons = Array.from(
      fixture.nativeElement.querySelectorAll('.filter'),
    ) as HTMLButtonElement[];

    buttons.find((button) => button.textContent?.includes('audit'))!.click();
    fixture.detectChanges();

    expect(fixture.nativeElement.textContent).toContain('audit_log');
    expect(fixture.nativeElement.textContent).not.toContain('users');
    expect(fixture.nativeElement.textContent).not.toContain('events');

    buttons.find((button) => button.textContent?.includes('All'))!.click();
    fixture.detectChanges();

    expect(fixture.nativeElement.textContent).toContain('users');
    expect(fixture.nativeElement.textContent).toContain('events');
  });

  it('does not render a schema badge for a table without a schema', () => {
    const rows = Array.from(
      fixture.nativeElement.querySelectorAll('.table-row'),
    ) as HTMLElement[];
    const eventsRow = Array.from(rows).find((row) =>
      row.textContent?.includes('events'),
    )!;

    expect(eventsRow.querySelector('.schema-badge')).toBeNull();
  });
});
