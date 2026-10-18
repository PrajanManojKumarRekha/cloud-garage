import { Component, input, output, signal } from '@angular/core';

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
}
