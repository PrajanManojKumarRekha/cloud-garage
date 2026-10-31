import {
  Component,
  ElementRef,
  effect,
  HostListener,
  input,
  output,
  signal,
  viewChild,
} from '@angular/core';

import {
  ProjectComponentDto,
  RepositoryDto,
} from '../../../../shared/data-access/project/project.types';
import { ComponentDraft, ComponentForm } from '../component-form/component-form';

@Component({
  selector: 'app-project-components',
  imports: [ComponentForm],
  templateUrl: './project-components.html',
  styleUrl: './project-components.scss',
})
export class ProjectComponents {
  readonly components = input.required<ProjectComponentDto[]>();
  readonly repositories = input<RepositoryDto[]>([]);
  readonly saving = input(false);
  readonly saveError = input<string | null>(null);
  readonly componentAdded = output<ComponentDraft>();

  readonly addingComponent = signal(false);
  // A save error belongs to the submission made in the open dialog, not to an earlier one.
  protected readonly submittedSinceOpen = signal(false);
  private readonly componentDialog = viewChild<ElementRef<HTMLDialogElement>>('componentDialog');

  constructor() {
    effect(() => {
      const dialog = this.componentDialog()?.nativeElement;
      if (dialog && !dialog.open && typeof dialog.showModal === 'function') {
        dialog.showModal();
      }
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
    this.componentAdded.emit(draft);
  }

  closeAddForm(): void {
    this.addingComponent.set(false);
  }

  @HostListener('document:keydown.escape')
  closeOnEscape(): void {
    if (this.addingComponent()) {
      this.cancelAdd();
    }
  }
}
