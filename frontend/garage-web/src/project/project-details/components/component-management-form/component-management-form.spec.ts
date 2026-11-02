import { ComponentFixture, TestBed } from '@angular/core/testing';

import {
  CreateComponentRelationshipRequest,
  ProjectComponentDto,
} from '../../../../shared/data-access/project/project.types';
import { OutgoingRelationship } from '../../../store/project-details/project-details.selectors';
import { ComponentManagementForm } from './component-management-form';

const orders: ProjectComponentDto = {
  id: '44444444-4444-4444-4444-444444444444',
  repositoryId: null,
  name: 'Orders',
  componentType: 'SERVICE',
  description: 'Takes orders.',
  technology: 'Spring Boot',
  sourcePath: 'backend/orders',
};
const ordersDb: ProjectComponentDto = {
  ...orders,
  id: '55555555-5555-5555-5555-555555555555',
  name: 'Orders DB',
  componentType: 'DATABASE',
  description: null,
};
const payments: ProjectComponentDto = {
  ...orders,
  id: '66666666-6666-6666-6666-666666666666',
  name: 'Payments',
};
const readsFromDb: OutgoingRelationship = {
  id: '77777777-7777-7777-7777-777777777777',
  relationshipType: 'READS_FROM',
  target: ordersDb,
};

describe('ComponentManagementForm', () => {
  let fixture: ComponentFixture<ComponentManagementForm>;
  let element: HTMLElement;
  let added: CreateComponentRelationshipRequest[];
  let deleted: string[];

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [ComponentManagementForm],
    }).compileComponents();
    fixture = TestBed.createComponent(ComponentManagementForm);
    fixture.componentRef.setInput('component', orders);
    fixture.componentRef.setInput('components', [orders, ordersDb, payments]);
    fixture.componentRef.setInput('relationships', [readsFromDb]);
    added = [];
    deleted = [];
    fixture.componentInstance.relationshipAdded.subscribe((request) => added.push(request));
    fixture.componentInstance.relationshipDeleted.subscribe((id) => deleted.push(id));
    fixture.detectChanges();
    element = fixture.nativeElement;
  });

  function clickButton(label: string): void {
    const button = Array.from(element.querySelectorAll('button')).find((candidate) =>
      candidate.textContent?.includes(label),
    );
    button!.click();
    fixture.detectChanges();
  }

  function choose(selectId: string, value: string): void {
    const select = element.querySelector(`#${selectId}`) as HTMLSelectElement;
    select.value = value;
    select.dispatchEvent(new Event('change'));
    fixture.detectChanges();
  }

  function submit(): void {
    (element.querySelector('form') as HTMLFormElement).dispatchEvent(
      new Event('submit', { cancelable: true }),
    );
    fixture.detectChanges();
  }

  it('shows the selected component details and its outgoing relationships', () => {
    const text = element.textContent ?? '';

    expect(text).toContain('Orders');
    expect(text).toContain('Spring Boot');
    expect(text).toContain('Takes orders.');
    expect(text).toContain('Manage Relationships');
    expect(text).toContain('Reads from');
    expect(text).toContain('Orders DB');
  });

  it('lists every other component as a target using its UUID as the option value', () => {
    clickButton('Add Relationship');

    const options = Array.from(
      element.querySelectorAll<HTMLOptionElement>('#relationship-target option'),
    ).filter((option) => option.value);

    expect(options.map((option) => option.value)).toEqual([ordersDb.id, payments.id]);
    expect(options.map((option) => option.textContent?.trim())).toEqual(['Orders DB', 'Payments']);
  });

  it('only offers the supported relationship types', () => {
    clickButton('Add Relationship');

    const values = Array.from(
      element.querySelectorAll<HTMLOptionElement>('#relationship-type option'),
    )
      .map((option) => option.value)
      .filter(Boolean);

    expect(values).toEqual([
      'CALLS',
      'DEPENDS_ON',
      'READS_FROM',
      'WRITES_TO',
      'PUBLISHES_TO',
      'SUBSCRIBES_TO',
    ]);
  });

  it('emits the clicked component as the source and the chosen component as the target', () => {
    clickButton('Add Relationship');
    choose('relationship-target', payments.id);
    choose('relationship-type', 'CALLS');
    submit();

    expect(added).toEqual([
      { sourceComponentId: orders.id, targetComponentId: payments.id, relationshipType: 'CALLS' },
    ]);
  });

  it('allows a different relationship type to an existing target', () => {
    clickButton('Add Relationship');
    choose('relationship-target', ordersDb.id);
    choose('relationship-type', 'WRITES_TO');
    submit();

    expect(added).toEqual([
      {
        sourceComponentId: orders.id,
        targetComponentId: ordersDb.id,
        relationshipType: 'WRITES_TO',
      },
    ]);
  });

  it('does not submit an exact duplicate relationship', () => {
    clickButton('Add Relationship');
    choose('relationship-target', ordersDb.id);
    choose('relationship-type', 'READS_FROM');
    submit();

    expect(added).toEqual([]);
    expect(element.textContent).toContain('This relationship already exists.');
  });

  it('requires both a target and a type before submitting', () => {
    clickButton('Add Relationship');
    submit();

    expect(added).toEqual([]);
    expect(element.textContent).toContain('Select a target component.');
    expect(element.textContent).toContain('Select a relationship type.');
  });

  it('does not submit again while a save is pending', () => {
    clickButton('Add Relationship');
    choose('relationship-target', payments.id);
    choose('relationship-type', 'CALLS');
    fixture.componentRef.setInput('saving', true);
    fixture.detectChanges();
    submit();

    expect(added).toEqual([]);
  });

  it('keeps the selections and shows the error when saving fails', () => {
    clickButton('Add Relationship');
    choose('relationship-target', payments.id);
    choose('relationship-type', 'CALLS');
    submit();
    fixture.componentRef.setInput('saving', true);
    fixture.detectChanges();
    fixture.componentRef.setInput('saving', false);
    fixture.componentRef.setInput('saveStatus', 'error');
    fixture.componentRef.setInput('saveError', 'This relationship already exists.');
    fixture.detectChanges();

    expect(element.querySelector('[role="alert"]')?.textContent).toContain(
      'This relationship already exists.',
    );
    expect(fixture.componentInstance.selectedTargetId()).toBe(payments.id);
    expect(fixture.componentInstance.selectedType()).toBe('CALLS');
  });

  it('closes the add row after the save succeeds', () => {
    clickButton('Add Relationship');
    choose('relationship-target', payments.id);
    choose('relationship-type', 'CALLS');
    submit();
    fixture.componentRef.setInput('saving', true);
    fixture.detectChanges();
    fixture.componentRef.setInput('saving', false);
    fixture.componentRef.setInput('saveStatus', 'success');
    fixture.detectChanges();

    expect(element.querySelector('form')).toBeNull();
    expect(fixture.componentInstance.selectedTargetId()).toBe('');
  });

  it('emits the relationship id when Delete is clicked and blocks repeat clicks while pending', () => {
    clickButton('Delete');
    expect(deleted).toEqual([readsFromDb.id]);

    fixture.componentRef.setInput('deletingIds', [readsFromDb.id]);
    fixture.detectChanges();
    const button = element.querySelector('.delete-button') as HTMLButtonElement;

    expect(button.disabled).toBe(true);
    expect(button.textContent).toContain('Deleting…');
    fixture.componentInstance.deleteRelationship(readsFromDb.id);
    expect(deleted).toEqual([readsFromDb.id]);
  });

  it('does not show errors left over from requests made outside this dialog', () => {
    fixture.componentRef.setInput('deleteError', 'Offline');
    fixture.componentRef.setInput('saveStatus', 'error');
    fixture.componentRef.setInput('saveError', 'Old failure');
    fixture.detectChanges();

    expect(element.querySelector('[role="alert"]')).toBeNull();
  });
});
