import { Component, inject } from '@angular/core';

import { PageHeader } from '../../shared/components/ui/page-header/page-header';
import { ProjectDraft } from '../shared/project-types';
import { CreateProjectStore } from '../store/create-project/create-project.store';
import { ProjectForm } from './components/project-form/project-form';

@Component({
  selector: 'app-create-project-page',
  imports: [PageHeader, ProjectForm],
  providers: [CreateProjectStore],
  templateUrl: './create-project.html',
  styleUrl: './create-project.scss',
})
export class CreateProjectPage {
  protected readonly store = inject(CreateProjectStore);

  createProject(draft: ProjectDraft): void {
    // Replace this local state update with the project API service when it is available.
    this.store.saveDraft(draft);
  }
}
