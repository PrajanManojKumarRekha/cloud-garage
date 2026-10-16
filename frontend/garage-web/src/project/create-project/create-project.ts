import { Component, inject, OnInit } from '@angular/core';
import { RouterLink } from '@angular/router';
import { Store } from '@ngrx/store';

import { ProjectDraft } from '../../shared/data-access/project/project.types';
import { createProjectActions } from '../store/create-project/create-project.actions';
import {
  createProjectFeature,
  selectIsCreatingProject,
} from '../store/create-project/create-project.reducer';
import { ProjectForm } from './components/project-form/project-form';

@Component({
  selector: 'app-create-project-page',
  imports: [ProjectForm, RouterLink],
  templateUrl: './create-project.html',
  styleUrl: './create-project.scss',
})
export class CreateProjectPage implements OnInit {
  private readonly store = inject(Store);

  protected readonly createdProject = this.store.selectSignal(
    createProjectFeature.selectCreatedProject,
  );
  protected readonly error = this.store.selectSignal(createProjectFeature.selectError);
  protected readonly isCreating = this.store.selectSignal(selectIsCreatingProject);

  ngOnInit(): void {
    this.store.dispatch(createProjectActions.reset());
  }

  createProject(draft: ProjectDraft): void {
    this.store.dispatch(createProjectActions.createRequested({ draft }));
  }
}
