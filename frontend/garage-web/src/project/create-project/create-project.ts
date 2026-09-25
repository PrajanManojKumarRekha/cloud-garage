import { Component, inject } from '@angular/core';
import { Store } from '@ngrx/store';

import { PageHeader } from '../../shared/components/ui/page-header/page-header';
import { ProjectDraft } from '../shared/project-types';
import { createProjectActions } from '../store/create-project/create-project.actions';
import {
  createProjectFeature,
  selectIsCreatingProject,
} from '../store/create-project/create-project.reducer';
import { ProjectForm } from './components/project-form/project-form';

@Component({
  selector: 'app-create-project-page',
  imports: [PageHeader, ProjectForm],
  templateUrl: './create-project.html',
  styleUrl: './create-project.scss',
})
export class CreateProjectPage {
  private readonly store = inject(Store);

  protected readonly createdProject = this.store.selectSignal(
    createProjectFeature.selectCreatedProject,
  );
  protected readonly error = this.store.selectSignal(createProjectFeature.selectError);
  protected readonly isCreating = this.store.selectSignal(selectIsCreatingProject);

  createProject(draft: ProjectDraft): void {
    this.store.dispatch(createProjectActions.createRequested({ draft }));
  }
}
