import { Component, computed, inject } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { Store } from '@ngrx/store';

import { ErrorPanel } from '../../shared/components/ui/error-panel/error-panel';
import { ProjectDraft } from '../../shared/data-access/project/project.types';
import { ProjectForm } from '../project-form/project-form';
import { projectDetailsActions } from '../store/project-details/project-details.actions';
import { projectDetailsFeature } from '../store/project-details/project-details.reducer';

@Component({
  selector: 'app-project-settings-general-page',
  imports: [ErrorPanel, ProjectForm, RouterLink],
  templateUrl: './project-settings-general.html',
  styleUrl: './project-settings-general.scss',
})
export class ProjectSettingsGeneralPage {
  private readonly store = inject(Store);
  private readonly route = inject(ActivatedRoute);

  protected readonly project = this.store.selectSignal(projectDetailsFeature.selectProject);
  protected readonly status = this.store.selectSignal(projectDetailsFeature.selectStatus);
  protected readonly error = this.store.selectSignal(projectDetailsFeature.selectError);
  protected readonly updateStatus = this.store.selectSignal(
    projectDetailsFeature.selectUpdateStatus,
  );
  protected readonly updateError = this.store.selectSignal(projectDetailsFeature.selectUpdateError);
  protected readonly isUpdating = computed(() => this.updateStatus() === 'loading');
  protected readonly projectDraft = computed<ProjectDraft | null>(() => {
    const project = this.project();
    return project
      ? {
          name: project.name,
          description: project.description,
          architectureType: project.architectureType,
        }
      : null;
  });

  protected saveProject(draft: ProjectDraft): void {
    const project = this.project();
    if (!project || this.isUpdating()) return;
    this.store.dispatch(projectDetailsActions.updateRequested({ id: project.id, draft }));
  }

  protected retry(): void {
    const projectRoute = this.route.snapshot.pathFromRoot.find((route) =>
      route.paramMap.has('projectId'),
    );
    this.store.dispatch(
      projectDetailsActions.loadRequested({
        id: projectRoute?.paramMap.get('projectId') ?? '',
      }),
    );
  }
}
