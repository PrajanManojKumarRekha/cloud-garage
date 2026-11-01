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
  CreateComponentRelationshipRequest,
  ProjectComponentDto,
} from '../../../../shared/data-access/project/project.types';
import { RequestStatus } from '../../../../shared/types/request-status';
import { OutgoingRelationship } from '../../../store/project-details/project-details.selectors';
import {
  RepositoryDto,
} from '../../../../shared/data-access/project/project.types';
import { ComponentDraft, ComponentForm } from '../component-form/component-form';
import { ComponentManagementForm } from '../component-management-form/component-management-form';

const NO_RELATIONSHIPS: OutgoingRelationship[] = [];

@Component({
  selector: 'app-project-components',
  imports: [ComponentForm, ComponentManagementForm],
  templateUrl: './project-components.html',
  styleUrl: './project-components.scss',
})
export class ProjectComponents {
  readonly components = input.required<ProjectComponentDto[]>();
  readonly saving = input(false);
  readonly saveError = input<string | null>(null);
  readonly saveStatus = input<RequestStatus>('idle');
  readonly repositories = input<RepositoryDto[]>([]);
  readonly componentAdded = output<ComponentDraft>();
  readonly outgoingRelationships = input<Record<string, OutgoingRelationship[]>>({});
  readonly relationshipSaving = input(false);
  readonly relationshipSaveStatus = input<RequestStatus>('idle');
  readonly relationshipSaveError = input<string | null>(null);
  readonly relationshipDeletingIds = input<string[]>([]);
  readonly relationshipDeleteError = input<string | null>(null);
  readonly relationshipAdded = output<CreateComponentRelationshipRequest>();
  readonly relationshipDeleted = output<string>();

  readonly addingComponent = signal(false);
  // A save error belongs to the submission made in the open dialog, not to an earlier one.
  protected readonly submittedSinceOpen = signal(false);
  private readonly selectedComponentId = signal<string | null>(null);
  readonly selectedComponent = computed(
    () =>
      this.components().find((component) => component.id === this.selectedComponentId()) ?? null,
  );
  readonly selectedRelationships = computed(() => {
    const selected = this.selectedComponent();
    return (selected && this.outgoingRelationships()[selected.id]) || NO_RELATIONSHIPS;
  });
  private readonly componentDialog = viewChild<ElementRef<HTMLDialogElement>>('componentDialog');
  private readonly manageDialog = viewChild<ElementRef<HTMLDialogElement>>('manageDialog');
  private previousSaving = false;

  constructor() {
    effect(() => {
      const dialog = this.componentDialog()?.nativeElement;
      if (dialog && !dialog.open && typeof dialog.showModal === 'function') {
        dialog.showModal();
      }
    });

    effect(() => {
      const dialog = this.manageDialog()?.nativeElement;
      if (dialog && !dialog.open && typeof dialog.showModal === 'function') {
        dialog.showModal();
      }
    });

    effect(() => {
      const saving = this.saving();
      if (this.previousSaving && !saving && this.saveStatus() === 'success') {
        this.addingComponent.set(false);
      }
      this.previousSaving = saving;
    });
  }

  showAddForm(): void {
    this.submittedSinceOpen.set(false);
    this.addingComponent.set(true);
  }

  cancelAdd(): void {
    this.addingComponent.set(false);
  }

  // The page closes the dialog once the component is saved, so a failed save keeps what was typed.
  addComponent(draft: ComponentDraft): void {
    this.submittedSinceOpen.set(true);
    if (this.saving()) return;
    this.componentAdded.emit(draft);
  }

  closeAddForm(): void {
    this.addingComponent.set(false);
  }

  openManage(component: ProjectComponentDto): void {
    this.selectedComponentId.set(component.id);
  }

  closeManage(): void {
    this.selectedComponentId.set(null);
  }

  addRelationship(request: CreateComponentRelationshipRequest): void {
    if (this.relationshipSaving()) return;
    this.relationshipAdded.emit(request);
  }

  deleteRelationship(relationshipId: string): void {
    this.relationshipDeleted.emit(relationshipId);
  }

  @HostListener('document:keydown.escape')
  closeOnEscape(): void {
    if (this.addingComponent() && !this.saving()) {
      this.cancelAdd();
    }
    if (this.selectedComponent()) {
      this.closeManage();
    }
  }
}
