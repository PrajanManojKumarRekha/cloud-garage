import { Component, computed, effect, input, output, signal } from '@angular/core';

import {
  CreateComponentRelationshipRequest,
  ProjectComponentDto,
  RELATIONSHIP_TYPES,
  RelationshipType,
} from '../../../../shared/data-access/project/project.types';
import { RequestStatus } from '../../../../shared/types/request-status';
import { OutgoingRelationship } from '../../../store/project-details/project-details.selectors';

@Component({
  selector: 'app-component-management-form',
  templateUrl: './component-management-form.html',
  styleUrl: './component-management-form.scss',
})
export class ComponentManagementForm {
  readonly component = input.required<ProjectComponentDto>();
  readonly components = input.required<ProjectComponentDto[]>();
  readonly relationships = input<OutgoingRelationship[]>([]);
  readonly saving = input(false);
  readonly saveStatus = input<RequestStatus>('idle');
  readonly saveError = input<string | null>(null);
  readonly deletingIds = input<string[]>([]);
  readonly deleteError = input<string | null>(null);
  readonly relationshipAdded = output<CreateComponentRelationshipRequest>();
  readonly relationshipDeleted = output<string>();

  readonly relationshipTypes = RELATIONSHIP_TYPES;
  readonly relationshipTypeLabels: Record<RelationshipType, string> = {
    CALLS: 'Calls',
    DEPENDS_ON: 'Depends on',
    READS_FROM: 'Reads from',
    WRITES_TO: 'Writes to',
    PUBLISHES_TO: 'Publishes to',
    SUBSCRIBES_TO: 'Subscribes to',
  };

  readonly addingRelationship = signal(false);
  readonly selectedTargetId = signal('');
  readonly selectedType = signal<RelationshipType | ''>('');
  readonly submitAttempted = signal(false);
  // Store errors outlive this dialog, so only show ones caused by requests made from it.
  private readonly addRequested = signal(false);
  private readonly deleteRequested = signal(false);
  private previousSaving = false;

  readonly targetComponents = computed(() =>
    this.components().filter((candidate) => candidate.id !== this.component().id),
  );

  readonly isDuplicate = computed(() =>
    this.relationships().some(
      (relationship) =>
        relationship.target?.id === this.selectedTargetId() &&
        relationship.relationshipType === this.selectedType(),
    ),
  );

  readonly visibleSaveError = computed(() =>
    this.addRequested() && this.saveStatus() === 'error' ? this.saveError() : null,
  );

  readonly visibleDeleteError = computed(() =>
    this.deleteRequested() ? this.deleteError() : null,
  );

  constructor() {
    effect(() => {
      const saving = this.saving();
      if (this.previousSaving && !saving && this.saveStatus() === 'success') {
        this.resetAddForm();
      }
      this.previousSaving = saving;
    });
  }

  showAddForm(): void {
    this.addingRelationship.set(true);
  }

  cancelAdd(): void {
    this.resetAddForm();
  }

  selectTarget(value: string): void {
    this.selectedTargetId.set(value);
  }

  selectType(value: string): void {
    this.selectedType.set(this.isRelationshipType(value) ? value : '');
  }

  submit(event?: Event): void {
    event?.preventDefault();
    this.submitAttempted.set(true);
    const targetComponentId = this.selectedTargetId();
    const relationshipType = this.selectedType();
    if (this.saving() || !targetComponentId || !relationshipType || this.isDuplicate()) return;

    this.addRequested.set(true);
    this.relationshipAdded.emit({
      sourceComponentId: this.component().id,
      targetComponentId,
      relationshipType,
    });
  }

  deleteRelationship(relationshipId: string): void {
    if (this.deletingIds().includes(relationshipId)) return;
    this.deleteRequested.set(true);
    this.relationshipDeleted.emit(relationshipId);
  }

  relationshipLabel(type: string): string {
    return this.isRelationshipType(type) ? this.relationshipTypeLabels[type] : type;
  }

  private resetAddForm(): void {
    this.addingRelationship.set(false);
    this.selectedTargetId.set('');
    this.selectedType.set('');
    this.submitAttempted.set(false);
  }

  private isRelationshipType(value: string): value is RelationshipType {
    return RELATIONSHIP_TYPES.includes(value as RelationshipType);
  }
}
