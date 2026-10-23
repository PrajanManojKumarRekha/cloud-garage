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

import { ProjectComponentDto } from '../../../../shared/data-access/project/project.types';
import {
  ComponentDraft,
  ComponentForm,
} from '../component-form/component-form';

@Component({
  selector: 'app-project-components',
  imports: [ComponentForm],
  templateUrl: './project-components.html',
  styleUrl: './project-components.scss',
})
export class ProjectComponents {
  readonly components = input.required<ProjectComponentDto[]>();
  readonly componentAdded = output<ComponentDraft>();

  readonly addingComponent = signal(false);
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
    this.addingComponent.set(true);
  }

  cancelAdd(): void {
    this.addingComponent.set(false);
  }

  addComponent(draft: ComponentDraft): void {
    this.componentAdded.emit(draft);
    this.addingComponent.set(false);
  }

  @HostListener('document:keydown.escape')
  closeOnEscape(): void {
    if (this.addingComponent()) {
      this.cancelAdd();
    }
  }
}
