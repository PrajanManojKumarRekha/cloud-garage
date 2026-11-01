import { ComponentFixture, TestBed } from '@angular/core/testing';
import { By } from '@angular/platform-browser';

import { ComponentForm } from '../component-form/component-form';
import { ProjectComponents } from './project-components';

describe('ProjectComponents', () => {
  let fixture: ComponentFixture<ProjectComponents>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [ProjectComponents],
    }).compileComponents();

    fixture = TestBed.createComponent(ProjectComponents);
  });

  it('shows an empty state when no components are configured', () => {
    fixture.componentRef.setInput('components', []);
    fixture.detectChanges();

    expect(fixture.nativeElement.textContent).toContain('No components have been configured yet.');
  });

  it('renders configured project components', () => {
    fixture.componentRef.setInput('components', [
      {
        id: 'component-1',
        repositoryId: null,
        name: 'Project Service',
        componentType: 'SERVICE',
        description: 'Stores project metadata.',
        technology: 'Spring Boot',
        sourcePath: 'backend/project-service',
      },
    ]);
    fixture.detectChanges();

    const text = fixture.nativeElement.textContent;

    expect(text).toContain('Project Service');
    expect(text).toContain('SERVICE');
    expect(text).toContain('Spring Boot');
    expect(text).toContain('backend/project-service');
  });

  it('does not render the component form inline by default', () => {
    fixture.componentRef.setInput('components', []);
    fixture.detectChanges();

    expect(fixture.nativeElement.querySelector('app-component-form')).toBeNull();
    expect(fixture.nativeElement.querySelector('dialog')).toBeNull();
  });

  it('opens the component form in a dialog when Add component is clicked', () => {
    fixture.componentRef.setInput('components', []);
    fixture.detectChanges();

    const addButton = fixture.nativeElement.querySelector('.add-button') as HTMLButtonElement;
    addButton.click();
    fixture.detectChanges();

    expect(fixture.nativeElement.querySelector('dialog')).not.toBeNull();
    expect(fixture.nativeElement.querySelector('dialog app-component-form')).not.toBeNull();
  });

  it('hides the component form when Cancel is clicked', () => {
    fixture.componentRef.setInput('components', []);
    fixture.detectChanges();

    const addButton = fixture.nativeElement.querySelector('.add-button') as HTMLButtonElement;

    addButton.click();
    fixture.detectChanges();

    const buttons = Array.from(
      fixture.nativeElement.querySelectorAll('button'),
    ) as HTMLButtonElement[];

    const cancelButton = buttons.find((button) => button.textContent?.includes('Cancel'))!;

    cancelButton.click();
    fixture.detectChanges();

    expect(fixture.nativeElement.querySelector('dialog')).toBeNull();
  });

  it('closes the dialog when Escape is pressed', () => {
    fixture.componentRef.setInput('components', []);
    fixture.detectChanges();

    (fixture.nativeElement.querySelector('.add-button') as HTMLButtonElement).click();
    fixture.detectChanges();
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }));
    fixture.detectChanges();

    expect(fixture.nativeElement.querySelector('dialog')).toBeNull();
  });

  const draft = {
    name: 'Project Service',
    componentType: 'SERVICE' as const,
    description: 'Stores project metadata.',
    technology: 'Spring Boot',
    sourcePath: 'backend/project-service',
    repositoryId: null,
  };

  it('emits a component draft and closes the form after a successful save', () => {
    fixture.componentRef.setInput('components', []);
    fixture.detectChanges();
    const component = fixture.componentInstance;
    const emitted: unknown[] = [];
    component.componentAdded.subscribe((value) => emitted.push(value));

    component.showAddForm();
    fixture.detectChanges();
    component.addComponent(draft);
    fixture.componentRef.setInput('saving', true);
    fixture.detectChanges();
    fixture.componentRef.setInput('saving', false);
    fixture.componentRef.setInput('saveStatus', 'success');
    fixture.detectChanges();

    expect(emitted).toEqual([draft]);
    expect(fixture.nativeElement.querySelector('dialog')).toBeNull();
  });

  describe('Manage Component dialog', () => {
    const orders = {
      id: '44444444-4444-4444-4444-444444444444',
      repositoryId: null,
      name: 'Orders',
      componentType: 'SERVICE',
      description: null,
      technology: 'Java',
      sourcePath: null,
    };
    const ordersDb = {
      ...orders,
      id: '55555555-5555-5555-5555-555555555555',
      name: 'Orders DB',
      componentType: 'DATABASE',
    };

    function openManageFor(name: string): void {
      const row = Array.from(
        fixture.nativeElement.querySelectorAll('.component-row') as NodeListOf<HTMLButtonElement>,
      ).find((candidate) => candidate.textContent?.includes(name))!;
      row.click();
      fixture.detectChanges();
    }

    beforeEach(() => {
      fixture.componentRef.setInput('components', [orders, ordersDb]);
      fixture.componentRef.setInput('outgoingRelationships', {
        [orders.id]: [
          {
            id: '77777777-7777-7777-7777-777777777777',
            relationshipType: 'READS_FROM',
            target: ordersDb,
          },
        ],
      });
      fixture.detectChanges();
    });

    it('opens for the clicked component with only its outgoing relationships', () => {
      openManageFor('Orders DB');
      const dialog = fixture.nativeElement.querySelector('dialog') as HTMLElement;

      expect(dialog.textContent).toContain('Manage Component');
      expect(fixture.componentInstance.selectedComponent()?.id).toBe(ordersDb.id);
      expect(dialog.textContent).toContain('no outgoing relationships');
      expect(dialog.querySelector('app-component-form')).toBeNull();
    });

    it('uses the clicked component as the relationship source', () => {
      const emitted: unknown[] = [];
      fixture.componentInstance.relationshipAdded.subscribe((request) => emitted.push(request));
      openManageFor('Orders DB');
      const dialog = fixture.nativeElement.querySelector('dialog') as HTMLElement;
      const addButton = Array.from(dialog.querySelectorAll('button')).find((button) =>
        button.textContent?.includes('Add Relationship'),
      )!;
      addButton.click();
      fixture.detectChanges();
      for (const [id, value] of [
        ['relationship-target', orders.id],
        ['relationship-type', 'CALLS'],
      ]) {
        const select = dialog.querySelector(`#${id}`) as HTMLSelectElement;
        select.value = value;
        select.dispatchEvent(new Event('change'));
        fixture.detectChanges();
      }
      dialog.querySelector('form')!.dispatchEvent(new Event('submit', { cancelable: true }));
      fixture.detectChanges();

      expect(emitted).toEqual([
        { sourceComponentId: ordersDb.id, targetComponentId: orders.id, relationshipType: 'CALLS' },
      ]);
    });

    it('closes from the close button and from Escape', () => {
      openManageFor('Orders');
      (fixture.nativeElement.querySelector('.dialog-close') as HTMLButtonElement).click();
      fixture.detectChanges();
      expect(fixture.nativeElement.querySelector('dialog')).toBeNull();

      openManageFor('Orders');
      document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }));
      fixture.detectChanges();
      expect(fixture.nativeElement.querySelector('dialog')).toBeNull();
    });

    it('does not forward a new relationship while one is saving', () => {
      const emitted: unknown[] = [];
      fixture.componentInstance.relationshipAdded.subscribe((request) => emitted.push(request));
      fixture.componentRef.setInput('relationshipSaving', true);
      fixture.detectChanges();

      fixture.componentInstance.addRelationship({
        sourceComponentId: orders.id,
        targetComponentId: ordersDb.id,
        relationshipType: 'CALLS',
      });

      expect(emitted).toEqual([]);
    });
  });

  it('shows a save error only for a submission made in the open dialog', () => {
    fixture.componentRef.setInput('components', []);
    fixture.componentRef.setInput('saveError', 'We couldn’t save this component.');
    const component = fixture.componentInstance;

    component.showAddForm();
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('.save-error')).toBeNull();

    component.addComponent(draft);
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('.save-error')?.textContent).toContain(
      'We couldn’t save this component.',
    );
  });

  it('passes linked repositories and the saving state to the form', () => {
    const repository = {
      id: '5d0f8e2a-3b1c-4f6e-9a7d-2c4b6e8f0a12',
      name: 'test',
      repositoryUrl: 'https://github.com/himson2006/test',
      provider: 'github' as const,
      defaultBranch: 'main',
    };
    fixture.componentRef.setInput('components', []);
    fixture.componentRef.setInput('repositories', [repository]);
    fixture.componentRef.setInput('saving', true);

    fixture.componentInstance.showAddForm();
    fixture.detectChanges();

    const form = fixture.debugElement.query(By.directive(ComponentForm))
      .componentInstance as ComponentForm;
    expect(form.repositories()).toEqual([repository]);
    expect(form.saving()).toBe(true);
  });
});
